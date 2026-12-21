#!/usr/bin/env python3
"""Bundle a prototype source directory into one self-contained HTML file.

    python3 scripts/build.py path/to/prototype/manifest.json [-o out.html] [--theme NAME]
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(HERE))
import design  # noqa: E402
import source_index  # noqa: E402

REQUIRED = ("title", "source", "roles", "scenarios", "pages")
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
SIZE_TOKEN_RE = re.compile(r"^\d+(?:\.\d+)?(?:px|rem|em)$")
FORBIDDEN_STYLE_RE = re.compile(r"""["'<>]|;|url\s*\(""", re.I)
DANGEROUS_PROTO_RE = re.compile(
    r"""(?:j\s*a\s*v\s*a\s*s\s*c\s*r\s*i\s*p\s*t|v\s*b\s*s\s*c\s*r\s*i\s*p\s*t)\s*(?::|&#0*58;|&#x0*3a;)"""
    r"""|data\s*:\s*(?:text/html|application/(?:x-)?javascript)""",
    re.I,
)
INLINE_EVENT_RE = re.compile(
    r"""<[^>\n]*?\bon[a-z]{2,}\s*=|\.setAttribute\s*\(\s*["']on[a-z]+["']"""
    r"""|\beval\s*\(|\bnew\s+Function\s*\(|\bset(?:Timeout|Interval)\s*\(\s*["'`]""",
    re.I,
)
SCRIPT_SRC_RE = re.compile(r"""<script\b[^>\n]*?\bsrc\s*=\s*\\?["']([^"'\\]+)\\?["']""", re.I)
DYNAMIC_SCRIPT_RE = re.compile(r"""\.createElement\s*\(\s*["']script["']\s*\)|\bimportScripts\s*\(|\bimport\s*\(""", re.I)
_COMMENT_BLOCK = re.compile(r"/\*.*?\*/", re.S)
_COMMENT_LINE = re.compile(r"(?:^|(?<=[\s;]))(?<!:)//.*$", re.M)


class BuildError(Exception):
    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code


def validate_slug(value, where="slug"):
    if not isinstance(value, str) or not SLUG_RE.fullmatch(value):
        raise BuildError(f"[SEC-2] {where} '{value}' 必须匹配 ^[a-z0-9][a-z0-9-]*$，禁止 ..、斜杠、空格及 HTML 特殊字符", code="SEC-2")
    return value


def validate_rel_slug_path(rel, where="manifest"):
    if not isinstance(rel, str) or not rel.strip():
        raise BuildError(f"[SEC-2] {where} 路径无效：{rel!r}", code="SEC-2")
    if "\\" in rel or re.search(r"""[\s<>"'&;]""", rel):
        raise BuildError(f"[SEC-2] {where} 路径禁止包含反斜杠、空格及 HTML 特殊字符：{rel}", code="SEC-2")
    p = Path(rel)
    if p.is_absolute() or ".." in p.parts or rel.strip() == ".":
        raise BuildError(f"[SEC-2] {where} 路径禁止使用绝对路径或 '..'：{rel}", code="SEC-2")
    parts = p.parts
    if not parts:
        raise BuildError(f"[SEC-2] {where} 路径无效：{rel}", code="SEC-2")
    for seg in parts[:-1]:
        validate_slug(seg, where)
    validate_slug(Path(parts[-1]).stem, where)
    return p


def _strip_js_comments(src):
    src = _COMMENT_BLOCK.sub(lambda m: "\n" * m.group(0).count("\n"), src)
    return _COMMENT_LINE.sub("", src)


def _iter_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str):
                yield k
            yield from _iter_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _iter_strings(v)


def sec4_problems(parts):
    """Return [(where, message)] for SEC-4 dangerous protocols, inline events, or unwhitelisted scripts."""
    out = []
    m = parts["manifest"]
    allowlist = m.get("script_allowlist", [])
    if not isinstance(allowlist, list) or not all(isinstance(u, str) for u in allowlist):
        out.append(("manifest.json", "script_allowlist 必须是字符串数组"))
        allowlist = []
    allowed = set(allowlist)
    files = list(parts["pages"]) + [(m.get("rules") or "rules.js", parts["rules"])]
    for rel, src in files:
        cleaned = _strip_js_comments(src)
        for n, line in enumerate(cleaned.splitlines(), 1):
            where = f"{rel}:{n}"
            if DANGEROUS_PROTO_RE.search(line):
                out.append((where, "禁止使用 javascript: / vbscript: / data:text/html 等危险协议"))
            if INLINE_EVENT_RE.search(line):
                out.append((where, "禁止透传原始字符串的内联事件（on*=）或动态代码执行（eval / Function）"))
            for sm in SCRIPT_SRC_RE.finditer(line):
                if sm.group(1) not in allowed:
                    out.append((where, f"外部脚本 '{sm.group(1)}' 未在 manifest.script_allowlist 白名单中声明"))
            if DYNAMIC_SCRIPT_RE.search(line):
                out.append((where, "禁止动态创建或加载未受白名单管控的外部脚本"))
    for where, obj in (
        ("manifest.json", {k: v for k, v in m.items() if k != "script_allowlist"}),
        (m.get("scenarios") or "scenarios.json", parts["scenarios"]),
        (m.get("worst_case") or "worst-case.json", parts.get("worst_case")),
    ):
        if obj is None:
            continue
        for s in _iter_strings(obj):
            if DANGEROUS_PROTO_RE.search(s):
                out.append((where, "配置或场景数据中禁止包含 javascript: / vbscript: / data:text/html 危险协议"))
                break
    return out


def themes():
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((SKILL / "themes").glob("*.json"))}


def _resolve_in_root(root, rel):
    p = validate_rel_slug_path(rel, "manifest")
    root_resolved = Path(root).resolve()
    try:
        resolved = (root_resolved / p).resolve()
    except (OSError, ValueError) as e:
        raise BuildError(f"[SEC-2] manifest 路径无效：{rel}", code="SEC-2") from e
    if resolved == root_resolved or not resolved.is_relative_to(root_resolved):
        raise BuildError(f"[SEC-2] manifest 路径越界：{rel}", code="SEC-2")
    return resolved


def load(manifest_path):
    """Read the manifest and every file it names. Returns a dict of loaded parts."""
    mp = Path(manifest_path).resolve()
    root = mp.parent
    m = json.loads(mp.read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED if not m.get(k)]
    if missing:
        raise BuildError(f"manifest 缺少字段：{', '.join(missing)}")
    if not isinstance(m["pages"], list):
        raise BuildError("manifest 的 pages 必须是数组")
    read = lambda rel: _resolve_in_root(root, rel).read_text(encoding="utf-8")
    try:
        wc = json.loads(read(m["worst_case"])) if m.get("worst_case") else None
        parts = {
            "manifest": m, "root": root,
            "source": read(m["source"]),
            "rules": read(m["rules"]) if m.get("rules") else "",
            "scenarios": json.loads(read(m["scenarios"])),
            "worst_case": wc,
            "pages": [(rel, read(rel)) for rel in m["pages"]],
            "trace": read(m["trace"]) if m.get("trace") else "",
        }
    except FileNotFoundError as e:
        raise BuildError(f"找不到 manifest 引用的文件：{e.filename}") from e
    if not parts["scenarios"]:
        raise BuildError("scenarios 至少要有一个场景")
    if wc is not None:
        if not isinstance(wc, dict) or not isinstance(wc.get("data"), dict) or not wc["data"]:
            raise BuildError(f"{m['worst_case']} 必须是包含非空 data 对象的 JSON")
        if "note" in wc and not isinstance(wc["note"], str):
            raise BuildError(f"{m['worst_case']} 的 note 必须是文字")
    if "labels" in m and m["labels"] is not None:
        if not isinstance(m["labels"], dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in m["labels"].items()
        ):
            raise BuildError("manifest 的 labels 必须是字符串键值对对象")
    parts["design"] = None
    if m.get("design"):
        design_path = _resolve_in_root(root, m["design"])
        try:
            parts["design"] = design.load(design_path)
        except ValueError as e:
            raise BuildError(str(e)) from e
    return parts


def themes_for(parts):
    """Themes a prototype may use: the profile's when it has one, otherwise the bundled set."""
    return parts["design"]["themes"] if parts.get("design") else themes()


def script_safe(text):
    return re.sub(r"</script", r"<\\/script", text, flags=re.IGNORECASE).replace("<!--", "<\\!--")


def json_safe(text):
    """Escape serialized JSON for a <script> element. Every '<' is inside a string, and \\u003c stays valid JSON."""
    return text.replace("<", "\\u003c")


def build(manifest_path, out=None, theme=None):
    parts = load(manifest_path)
    m = parts["manifest"]
    sec4 = sec4_problems(parts)
    if sec4:
        where, msg = sec4[0]
        raise BuildError(f"[SEC-4] {where}: {msg}", code="SEC-4")
    all_themes = themes_for(parts)
    theme = theme or m.get("theme") or ("neutral" if not parts["design"] else next(iter(all_themes)))
    if theme not in all_themes:
        raise BuildError(f"未知主题 '{theme}'，可选：{', '.join(all_themes)}")
    for tname, tok in all_themes.items():
        for k, v in tok.items():
            if k == "label":
                continue
            valid = SIZE_TOKEN_RE.fullmatch(v) if k in ("radius", "font_size") else HEX_COLOR_RE.fullmatch(v)
            if not isinstance(v, str) or FORBIDDEN_STYLE_RE.search(v) or not valid:
                raise BuildError(f"[SEC-1] 主题 {tname}.{k} 值无效（颜色只允许 #rgb/#rrggbb）：{v!r}", code="SEC-1")
    if out is not None:
        out_p = Path(str(out))
        if ".." in out_p.parts or re.search(r"""[\s<>"'&;]""", out_p.name):
            raise BuildError(f"[SEC-2] 输出路径禁止包含 '..'、空格及 HTML 特殊字符：{out}", code="SEC-2")
        validate_slug(out_p.stem, "out")
    idx = source_index.index(parts["source"], source_index.patterns(m))
    defs = {i: d for ids in idx.values() for i, d in ids.items()}
    data = {"title": m["title"], "language": m.get("language", "zh-CN"), "timezone": m.get("timezone", "Asia/Shanghai"),
            "labels": m.get("labels") or {},
            "roles": m["roles"], "states": m.get("states", []), "theme": theme, "themes": all_themes,
            "scenarios": parts["scenarios"], "worst_case": parts.get("worst_case"), "defs": defs,
            "design": None if not parts["design"] else {
                "name": parts["design"]["name"], "version": parts["design"]["version"],
                "components": {k: {"rule": v.get("rule", "")} for k, v in parts["design"]["components"].items()}}}
    lang = m.get("language", "zh-CN")
    if not isinstance(lang, str):
        raise BuildError("manifest 的 language 必须是文字")
    if not isinstance(m["title"], str):
        raise BuildError("manifest 的 title 必须是文字")
    rt = SKILL / "runtime"
    doc = (rt / "shell.html").read_text(encoding="utf-8")
    doc = doc.replace("@LANG@", html.escape(lang, quote=True)).replace("@TITLE@", html.escape(m["title"], quote=True))
    doc = doc.replace("/*@CSS@*/", (rt / "runtime.css").read_text(encoding="utf-8"))
    doc = doc.replace("/*@DATA@*/", json_safe(json.dumps(data, ensure_ascii=False)))
    doc = doc.replace("/*@RUNTIME@*/", script_safe((rt / "runtime.js").read_text(encoding="utf-8")))
    doc = doc.replace("/*@RULES@*/", script_safe(parts["rules"]))
    pages = []
    for rel, src in parts["pages"]:
        header = script_safe(rel.replace("*/", "*\\/"))
        pages.append(f"/* {header} */\n{script_safe(src)}")
    doc = doc.replace("/*@PAGES@*/", "\n".join(pages))
    out = Path(out) if out else parts["root"].parent / "prototype.html"
    out.write_text(doc, encoding="utf-8")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Bundle a saan-prototype source directory into one HTML file")
    ap.add_argument("manifest")
    ap.add_argument("-o", "--out")
    ap.add_argument("--theme")
    a = ap.parse_args(argv)
    try:
        out = build(a.manifest, a.out, a.theme)
    except (BuildError, json.JSONDecodeError) as e:
        print(f"构建失败：{e}", file=sys.stderr)
        return 1
    print(f"已生成 {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
