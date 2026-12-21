"""Input validation before layout. Business findings remain renderer rules."""
import datetime
import json
import math
import re
from pathlib import Path

try:
    import yaml
except ImportError:  # only YAML specs need PyYAML; .json specs use the standard library
    yaml = None


HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
FORBIDDEN_STYLE_RE = re.compile(r"""["'<>]|;|url\s*\(""", re.I)
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")

PALETTE_COLORS = {
    "paper": "#FFFFFF", "rule": "#DCE2EB", "ink": "#1E2430", "muted": "#526074", "soft": "#4A5568",
    "node": "#E5EAF1", "hub": "#CFD7E3", "node_text": "#1E2430", "frame": "#BAC4D3",
    "header": "#1E2430", "meta": "#5E62D6", "ai_fill": "#FEF3E2", "ai_stroke": "#EBB873",
    "gray": "#3370FF", "blue": "#1456F0",
}
THEME_COLOR_KEYS = frozenset({
    "accent", "accent_tint", "accent_zone", "sys_int", "sys_int_text", "sys_int_stroke",
    "sys_ext", "sys_ext_text", "sys_ext_stroke", "zone", "zone_core", "zone_warm",
    "neutral", "core", "warm",
})
PALETTE_KEYS = frozenset(set(PALETTE_COLORS) | THEME_COLOR_KEYS | {"none"})


def is_hex_color(value):
    return isinstance(value, str) and bool(HEX_COLOR_RE.fullmatch(value))


class SpecError(ValueError):
    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code


def fail(path, message, code=None):
    prefix = f"[{code}] " if code else ""
    raise SpecError(f"{prefix}{path}: {message}", code=code)


def validate_color(value, path="color", allow_none_keyword=True, allow_theme_keys=True):
    if not isinstance(value, str) or not value or FORBIDDEN_STYLE_RE.search(value):
        fail(path, "颜色与样式只允许 #rgb/#rrggbb 或预定义色板 key，禁止引号、尖括号、分号与 url()", code="SEC-1")
    if HEX_COLOR_RE.fullmatch(value):
        return value
    allowed = set(PALETTE_COLORS)
    if allow_theme_keys:
        allowed |= THEME_COLOR_KEYS
    if allow_none_keyword:
        allowed.add("none")
    if value not in allowed:
        fail(path, "颜色与样式只允许 #rgb/#rrggbb 或预定义色板 key，禁止引号、尖括号、分号与 url()", code="SEC-1")
    return value


def validate_slug(value, path="slug"):
    if not isinstance(value, str) or not SLUG_RE.fullmatch(value):
        fail(path, f"'{value}' 必须匹配 ^[a-z0-9][a-z0-9-]*$，禁止 ..、斜杠、空格及 HTML 特殊字符", code="SEC-2")
    return value


def validate_file_slug(file_path, path="spec",
                       suffixes=(".wb.json", ".result.json", ".yaml", ".yml", ".json", ".html", ".svg", ".png")):
    raw = str(file_path)
    p = Path(raw)
    if ".." in p.parts:
        fail(path, f"路径 '{raw}' 禁止包含 '..'", code="SEC-2")
    name = p.name
    if not name or re.search(r"""[\s<>"'&;/\\]""", name):
        fail(path, f"文件名 '{name}' 禁止包含斜杠、空格及 HTML 特殊字符", code="SEC-2")
    stem = name
    lower = name.lower()
    for suf in suffixes:
        if lower.endswith(suf):
            stem = name[:-len(suf)]
            break
    else:
        stem = p.stem
    return validate_slug(stem, path)


def mapping(value, path):
    if not isinstance(value, dict):
        fail(path, "需要对象（键值表）")
    return value


def text(value, path):
    if not isinstance(value, str) or not value.strip():
        fail(path, "需要非空字符串")


def required(obj, keys, path):
    for key in keys:
        if key not in obj:
            fail(f"{path}.{key}", "缺少必填字段")


def records(obj, key, required_keys=(), path="spec"):
    value = obj.get(key, [])
    if value is None:
        return []
    if not isinstance(value, list):
        fail(f"{path}.{key}", "需要列表")
    for i, item in enumerate(value):
        loc = f"{key}[{i}]" if path == "spec" else f"{path}.{key}[{i}]"
        mapping(item, loc)
        required(item, required_keys, loc)
    return value


def references(value, path):
    values = value if isinstance(value, list) else [value]
    if not values:
        fail(path, "需要至少一个节点引用")
    for i, ref in enumerate(values):
        text(ref, f"{path}[{i}]")


def date_value(value, path):
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    try:
        parts = [int(p) for p in str(value).replace("/", "-").replace(".", "-").split("-")]
        if len(parts) == 2:
            parts.append(1)
        if len(parts) != 3:
            raise ValueError()
        return datetime.date(*parts)
    except (TypeError, ValueError, OverflowError):
        fail(path, "需要有效日期 YYYY-MM 或 YYYY-MM-DD")


def load_spec(path):
    """Read a .json spec with the standard library, anything else as YAML (needs PyYAML)."""
    validate_file_slug(path, "spec")
    try:
        raw = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeError) as ex:
        raise SpecError(f"{path}: 无法读取 spec（{ex.__class__.__name__}）") from ex
    if Path(path).suffix.lower() == ".json":
        try:
            spec = json.loads(raw)
        except json.JSONDecodeError as ex:
            raise SpecError(f"{path}: JSON 第 {ex.lineno} 行，第 {ex.colno} 列；{ex.msg}") from ex
        except RecursionError as ex:
            raise SpecError(f"{path}: JSON 嵌套过深") from ex
        validate_spec(spec)
        return spec
    if yaml is None:
        raise SpecError(f"{path}: 读取 YAML spec 需要 PyYAML：用 uv run scripts/render.py 运行、"
                        f"pip install -r requirements.txt，或把 spec 写成 .json（只需 Python 标准库）")
    try:
        spec = yaml.safe_load(raw)
    except yaml.YAMLError as ex:
        mark = getattr(ex, "problem_mark", None)
        location = f"第 {mark.line + 1} 行，第 {mark.column + 1} 列" if mark else "格式错误"
        raise SpecError(f"{path}: YAML {location}；{getattr(ex, 'problem', '无法解析')}") from ex
    except (ValueError, OverflowError) as ex:
        raise SpecError(f"{path}: YAML 标量值无效（例如日期越界）：{ex}") from ex
    validate_spec(spec)
    return spec


def validate_spec(spec):
    mapping(spec, "spec")
    layout = spec.get("layout", "stages")
    if layout not in ("stages", "layers", "er", "org", "fishbone", "timeline", "quadrant", "idef0"):
        fail("layout", "无效的图示布局")
    for key, choices in {
        "orientation": ("horizontal", "vertical"),
        "language": ("en", "zh-CN"),
        "titlebar": ("plain", "outline", "gray", "brand", "dark"),
        "column_semantics": ("roles", "stages", "layout"),
        "profile": ("dfd", "audit", "opportunity"),
        "system_style": ("split", "unified"),
        "connector_style": ("solid", "dotted", "dashed"),
    }.items():
        if key in spec and spec[key] not in choices:
            fail(key, "可选值：" + " / ".join(choices))
    if "brand" in spec:
        validate_color(spec["brand"], "brand", allow_none_keyword=False, allow_theme_keys=False)
    if "system_color" in spec and spec["system_color"] is not None:
        validate_color(spec["system_color"], "system_color", allow_none_keyword=False)
    for i, ov in enumerate(records(spec, "overlays")):
        fill = ov.get("fill")
        if fill is not None and fill != "":
            validate_color(fill, f"overlays[{i}].fill", allow_none_keyword=False)
        if "title_align" in ov and ov["title_align"] not in ("left", "center", "right"):
            fail(f"overlays[{i}].title_align", "可选值：left / center / right")

    # Shared scalar fields, including nested nodes, blocks and path steps.
    def walk(value, path="spec"):
        if isinstance(value, list):
            for i, item in enumerate(value):
                walk(item, f"{path}[{i}]")
        elif isinstance(value, dict):
            for key, item in value.items():
                loc = f"{path}.{key}"
                if key in ("fill", "stroke", "color"):
                    if item is not None and not (key == "fill" and item == "" and path.startswith("spec.overlays[")):
                        validate_color(item, loc, allow_none_keyword=(key != "color"))
                elif key == "style":
                    fail(loc, "禁止直接传入内联 style，请使用语义 kind 或受控色板 key", code="SEC-1")
                elif key == "dash" and item is not None:
                    if not isinstance(item, str) or not re.fullmatch(r"\d+(?:\.\d+)?(?:,\d+(?:\.\d+)?)*", item):
                        fail(loc, "dash 仅允许逗号分隔的数字序列", code="SEC-1")
                if key in ("id", "label", "actor", "title", "sub") and item is not None:
                    if not isinstance(item, str):
                        fail(loc, "需要字符串")
                    if key in ("id", "actor"):
                        text(item, loc)
                if (key in ("core", "main", "frame", "break", "swimlane", "vertical") or (key == "align" and path == "spec")) \
                        and not isinstance(item, bool):
                    fail(loc, "需要 true 或 false")
                numeric = key in ("row", "lane", "drow", "width", "entity_w", "lanes", "grid", "row_step", "cols", "height", "w", "size", "step_wrap") or (key in ("x", "y") and path != "spec")
                if numeric and item is not None:
                    if isinstance(item, bool) or not isinstance(item, (int, float)) or not math.isfinite(item):
                        fail(loc, "需要有限数值")
                    if key in ("width", "entity_w", "lanes", "grid", "row_step", "cols", "height", "w", "size", "step_wrap") and item <= 0:
                        fail(loc, "必须大于 0")
                    if key in ("lanes", "grid", "cols", "span") and int(item) != item:
                        fail(loc, "需要整数")
                walk(item, loc)
    walk(spec)

    if layout == "stages":
        cols = records(spec, "columns", ("id",))
        if not cols:
            fail("columns", "需要至少一个阶段或角色列")
        ids = []
        for i, col in enumerate(cols):
            text(col["id"], f"columns[{i}].id")
            if col["id"] in ids:
                fail(f"columns[{i}].id", "列 id 重复")
            ids.append(col["id"])
        def node(n, path):
            required(n, ("label", "col"), path)
            text(n["label"], path + ".label")
            if n["col"] not in ids:
                fail(path + ".col", "引用了不存在的列")
        for i, n in enumerate(records(spec, "nodes")):
            node(n, f"nodes[{i}]")
        for key in ("groups", "containers"):
            for i, group in enumerate(records(spec, key, ("id", "col", "items"))):
                if not isinstance(group["items"], list):
                    fail(f"{key}[{i}].items", "需要列表")
                for j, item in enumerate(group["items"]):
                    if isinstance(item, dict):
                        required(item, ("label",), f"{key}[{i}].items[{j}]")
                    elif item is not None and not isinstance(item, str):
                        fail(f"{key}[{i}].items[{j}]", "需要文字或节点对象")
        if "paths" in spec:
            paths = mapping(spec["paths"], "paths")
            for i, row in enumerate(records(paths, "rows", path="paths")):
                for j, n in enumerate(records(row, "steps", path=f"paths.rows[{i}]")):
                    node(n, f"paths.rows[{i}].steps[{j}]")
            records(paths, "edges", ("from", "to"), "paths")
        for i, sec in enumerate(records(spec, "sections", ("label", "row"))):
            text(sec["label"], f"sections[{i}].label")
            if sec["row"] < 0:
                fail(f"sections[{i}].row", "不能小于 0")
        records(spec, "edges", ("from", "to"))
    elif layout == "layers":
        def items(obj, key, path):
            value = obj.get(key, [])
            if not isinstance(value, list):
                fail(path + "." + key, "需要列表")
            for j, item in enumerate(value):
                loc = f"{path}.{key}[{j}]"
                if isinstance(item, dict):
                    required(item, ("label",), loc)
                    if item.get("kind", "chip") not in ("chip", "white", "internal", "external", "core", "ai", "special", "more"):
                        fail(loc + ".kind", "无效的分层图条目样式")
                else:
                    text(item, loc)
        for i, layer in enumerate(records(spec, "layers", ("id", "blocks"))):
            for j, block in enumerate(records(layer, "blocks", path=f"layers[{i}]")):
                loc = f"layers[{i}].blocks[{j}]"
                items(block, "items", loc)
                for k, stage in enumerate(records(block, "stages", ("steps",), loc)):
                    items(stage, "steps", f"{loc}.stages[{k}]")
                    if not stage["steps"]:
                        fail(f"{loc}.stages[{k}].steps", "需要至少一个步骤")
        for i, side in enumerate(records(spec, "side", ("id",))):
            for j, section in enumerate(records(side, "sections", path=f"side[{i}]")):
                loc = f"side[{i}].sections[{j}]"
                items(section, "items", loc)
                if "span" in section and (not isinstance(section["span"], list) or len(section["span"]) != 2):
                    fail(loc + ".span", "需要起始层和结束层两个引用")
        if "rails" in spec:
            rails = mapping(spec["rails"], "rails")
            for side in ("left", "right"):
                if side in rails:
                    items(rails, side, "rails")
        records(spec, "links", ("from", "to"))
    elif layout == "er":
        for i, entity in enumerate(records(spec, "entities", ("id", "label"))):
            if "fields" in entity and not isinstance(entity["fields"], list):
                fail(f"entities[{i}].fields", "需要列表")
        records(spec, "relations", ("from", "to"))
    elif layout == "org":
        def orgs(obj, key, path):
            for i, item in enumerate(records(obj, key, ("label",), path)):
                orgs(item, "children", f"{path}.{key}[{i}]")
        orgs(spec, "orgs", "spec")
        records(spec, "scopes")
        records(spec, "grants", ("from", "to"))
    elif layout == "fishbone":
        required(spec, ("effect",), "spec")
        text(spec["effect"], "effect")
        for i, cat in enumerate(records(spec, "categories", ("label",))):
            if "causes" in cat and not isinstance(cat["causes"], list):
                fail(f"categories[{i}].causes", "需要列表")
            for j, cause in enumerate(cat.get("causes") or []):
                if isinstance(cause, dict):
                    required(cause, ("label",), f"categories[{i}].causes[{j}]")
                else:
                    text(cause, f"categories[{i}].causes[{j}]")
    elif layout == "timeline":
        for key in ("start", "end", "today"):
            if key in spec:
                date_value(spec[key], key)
        if "start" in spec and "end" in spec and date_value(spec["start"], "start") > date_value(spec["end"], "end"):
            # A month end includes the entire month, matching the renderer.
            end_text = str(spec["end"])
            same_month = str(spec["start"])[:7] == end_text[:7] and len(end_text) == 7
            if not same_month:
                fail("end", "时间轴结束不能早于开始")
        for i, m in enumerate(records(spec, "milestones", ("label", "date"))):
            for key in ("date", "plan"):
                if key in m:
                    date_value(m[key], f"milestones[{i}].{key}")
            if "status" in m and m["status"] not in ("done", "pending", "unknown"):
                fail(f"milestones[{i}].status", "可选值：done / pending / unknown")
        for i, phase in enumerate(records(spec, "phases", ("label", "from", "to"))):
            for key in ("from", "to"):
                date_value(phase[key], f"phases[{i}].{key}")
    elif layout == "quadrant":
        for key in ("x", "y"):
            required(spec, (key,), "spec")
            mapping(spec[key], key)
            required(spec[key], ("label",), key)
        if "quadrants" in spec:
            mapping(spec["quadrants"], "quadrants")
        if "focus" in spec:
            references(spec["focus"], "focus")
        for i, item in enumerate(records(spec, "items", ("label", "x", "y"))):
            if "from" in item:
                value = item["from"]
                if not isinstance(value, list) or len(value) != 2 or any(isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x) for x in value):
                    fail(f"items[{i}].from", "需要两个有限坐标值")
    elif layout == "idef0":
        records(spec, "activities", ("label",))
        records(spec, "inputs", ("to",))
        records(spec, "outputs", ("from",))
        records(spec, "flows", ("from", "to"))
        for key in ("controls", "mechanisms"):
            for i, obj in enumerate(records(spec, key, ("to",))):
                if not isinstance(obj["to"], list):
                    fail(f"{key}[{i}].to", "需要活动引用列表")

    verify = spec.get("verify")
    if verify is not None and verify is not False:
        if layout != "stages":
            fail("verify", "只支持阶段类图示")
        if verify is not True:
            mapping(verify, "verify")
            for key in ("start", "end", "nodes"):
                if key in verify:
                    references(verify[key], f"verify.{key}")
            for key in ("reachable", "terminates"):
                if key in verify and not isinstance(verify[key], bool):
                    fail(f"verify.{key}", "需要 true 或 false")
            for i, rule in enumerate(records(verify, "must_pass", ("before", "through"), "verify")):
                text(rule["before"], f"verify.must_pass[{i}].before")
                references(rule["through"], f"verify.must_pass[{i}].through")
            pairs = verify.get("separate", [])
            if not isinstance(pairs, list):
                fail("verify.separate", "需要岗位分离配对列表")
            for i, pair in enumerate(pairs):
                if not isinstance(pair, list) or len(pair) != 2:
                    fail(f"verify.separate[{i}]", "需要恰好两个节点引用")
                references(pair, f"verify.separate[{i}]")
    for i, accepted in enumerate(records(spec, "accept", ("code",))):
        for key in ("code", "match", "note"):
            if key in accepted:
                text(accepted[key], f"accept[{i}].{key}")
