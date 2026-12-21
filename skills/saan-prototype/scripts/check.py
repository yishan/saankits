#!/usr/bin/env python3
"""Check a prototype source directory against its source specification.

    python3 scripts/check.py path/to/prototype/manifest.json
    python3 scripts/check.py prototype/manifest.json --previous previous/prototype/manifest.json
    python3 scripts/check.py --selftest

Exit 0: clean. Exit 1: must fix (必须修改). Exit 2: only business findings (业务发现),
which are reported to the user and must not be "fixed" just to pass.
"""
import argparse
import copy
import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as B  # noqa: E402
import contrast  # noqa: E402
import source_index  # noqa: E402

ATTR = re.compile(r"""data-(proposal|open|rule)\s*=\s*\\?["']([^"'\\]*)\\?["']""")
FLASH = re.compile(r"""\b(proposal|open|rule)\s*[:=]\s*["']([^"']+)["']""")      # { open: "Q-1" } or x.open = "Q-1"
VARIABLE = re.compile(r"""\b(proposal|open|rule)\s*[:=]\s*(?!["'\s])([A-Za-z_$][\w.$\[\]]*)""")  # { rule: why.rule }
EXTERNAL = re.compile(r"""(?:src|href)\s*=\s*\\?["']https?://|url\(\s*["']?https?://|\bfetch\s*\(|XMLHttpRequest|\bimport\s*\(""")
COMPONENT = re.compile(r"""data-component\s*=\s*\\?["']([^"'\\]+)\\?["']""")
COMPONENT_KEY = re.compile(r"""\bcomponent\s*:\s*["']([^"']+)["']""")  # c.confirm({component: "X"})
BUTTON = re.compile(r"<button\b[^>]*>(.*?)</button>")
TAG = re.compile(r"<[^>]+>")
CLASS_ATTR = re.compile(r"""\bclass\s*=\s*\\?["']([^"'\\]*)\\?["']""")
CONFIRM_TEXT = re.compile(r"""confirm\s*:\s*\{\s*text\s*:\s*["']([^"']*)["']""")
RAW_COLOR = re.compile(r"""(?:color|background|border|fill|stroke|outline)[\w-]*\s*:\s*[^;"'<>]*?(?:#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\()""")
UNESCAPED_TPL_HTML = re.compile(r"""`[^`]*?<[a-zA-Z][^`]*?\$\{\s*(?!(?:c\.esc|Proto\.esc|esc)\s*\()[^}]+\}[^`]*?`""", re.S)
UNESCAPED_INNER_HTML = re.compile(r"""\.innerHTML\s*[+]?=""")
SURFACE_UI_RE = re.compile(r"""<table\b|p-table|<form\b|<input\b|<select\b|<textarea\b|Proto\.action\s*\(""")
EMPTY_UI_RE = re.compile(r"""\bp-empty\b|!\s*[\w.]+\.length\b|\.length\s*===?\s*0\b|暂无|无数据|空状态""")
ERROR_UI_RE = re.compile(r"""\bkind\s*:\s*["']error["']|\bp-error\b|加载失败|请求失败|失败|拒绝""")
PERM_UI_RE = re.compile(r"""\bc\.role\b|\broles\s*:\s*\[|data-disabled-reason|\bdisabled\b|无权|权限""")
FALLBACK_UI_RE = re.compile(r"""\breturn\s+c\.flash\s*\(|data-p-close|\bc\.close\s*\(|\bp-pending\b|data-go\s*=|返回|取消""")
VAGUE_METRIC_RE = re.compile(
    r"""提升(?:用户)?体验|优化(?:用户)?体验|改善(?:用户)?体验|更好的(?:用户)?体验|更(?:加)?流畅|丝滑|优化效率|提升效率|提高效率|更高效|大幅提升|显著提升"""
    r"""|\b(?:improve|optimize|better)\s+(?:user\s+)?(?:experience|efficiency)\b|\bmore\s+seamless\b""",
    re.I,
)
METRIC_EXEMPT_RE = re.compile(r"""\d|待确认|\bO?Q-\d+\b|缺少基线|未设指标|不设指标""", re.I)
AI_DOC_RE = re.compile(
    r"""\bAI\b|\bLLM\b|大模型|模型(?:推理|输出|生成|判断|识别|预测|调用|兜底)|智能(?:体|推荐|识别|审核|分类|提取|生成|助手|问答)|置信度|自动化决策""",
)
AI_RULE_BOUNDARY_RE = re.compile(r"""硬规则|确定性|规则引擎|校验规则|前置校验|后置校验|白名单|黑名单|阈值|deterministic|hard\s+rule""", re.I)
AI_MODEL_BOUNDARY_RE = re.compile(r"""模型(?:负责|处理|生成|识别|判断|推理|提取)|交(?:由)?模型|(?:AI|LLM)\s*(?:负责|处理|生成|识别)|model\s+(?:handles|generates|classifies|predicts|extracts)""", re.I)
AI_FALLBACK_BOUNDARY_RE = re.compile(r"""兜底|接管|人工(?:复核|介入|审核|确认|接管|处理)|降级|回退|置信度低于|不确定时|模型失败|超时回退|fallback|human(?:-in-the-loop|\s+review|\s+takeover)""", re.I)
OPEN_MARKER_RE = re.compile(r"""待确认|\bTBD\b|暂定""", re.I)
STRICT_OPEN_MARKER_RE = re.compile(r"""\bTBD\b|暂定""", re.I)
OWNER_OR_GATE_RE = re.compile(
    r"""\bO?Q-\d+\b|data-open|\bopen\s*:|负责人|责任人|owner|@[A-Za-z0-9_\u4e00-\u9fff]+|由.{1,12}(?:确认|拍板|决定|负责)|评审(?:会|前)|立项前|发版前|上线前|排期前|\d{4}-\d{2}""",
    re.I,
)
COMMENT_BLOCK = re.compile(r"/\*.*?\*/", re.S)
COMMENT_LINE = re.compile(r"(?:^|(?<=[\s;]))(?<!:)//.*$", re.M)
KIND_OF_ATTR = {"open": "open", "rule": "rule"}
LEVELS = {"error": "必须修改", "finding": "业务发现", "note": "提示"}

# Literal proposal forms used by the runtime. Dynamic text needs review in the browser.
PROPOSAL_TEXT = (
    re.compile(r"""<[\w-]+\s+[^<>]*?\bdata-proposal\s*=\s*["'][^"']+["'][^<>]*>([^<>]+)</"""),
    re.compile(r"""\.flash\(\s*["']([^"'\n]+)["']\s*,\s*\{[^{}]*?\bproposal\s*:\s*["'][^"']+["']"""),
    re.compile(r"""\b(?:label|title|text)\s*:\s*["']([^"'\n]+)["']\s*,[^{}]*?\bproposal\s*:\s*["'][^"']+["']"""),
)


def statuses(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "status" and isinstance(v, str):
                yield v
            else:
                yield from statuses(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from statuses(v)


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


def _record_lists(obj):
    if isinstance(obj, dict):
        for v in obj.values():
            yield from _record_lists(v)
    elif isinstance(obj, list):
        if any(isinstance(v, dict) for v in obj):
            yield obj
        for v in obj:
            yield from _record_lists(v)


def annotations(pages):
    """Yield (file, line, kind, id) for every annotation written in page code."""
    for rel, src in pages:
        for n, line in enumerate(src.splitlines(), 1):
            for rx in (ATTR, FLASH):
                for m in rx.finditer(line):
                    for i in m.group(2).split():
                        yield rel, n, m.group(1), i
            for m in VARIABLE.finditer(line):
                yield rel, n, m.group(1), "${" + m.group(2) + "}"


def strip_comments(src):
    src = COMMENT_BLOCK.sub(lambda m: "\n" * m.group(0).count("\n"), src)
    return COMMENT_LINE.sub("", src)


def _with_message(text, rule):
    msg = rule.get("message", "")
    return f"{text}：{msg}" if msg else text


def primary_buttons(src):
    """Count class attributes that carry both p-btn and primary, ignoring comments."""
    return sum(1 for c in CLASS_ATTR.findall(strip_comments(src)) if {"p-btn", "primary"} <= set(c.split()))


def design_checks(p):
    out = []
    add = lambda level, code, where, msg: out.append((level, code, where, msg))
    d, m = p["design"], p["manifest"]
    confirmed = m.get("confirmed_text", [])
    files = p["pages"] + [(m.get("rules") or "rules.js", p["rules"])]
    reported = {}
    for rel, src in files:
        lines = strip_comments(src).splitlines()
        for n, line in enumerate(lines, 1):
            where = f"{rel}:{n}"
            for cm in list(COMPONENT.finditer(line)) + list(COMPONENT_KEY.finditer(line)):
                if cm.group(1) not in d["components"]:
                    add("error", "D1", where, f"组件「{cm.group(1)}」不在《{d['name']}》的组件清单中")
            for rule in d["content"].get("forbid", []):
                f = rule["text"]
                if f not in line:
                    continue
                hits = [t for t in confirmed if f in t and t in line]
                rest = line
                for t in hits:
                    rest = rest.replace(t, "")
                for t in hits:
                    reported.setdefault((t, f), where)
                if f in rest:
                    add("error", "D2", where, _with_message(f"出现规范禁用的「{f}」", rule))
            labels = [TAG.sub("", b).strip() for b in BUTTON.findall(line)] + [b.strip() for b in CONFIRM_TEXT.findall(line)]
            for rule in d["content"].get("button_forbid", []):
                if rule["text"] not in labels:
                    continue
                if rule["text"] in confirmed:
                    reported.setdefault((rule["text"], rule["text"]), where)
                else:
                    add("error", "D2", where, _with_message(f"按钮文字只有「{rule['text']}」", rule))
            if RAW_COLOR.search(line):
                add("error", "D4", where, "页面写死了颜色：用 runtime 的类名或主题令牌")
        if rel in dict(p["pages"]):
            primaries = primary_buttons(src)
            if primaries > 1:
                add("note", "D3", rel, f"这个页面的代码里有 {primaries} 个主按钮；规范要求每个视图一个，互斥分支可以忽略")
    for (t, f), first in reported.items():
        add("finding", "D2", "manifest.json",
            f"已确认文案「{t}」含有规范禁用的「{f}」：报告给用户，不要为了通过而改（首次出现在 {first}）")
    return out


def check_parts(p, all_themes=None, previous=None):
    """Return [(level, code, location, message)] for loaded prototype parts."""
    out = []
    add = lambda level, code, where, msg: out.append((level, code, where, msg))
    m = p["manifest"]
    pats = source_index.patterns(m)
    idx = source_index.index(p["source"], pats)
    known = source_index.all_ids(idx)
    used = {"open": set()}

    if previous is not None:
        old = previous["manifest"]
        prior = source_index.index(previous["source"], source_index.patterns(old))
        for key in sorted(set(prior["open"]) | set(prior.get("resolved", {}))):
            if key not in idx["open"] and key not in idx.get("resolved", {}):
                add("finding", "T4", m["source"], f"旧版问题 {key} 在新版来源中缺失，请核对编号和决策记录")
            elif key in prior.get("resolved", {}) and key in idx["open"]:
                add("finding", "T4", m["source"], f"旧版已决问题 {key} 在新版来源中重新待确认，请核对决策")
        for text in sorted(set(old.get("confirmed_text", [])) - set(m.get("confirmed_text", []))):
            add("finding", "W4", "manifest.json", f"旧版已确认文案「{text}」不在新版确认清单中，请核对变更依据")

    pages = [(rel, strip_comments(src)) for rel, src in p["pages"]]
    for rel, n, kind, i in annotations(pages):
        where = f"{rel}:{n}"
        if "${" in i or "+" in i:
            add("note", "N2", where, f"标注编号 '{i}' 是运行时才确定的，无法核对；能写死的编号请写死")
            continue
        if i not in known:
            add("error", "T1", where, f"data-{kind}='{i}' 在来源中找不到")
            continue
        want = KIND_OF_ATTR.get(kind)
        if want and i not in idx.get(want, {}):
            add("error", "T3", where, f"data-{kind} 只能用{ {'open': '待确认事项', 'rule': '规则'}[kind] }编号，'{i}' 不是")
        if kind == "open":
            used["open"].add(i)

    question = source_index.id_pattern(pats["open"])
    excused = {match.group(1) for line in p["trace"].splitlines()
               if re.search(r"不涉及|not covered", line, re.I) for match in question.finditer(line)}
    for q in sorted(set(idx["open"]) - used["open"] - excused):
        add("error", "T2", m.get("trace") or "trace.md", f"待确认事项 {q} 既没有在原型里标出，也没有在追溯表中写明「不涉及」及原因")

    role_ids = {r.get("id") for r in m["roles"]}
    seen = set()
    covered = set()
    for s in p["scenarios"]:
        sid = s.get("id", "?")
        if sid in seen:
            add("error", "S4", m["scenarios"], f"场景 id '{sid}' 重复")
        seen.add(sid)
        for a in s.get("acceptance") or []:
            if a not in idx.get("acceptance", {}):
                add("error", "S1", m["scenarios"], f"场景 '{sid}' 引用的验收编号 {a} 在来源中找不到")
            covered.add(a)
        if s.get("role") and s["role"] not in role_ids:
            add("error", "S3", m["scenarios"], f"场景 '{sid}' 的角色 '{s['role']}' 不在 manifest.roles 中")
        for st in sorted(set(statuses(s.get("data")))):
            if st not in m.get("states", []):
                add("error", "C2", m["scenarios"], f"场景 '{sid}' 用了状态「{st}」，不在 manifest.states 中：原型不能新增状态")
    missing = sorted(set(idx.get("acceptance", {})) - covered)
    if missing:
        add("note", "N1", m["scenarios"], f"未覆盖的验收场景：{'、'.join(missing)}。不能在界面上演示的，在追溯表中说明")

    if p.get("worst_case"):
        wc_file = m.get("worst_case") or "worst-case.json"
        wc_data = p["worst_case"].get("data")
        for st in sorted(set(statuses(wc_data))):
            if st not in m.get("states", []):
                add("error", "C2", wc_file, f"最坏情况数据用了状态「{st}」，不在 manifest.states 中：原型不能新增状态")
        max_str = max((len(s) for s in _strings(wc_data)), default=0)
        record_lists = list(_record_lists(wc_data))
        max_list = max((len(lst) for lst in record_lists), default=0)
        if max_str < 24:
            add("note", "N3", wc_file, f"最坏情况数据缺少超长文本（当前最长 {max_str} 字符）：建议加入超长名称、两行标题或无空格长字符串")
        if record_lists and max_list < 20:
            add("note", "N3", wc_file, f"最坏情况数据的列表最多只有 {max_list} 条：建议扩充到 20–40 条以测试滚动、分页与高密度布局")

    for st in m.get("states", []):
        if st not in p["source"]:
            add("finding", "C1", "manifest.json", f"状态「{st}」在来源中没有出现：确认来源是否定义了它")
    shown = "\n".join([src for _, src in pages] + [strip_comments(p["rules"]), json.dumps(p["scenarios"], ensure_ascii=False)])
    for t in m.get("confirmed_text", []):
        if t not in p["source"]:
            add("finding", "W2", "manifest.json", f"已确认文案「{t}」在来源中没有出现：不要把建议文案列为已确认")
        if t not in shown:
            add("error", "W1", "manifest.json", f"已确认文案「{t}」没有在页面、规则或场景数据中原样出现")
    for rel, src in pages:
        for pattern in PROPOSAL_TEXT:
            for match in pattern.finditer(src):
                text = match.group(1).strip()
                if text in m.get("confirmed_text", []):
                    line = src.count("\n", 0, match.start()) + 1
                    add("error", "W3", f"{rel}:{line}", f"已确认文案「{text}」被标为建议，请核对标注")

    for rel, src in p["pages"] + [(m.get("rules") or "rules.js", p["rules"])]:
        for n, line in enumerate(src.splitlines(), 1):
            if EXTERNAL.search(line):
                add("error", "B1", f"{rel}:{n}", "原型不能请求外部资源或网络：资源要内联，数据写进场景")

    # SEC-2: validate manifest file slugs and role/scenario/page IDs
    for field_name in ("source", "rules", "scenarios", "worst_case", "trace", "design"):
        if m.get(field_name):
            try:
                B.validate_rel_slug_path(m[field_name], f"manifest.{field_name}")
            except B.BuildError as e:
                add("error", "SEC-2", "manifest.json", str(e))
    for rel in m.get("pages", []):
        try:
            B.validate_rel_slug_path(rel, "manifest.pages")
        except B.BuildError as e:
            add("error", "SEC-2", "manifest.json", str(e))
    for r in m.get("roles", []):
        rid = r.get("id", "")
        if not isinstance(rid, str) or not B.SLUG_RE.fullmatch(rid.replace("_", "-")):
            add("error", "SEC-2", "manifest.json", f"角色 id '{rid}' 含非法字符，禁止 ..、斜杠、空格及 HTML 特殊字符")
    for s in p["scenarios"]:
        sid = s.get("id", "")
        if not isinstance(sid, str) or not B.SLUG_RE.fullmatch(sid.replace("_", "-")):
            add("error", "SEC-2", m["scenarios"], f"场景 id '{sid}' 含非法字符，禁止 ..、斜杠、空格及 HTML 特殊字符")

    # SEC-3: dynamic HTML interpolation in page templates must pass through c.esc(...)
    for rel, src in pages:
        for match in UNESCAPED_TPL_HTML.finditer(src):
            line = src.count("\n", 0, match.start()) + 1
            add("error", "SEC-3", f"{rel}:{line}", "HTML 模板字符串拼入动态字段必须经过 c.esc(...) 转义，禁止未转义直接拼接")
        for n, line in enumerate(src.splitlines(), 1):
            if UNESCAPED_INNER_HTML.search(line):
                add("error", "SEC-3", f"{rel}:{n}", "禁止在页面代码中直接写入 innerHTML，应返回经 c.esc(...) 转义的模板")

    # SEC-4: dangerous protocols, inline event handlers, and unwhitelisted external scripts
    for where, msg in B.sec4_problems(p):
        add("error", "SEC-4", where, msg)

    # SEM-1: list/form/async prototypes must cover non-happy-path states (not Happy-Path-only)
    combined_ui = "\n".join(src for _, src in pages)
    combined_all = combined_ui + "\n" + strip_comments(p["rules"])
    if SURFACE_UI_RE.search(combined_ui):
        has_empty = bool(EMPTY_UI_RE.search(combined_all))
        has_error = bool(ERROR_UI_RE.search(combined_all))
        has_perm = bool(PERM_UI_RE.search(combined_all)) or len(m.get("roles", [])) > 1 and "roles" in combined_ui
        has_fallback = bool(FALLBACK_UI_RE.search(combined_all))
        covered_dims = sum((has_empty, has_error, has_perm, has_fallback))
        if not has_error or covered_dims < 2:
            add("error", "SEM-1", "pages", "涉及列表、表单或交互动作的原型不能只交顺畅流程（Happy Path），须显式覆盖空状态、失败提示、无权限或异常回退场景")

    # SEM-2: vague qualitative claims without measurable indicators
    src_fence = ""
    for n, raw_line in enumerate(p["source"].splitlines(), 1):
        st_line = raw_line.strip()
        f_m = re.match(r"`{3,}|~{3,}", st_line)
        if src_fence:
            if st_line.startswith(src_fence):
                src_fence = ""
            continue
        if f_m:
            src_fence = f_m.group(0)
            continue
        if VAGUE_METRIC_RE.search(st_line) and not METRIC_EXEMPT_RE.search(st_line):
            add("error", "SEM-2", f"{m['source']}:{n}", "命中“提升体验 / 更流畅 / 优化效率”等模糊表述且无量化指标或待确认编号")

    # SEM-4: AI / automation boundary warning
    if AI_DOC_RE.search(p["source"]):
        full_doc = p["source"] + "\n" + p["trace"] + "\n" + combined_all
        missing_ai = []
        if not AI_RULE_BOUNDARY_RE.search(full_doc):
            missing_ai.append("哪些步走硬规则")
        if not AI_MODEL_BOUNDARY_RE.search(full_doc):
            missing_ai.append("哪些步交模型")
        if not AI_FALLBACK_BOUNDARY_RE.search(full_doc):
            missing_ai.append("模型不确定或失败时谁接管兜底")
        if missing_ai:
            add("note", "SEM-4", m["source"], f"涉及 AI/自动化的规格与原型需回答三件事，当前缺少：{'、'.join(missing_ai)}")

    # SEM-5: open question tracking warning (待确认 / TBD / 暂定 must attach owner or decision gate)
    for rel, src in pages:
        for n, line in enumerate(src.splitlines(), 1):
            if OPEN_MARKER_RE.search(line) and not OWNER_OR_GATE_RE.search(line):
                add("note", "SEM-5", f"{rel}:{n}", "原型正文出现“待确认 / TBD / 暂定”但未绑定 data-open 决策编号或责任人，不允许进入正式评审")
    for n, line in enumerate(p["source"].splitlines(), 1):
        st_line = line.strip()
        if not st_line or st_line.startswith("#"):
            continue
        if STRICT_OPEN_MARKER_RE.search(st_line) and not OWNER_OR_GATE_RE.search(st_line):
            add("note", "SEM-5", f"{m['source']}:{n}", "来源正文出现“TBD / 暂定”但未附带责任人或决策节点，不允许进入正式评审")
        elif "待确认" in st_line and not idx["open"] and not idx.get("resolved") and not OWNER_OR_GATE_RE.search(st_line):
            add("note", "SEM-5", f"{m['source']}:{n}", "来源正文出现“待确认”但未挂账到责任人或决策节点，不允许进入正式评审")

    theme_set = all_themes if all_themes is not None else B.themes_for(p)
    for name, t in theme_set.items():
        where = f"design.json themes/{name}" if p.get("design") else f"themes/{name}.json"
        bad_color = False
        for k, v in t.items():
            if k == "label":
                continue
            valid = B.SIZE_TOKEN_RE.fullmatch(v) if k in ("radius", "font_size") else B.HEX_COLOR_RE.fullmatch(v)
            if not isinstance(v, str) or B.FORBIDDEN_STYLE_RE.search(v) or not valid:
                add("error", "SEC-1", where, f"主题令牌 {k} 只允许受控数值或 #rgb/#rrggbb 色值，禁止引号、尖括号、分号与 url()")
                bad_color = True
        if not bad_color:
            for msg in contrast.problems(t):
                add("error", "B2", where, msg)
    if p.get("design"):
        out += design_checks(p)
    return out


def check(manifest_path, previous=None):
    path = manifest_path
    try:
        parts = B.load(path)
        baseline = None
        if previous:
            path = previous
            baseline = B.load(path)
    except (B.BuildError, OSError, json.JSONDecodeError) as e:
        code = getattr(e, "code", None) or "M1"
        return [("error", code, str(path), str(e))]
    return check_parts(parts, previous=baseline)


def report(items):
    for level, code, where, msg in sorted(items, key=lambda x: ["error", "finding", "note"].index(x[0])):
        print(f"{LEVELS[level]} {where} [{code}] {msg}")
    if not items:
        print("通过")
    if any(x[0] == "error" for x in items):
        return 1
    return 2 if any(x[0] == "finding" for x in items) else 0


# ---------- selftest: every check must fire on a deliberately broken example ----------

def _example():
    return B.load(B.SKILL / "assets" / "example" / "manifest.json")


def _page(p, fn):
    p["pages"] = [(rel, fn(src)) for rel, src in p["pages"]]


MUTATIONS = [
    ("T1", "标注了来源中没有的编号", lambda p: _page(p, lambda s: s.replace('data-rule="FR-B01"', 'data-rule="FR-B99"'))),
    ("T2", "待确认事项既没标出也没说明", lambda p: p.update(trace=p["trace"].replace("Q-02", "Q-0x"))),
    ("T3", "data-open 用了规则编号", lambda p: _page(p, lambda s: s.replace('data-open="Q-01"', 'data-open="FR-B01"'))),
    ("S1", "场景引用不存在的验收编号", lambda p: p["scenarios"][0].update(acceptance=["AC-99"])),
    ("S3", "场景角色未声明", lambda p: p["scenarios"][0].update(role="admin")),
    ("S4", "场景 id 重复", lambda p: p["scenarios"][1].update(id=p["scenarios"][0]["id"])),
    ("C2", "场景数据里新增了状态", lambda p: p["scenarios"][0]["data"]["devices"][0].update(status="维修中")),
    ("C1", "manifest 声明了来源中没有的状态", lambda p: p["manifest"]["states"].append("报废")),
    ("W1", "已确认文案没在页面出现", lambda p: p["manifest"]["confirmed_text"].append("待确认事项")),
    ("W2", "把建议文案列为已确认", lambda p: p["manifest"]["confirmed_text"].append("借用成功啦")),
    ("W3", "已确认文案被标为建议", lambda p: _page(p, lambda s: s.replace('label: "设备"', 'label: "设备", proposal: "FR-B01"'))),
    ("B1", "页面请求外部资源", lambda p: _page(p, lambda s: s + '\nfetch("https://example.com/api");\n')),
    ("N1", "验收场景未覆盖", lambda p: p.update(scenarios=p["scenarios"][:1])),
    ("N2", "动态拼出的标注编号", lambda p: _page(p, lambda s: s.replace('data-open="Q-01"', 'data-open="${q}"'))),
    ("N3", "最坏情况数据过于干净或行数太少", lambda p: p.update(worst_case={"data": {"devices": [{"id": "d1", "name": "投影仪", "status": "可借"}]}})),
    ("SEC-2", "manifest 路径或 slug 含非法字符", lambda p: p["manifest"].update(pages=["../bad page.js"])),
    ("SEC-3", "HTML 模板拼入未转义动态字段", lambda p: _page(p, lambda s: s + "\nvar raw = `<div>${d.name}</div>`;\n")),
    ("SEC-4", "链接或交互含 javascript: 协议或内联事件", lambda p: _page(p, lambda s: s + '\nvar a = \'<a href="javascript:alert(1)" onclick="x()">x</a>\';\n')),
    ("SEM-1", "列表/表单原型只有顺畅流程（缺异常/空状态）", lambda p: (p.update(rules=""), _page(p, lambda _: 'Proto.page("devices", {label: "设备", render: function(c){ return "<table class=\\"p-table\\"><tr><td>可借 已借出</td></tr></table>"; }});'))),
    ("SEM-2", "出现模糊体验/效率表述且无量化指标", lambda p: p.update(source=p["source"] + "\n本次改版旨在提升体验，让流程更流畅并优化效率。\n")),
    ("SEM-4", "涉及 AI 但缺少硬规则/模型/兜底边界", lambda p: p.update(source=p["source"] + "\n系统引入 AI 大模型智能识别归还照片。\n")),
    ("SEM-5", "出现待确认/TBD/暂定但未挂账到责任人或决策节点", lambda p: _page(p, lambda s: s + '\nvar tbd = "<p>超期罚款规则 TBD</p>";\n')),
]


def _designed():
    p = _example()
    p["design"] = B.design.load(B.SKILL / "assets" / "design-example" / "design.json")
    _page(p, lambda s: s.replace('<span class="p-tag">', '<span class="p-tag" data-component="StatusBadge">'))
    return p


DESIGN_MUTATIONS = [
    ("D1", "用了规范之外的组件名", lambda p: _page(p, lambda s: s + '\nvar x = \'<div data-component="Foo"></div>\';\n')),
    ("D2", "文案用了规范禁用的字", lambda p: _page(p, lambda s: s + '\nc.flash("请您稍后再试");\n')),
    ("D3", "一个页面两个主按钮", lambda p: _page(p, lambda s: s + '\nvar b = \'<button class="p-btn primary">再借</button>\';\n')),
    ("D4", "页面写死颜色", lambda p: _page(p, lambda s: s + '\nvar t = \'<p style="color: #ff0000">x</p>\';\n')),
]
THEME_MUTATION = ("B2", "主题文字对比度不足")
ALL_CODES = {
    "T1", "T2", "T3", "T4", "S1", "S3", "S4", "C1", "C2", "W1", "W2", "W3", "W4",
    "B1", "B2", "N1", "N2", "N3", "M1", "D1", "D2", "D3", "D4",
    "SEC-1", "SEC-2", "SEC-3", "SEC-4", "SEM-1", "SEM-2", "SEM-4", "SEM-5",
}


def selftest():
    bad = 0
    base = _example()
    clean = check_parts(base)
    if clean:
        print(f"  FAIL  示例本身应当通过：{clean}")
        bad += 1
    covered = set()
    for code, what, fn in MUTATIONS:
        p = copy.deepcopy(base)
        fn(p)
        got = {c for _, c, _, _ in check_parts(p)}
        hit = code in got
        covered |= {code} if hit else set()
        bad += not hit
        print(f"  {'DETECTED' if hit else 'MISSED  '}  {code:<3} {what}" + ("" if hit else f"（实际：{sorted(got)}）"))
    revised = copy.deepcopy(base)
    revised["source"] = revised["source"].replace("Q-02", "Q-20")
    revised["manifest"]["confirmed_text"].pop()
    for level, code, _, message in check_parts(revised, previous=base):
        if level == "finding" and code in ("T4", "W4"):
            covered.add(code)
            print(f"  DETECTED  {code:<3} {message}")
    designed = _designed()
    clean = check_parts(designed)
    if clean:
        print(f"  FAIL  带规范包的示例本身应当通过：{clean}")
        bad += 1
    for code, what, fn in DESIGN_MUTATIONS:
        p = copy.deepcopy(designed)
        fn(p)
        got = {c for _, c, _, _ in check_parts(p)}
        hit = code in got
        covered |= {code} if hit else set()
        bad += not hit
        print(f"  {'DETECTED' if hit else 'MISSED  '}  {code:<3} {what}" + ("" if hit else f"（实际：{sorted(got)}）"))
    weak = {"x": dict(B.themes()["neutral"], text="#B0B4BA")}
    if any(c == "B2" for _, c, _, _ in check_parts(copy.deepcopy(base), weak)):
        covered.add("B2")
        print(f"  DETECTED  B2  {THEME_MUTATION[1]}")
    else:
        bad += 1
        print(f"  MISSED    B2  {THEME_MUTATION[1]}")
    injected_theme = {"x": dict(B.themes()["neutral"], text='#000;background:url("x")')}
    if any(c == "SEC-1" for _, c, _, _ in check_parts(copy.deepcopy(base), injected_theme)):
        covered.add("SEC-1")
        print("  DETECTED  SEC-1 主题颜色含非法样式或 url() 注入")
    else:
        bad += 1
        print("  MISSED    SEC-1 主题颜色含非法样式或 url() 注入")
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "manifest.json").write_text('{"title": "x"}', encoding="utf-8")
        if any(c == "M1" for _, c, _, _ in check(Path(td) / "manifest.json")):
            covered.add("M1")
            print("  DETECTED  M1  manifest 缺字段")
        else:
            bad += 1
            print("  MISSED    M1  manifest 缺字段")
    left = sorted(ALL_CODES - covered)
    if left:
        bad += len(left)
        print(f"  没有改坏样例的检查：{left}")
    print("SELFTEST PASS" if not bad else f"SELFTEST FAIL：{bad} 处")
    return 1 if bad else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check a saan-prototype source directory")
    ap.add_argument("manifest", nargs="?")
    ap.add_argument("--previous", help="同一原型修订前的完整目录中的 manifest.json，用于比对问题编号和已确认文案")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.manifest:
        ap.error("需要 manifest.json 路径，或 --selftest")
    return report(check(a.manifest, previous=a.previous))


if __name__ == "__main__":
    sys.exit(main())
