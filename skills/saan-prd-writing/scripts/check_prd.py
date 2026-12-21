#!/usr/bin/env python3
"""Read-only Markdown PRD lint. See references/lint.md for scope and fixes."""
import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

LEVELS = {"error": "必须修改", "finding": "业务发现", "advice": "建议"}
RULES = {
    "ID1": ("error", "核对两处定义，保留一个权威定义，引用原编号。"),
    "ID2": ("error", "核对验收表关联列的编号，或用 --upstream 提供被引用的基线。"),
    "AC1": ("error", "从已确认规则补上可观察结果。未决条件移到问题表。"),
    "Q1": ("error", "按原编号恢复交接记录，已决事项保留决策和状态。"),
    "SEC-2": ("error", "将规格文件名与输出 slug 改为匹配 ^[a-z0-9][a-z0-9-]*$，移除 ..、斜杠、空格及 HTML 特殊字符。"),
    "SEM-1": ("error", "补充空状态、加载或处理失败、无权限拦截、异常回退中的关键非顺畅场景，禁止只交 Happy Path。"),
    "SEM-2": ("error", "将模糊定性表述替换为可测指标（耗时、准确率、报错率、人工介入率等），无基线时显式挂入 Q-xx 待确认。"),
    "REF1": ("finding", "核对本地定义和外部基线，勿按引用自行补写规则。"),
    "Q2": ("finding", "对照旧决策，确认是否授权重开，或补全状态。"),
    "Q3": ("finding", "请决策人核对暂定解释，未明确前保留备选解释和待定边界。"),
    "Q4": ("finding", "核对其他基线中是否已有该编号，新增问题应在项目最大编号后顺延。"),
    "AC2": ("finding", "核对该验收是否依赖尚未确认的判断，保留推导来源。"),
    "TXT1": ("finding", "对照确认清单和适用范围，核实是否有获准的文案变更。"),
    "AC3": ("advice", "检查已有场景是否间接覆盖，必要时补充关联编号。"),
    "AC4": ("advice", "补充可追溯的规则引用，或说明外部依据。"),
    "DOC1": ("advice", "核对文档范围和编号形式，未识别的部分须人工检查。"),
    "SEM-4": ("advice", "明确回答三件事：哪些步走硬规则、哪些步交模型、模型不确定或失败时谁接管兜底。"),
    "SEM-5": ("advice", "为待确认 / TBD / 暂定事项补齐责任人或决策节点（如 Q-xx），否则不允许进入正式评审。"),
}
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
SURFACE_RE = re.compile(
    r"列表|表格|表单|输入框|异步|接口(?:调用|请求|返回)|远程加载|回调|\b(?:list|table|form|async|api\s+call|webhook)\b",
    re.I,
)
SEM1_EMPTY_RE = re.compile(
    r"空状态|空数据|无数据|暂无|未选中|为空|缺少|无预约|\bempty\b|\bno\s+(?:data|records|items|selection)\b",
    re.I,
)
SEM1_FAIL_RE = re.compile(
    r"加载失败|请求失败|提交失败|处理失败|系统错误|超时|不可用|拒绝|校验不通过|不通过|失败|\b(?:error|fail|failed|failure|reject|rejected|timeout|unavailable)\b",
    re.I,
)
SEM1_PERM_RE = re.compile(
    r"无权|权限|非本人|其他用户|他人|非所管|无关员工|禁止操作|禁用|不可操作|\b(?:permission|unauthorized|forbidden|disabled)\b",
    re.I,
)
SEM1_FALLBACK_RE = re.compile(
    r"回退|回滚|保持原状|保持不变|保持原样|原预约不变|原记录不变|设备不变|投影仪不变|不修改|不变|重试|\b(?:rollback|fallback|preserve|unchanged|retry)\b",
    re.I,
)
VAGUE_CLAIM_RE = re.compile(
    r"提升(?:用户)?体验|优化(?:用户)?体验|改善(?:用户)?体验|更好的(?:用户)?体验|更(?:加)?流畅|丝滑|优化效率|提升效率|提高效率|更高效|大幅提升|显著提升"
    r"|\b(?:improve|optimize|better)\s+(?:user\s+)?(?:experience|efficiency)\b|\bmore\s+seamless\b",
    re.I,
)
METRIC_OR_DEFER_RE = re.compile(r"\d|待确认|\bO?Q-\d+\b|缺少基线|未设指标|不设指标|不设定", re.I)
OBJECTIVE_HEADING_RE = re.compile(r"^#{1,4}\s*(?:\d+(?:\.\d+)*\s*)?(?:项目目标|核心目标|业务目标|成功指标|objectives?|goals?|success\s+metrics?)\s*$", re.I)
AI_TRIGGER_RE = re.compile(
    r"\bAI\b|\bLLM\b|大模型|模型(?:推理|输出|生成|判断|识别|预测|调用|兜底)|智能(?:体|推荐|识别|审核|分类|提取|生成|助手|问答)|置信度|自动化决策",
)
AI_HARD_RULE_RE = re.compile(r"硬规则|确定性|规则引擎|校验规则|前置校验|后置校验|白名单|黑名单|阈值|deterministic|hard\s+rule", re.I)
AI_MODEL_STEP_RE = re.compile(
    r"模型(?:负责|处理|生成|识别|判断|推理|提取)|交(?:由)?模型|(?:AI|LLM)\s*(?:负责|处理|生成|识别)|model\s+(?:handles|generates|classifies|predicts|extracts)",
    re.I,
)
AI_FALLBACK_RE = re.compile(
    r"兜底|接管|人工(?:复核|介入|审核|确认|接管|处理)|降级|回退|置信度低于|不确定时|模型失败|超时回退|fallback|human(?:-in-the-loop|\s+review|\s+takeover)",
    re.I,
)
STRICT_OPEN_RE = re.compile(r"\bTBD\b|暂定", re.I)
OWNER_GATE_RE = re.compile(
    r"\bO?Q-\d+\b|\bFR-[A-Z]?\d+\b|负责人|责任人|owner|@[A-Za-z0-9_\u4e00-\u9fff]+|由.{1,12}(?:确认|拍板|决定|负责)|评审(?:会|前)|立项前|发版前|上线前|排期前|\d{4}-\d{2}",
    re.I,
)
DRAFT_DOC_RE = re.compile(r"草稿|虚构|\bdraft\b", re.I)
TOKEN = r"[A-Z][A-Z0-9]*-[A-Z]?[0-9]+"
ID = re.compile(r"(?<![A-Za-z0-9_-])(" + TOKEN + r")(?![A-Za-z0-9_-])")
STANDARD = re.compile(r"(?:FR-[A-Z]?|AC-|O?Q-|S-)[0-9]+$")
LIST = re.compile(r"^\s*(?:\d+[.)、]|[-*+]|#{1,6})\s+[*`]*(" + TOKEN
                  + r")(?:[*`]+\s+|[*`]*\s*[:：｜.、]|[*`]*\s+[-—]\s+)")
RESULT = re.compile(r"可观察结果|预期结果|^结果$|observable result|expected (?:result|outcome)|^result$", re.I)
LINK = re.compile(r"^(?:关联规则|规则编号|规则|相关规则|rule(?:s| ids?)?|linked rules?)$", re.I)
ASSUMED = re.compile(r"按[“「][^”」]+[”」]理解|编写者的理解|暂按.{1,24}(?:处理|执行)|assume[ds]? that", re.I)
INFERRED = re.compile(r"请评审确认(?!表述|文案|措辞)|推导.{0,12}待确认|pending (?:review|confirmation)", re.I)
DEFERRED = re.compile(r"未确定|未规定|尚未明确|undecided|unspecified", re.I)
CLOSED = {"confirmed", "closed", "resolved", "已确认", "已解决", "已关闭"}
OPEN = {"open", "pending", "unresolved", "conflict", "待确认", "未解决", "冲突未决", "未讨论"}


def refs(text):
    """Expand modest same-family ID ranges, preserving padding and literal IDs."""
    matches = list(ID.finditer(text))
    ids = {m[1] for m in matches}
    for a, b in zip(matches, matches[1:]):
        if text[a.end():b.start()].strip() not in ("—", "–", "~", "至", "到", "…"):
            continue
        prefix, start = re.fullmatch(r"(.+?)([0-9]+)", a[1]).groups()
        end = b[1][len(prefix):]
        if (b[1].startswith(prefix) and end.isdigit() and max(len(end), len(start)) <= 8
                and 0 < int(end) - int(start) <= 200):
            ids.update(prefix + str(n).zfill(len(start)) for n in range(int(start) + 1, int(end)))
    return ids


def cells(line):
    line = line.strip()
    if "|" not in line:
        return []
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith(r"\|"):
        line = line[:-1]
    return [s.strip().strip("*`") for s in re.split(r"(?<!\\)\|", line)]


def content(text):
    """Keep original line numbers. Ignore code fences, HTML comments and quotes."""
    text = re.sub(r"<!--.*?-->", lambda m: "\n" * m[0].count("\n"), text, flags=re.S)
    fence = ""
    for n, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        marker = re.match(r"`{3,}|~{3,}", stripped)
        if fence:
            if stripped.startswith(fence) and not stripped.strip(fence[0]):
                fence = ""
        elif marker:
            fence = marker[0]
        elif stripped and not stripped.startswith(">"):
            yield n, line


@dataclass
class Row:
    number: int
    text: str
    header: list = field(default_factory=list)
    values: list = field(default_factory=list)

    def column(self, pattern):
        for i, name in enumerate(self.header):
            if pattern.search(name):
                return self.values[i] if i < len(self.values) else ""
        return None

    def closed(self):
        if not self.header or not re.search(r"(?:状态|status)$", self.header[-1], re.I):
            return False
        status = [v.strip().lower() for v in re.split(r"[/／;；]", self.values[-1])]
        return len(self.header) == len(self.values) and status[-1] in CLOSED and OPEN.isdisjoint(status)

    def is_reference(self, key):
        if re.search(r"关联|引用|受影响|related|reference|affected", self.header[0], re.I):
            return True
        if not key.startswith("FR-"):
            return False
        if LINK.fullmatch(self.header[0]) and self.column(RESULT) is not None:
            return True
        return any(re.search(r"验收编号|验收场景|acceptance ID|^AC\b", h, re.I)
                   for h in self.header[1:])


def kind(key, row):
    if key.startswith(("Q-", "OQ-")):
        return "questions"
    if key.startswith("S-"):
        return "sources"
    if key.startswith("AC-") or (key.startswith("A-") and row.column(LINK) is not None
                                 and row.column(RESULT) is not None):
        return "acceptance"
    if key.startswith("FR-"):
        return "rules"
    # Older PRDs use numbered definitions such as **BOOK-01｜...**.
    if not row.header and "｜" in row.text and not key.startswith(("I-", "X-", "D-", "NFR-")):
        return "rules"
    return None


class Document:
    def __init__(self, text):
        self.lines = dict(content(text))
        self.groups = {k: {} for k in ("rules", "acceptance", "questions", "sources")}
        self.duplicates = []
        header = []
        for n, line in self.lines.items():
            values = cells(line)
            if not values or n - 1 not in self.lines:
                header = []
            if len(values) >= 2 and all(re.fullmatch(r":?-+:?", v) for v in values):
                header = cells(self.lines.get(n - 1, ""))
                continue
            if header and values:
                row = Row(n, line, header, values)
                key = values[0]
                if not ID.fullmatch(key) or row.is_reference(key):
                    continue
            else:
                match = LIST.match(line)
                if not match:
                    continue
                row, key = Row(n, line), match[1]
            group = kind(key, row)
            if group:
                first = self.groups[group].setdefault(key, row)
                if first is not row:
                    self.duplicates.append((key, first.number, n))

    def keys(self):
        return set().union(*self.groups.values())

    def review_index(self):
        """Navigate the current draft by ID. Mentions are not evidence of agreement."""
        entries = {key: {"group": group, "line": row.number, "mentions": []}
                   for group, rows in self.groups.items() for key, row in rows.items()}
        for number, line in self.lines.items():
            for key in refs(line):
                if key in entries and entries[key]["line"] != number:
                    entries[key]["mentions"].append(number)
        return entries


def validate_file_slug(file_path):
    raw = str(file_path)
    p = Path(raw)
    if ".." in p.parts:
        return f"路径 '{raw}' 禁止包含 '..'"
    name = p.name
    if not name or re.search(r"""[\s<>"'&;/\\]""", name):
        return f"文件名 '{name}' 禁止包含斜杠、空格及 HTML 特殊字符"
    stem = re.sub(r"(?:\.(?:zh-CN|en))?\.(?:md|markdown|json)$", "", name, flags=re.I)
    if stem == name:
        stem = p.stem
    if not SLUG_RE.fullmatch(stem):
        return f"文件名与 slug '{stem}' 必须匹配 ^[a-z0-9][a-z0-9-]*$"
    return None


def lint(text, upstream=None, confirmed=None, *, review_index=False, filename=None):
    doc = Document(text)
    rules, cases, questions = (doc.groups[k] for k in ("rules", "acceptance", "questions"))
    known = doc.keys()
    issues = []

    def add(code, line, subject, message, source=None):
        level, fix = RULES[code]
        issues.append(dict(level=level, code=code, line=line, subject=subject,
                           message=message, fix=fix, source=source or "prd"))

    for key, first, n in doc.duplicates:
        add("ID1", n, key, f"重复定义，首次定义在第 {first} 行。")
    inherited = set()
    for name, previous in (upstream or {}).items():
        old = Document(previous)
        known.update(old.keys())
        if not old.keys():
            add("DOC1", 1, "上游", "未识别到编号定义，未执行该文件的交接比对。", name)
        for key, row in old.groups["questions"].items():
            if key not in questions and key not in inherited:
                add("Q1", row.number, key, "上游问题没有对应的本地问题记录。", name)
            elif key in questions and row.closed() and not questions[key].closed():
                add("Q2", questions[key].number, key, f"上游已决，本稿未识别到已决状态（{name}:{row.number}）。")
            inherited.add(key)

    def q_number(key):
        return int(key[2:]) if re.fullmatch(r"Q-[0-9]{1,12}", key) else -1

    high = max(map(q_number, inherited), default=-1)
    for key, row in questions.items():
        if key not in inherited and 0 <= q_number(key) <= high:
            add("Q4", row.number, key, f"未在上游找到该编号，数值未超过已有最大序号 {high}。")

    if not rules or not cases:
        missing = "、".join(k for k, v in (("规则", rules), ("验收场景", cases)) if not v)
        add("DOC1", 1, missing, "未识别到编号定义，无法完整检查验收关联。")

    linked = set()
    checked = set()
    families = {k.partition("-")[0] for k in rules}
    for key, row in cases.items():
        result = row.column(RESULT)
        if result is not None and result.strip() in ("", "-", "—"):
            add("AC1", row.number, key, "验收结果列为空。")
        column = row.column(LINK)
        if column is None:
            column = row.text
        ids = refs(column)
        targets = {t for t in ids if t.startswith("FR-") or t.partition("-")[0] in families}
        if not targets and not any(t.startswith("NFR-") for t in ids):
            add("AC4", row.number, key, "未识别到关联规则编号。")
        for target in sorted(targets):
            linked.add(target)
            if target not in known and row.column(LINK) is not None:
                add("ID2", row.number, key, f"关联列中的 {target} 未找到定义。")
                checked.add(target)
            if target in rules and INFERRED.search(rules[target].text):
                add("AC2", row.number, key, f"关联的 {target} 仍带有评审确认标记。")
        if result and any(q in questions and not questions[q].closed() for q in refs(result)):
            add("AC2", row.number, key, "结果列引用了尚未明确关闭的问题。")

    if cases and any(row.column(LINK) is not None for row in cases.values()):
        for key, row in rules.items():
            if key not in linked and not (DEFERRED.search(row.text) and refs(row.text).intersection(questions)):
                add("AC3", row.number, key, "验收表中没有直接关联该规则的场景。")

    for n, line in doc.lines.items():
        ids = refs(line)
        for key in sorted(ids - known - checked):
            if STANDARD.fullmatch(key):
                add("REF1", n, key, "正文出现该编号，未在已读材料中找到定义。")
                checked.add(key)
        if ASSUMED.search(line):
            for key in sorted(ids.intersection(questions)):
                if not questions[key].closed():
                    add("Q3", n, key, "未决问题旁出现了暂定解释，请核对是否已当作规则使用。")

    for literal in dict.fromkeys(confirmed or []):
        hits = [n for n, line in doc.lines.items() if literal in line]
        quoted = r'[「“"]' + re.escape(literal) + r'[」”"]'
        proposed = re.compile(r"(?:建议(?:标签|文案)?[：:]?\s*|(?i:proposed)\s+)" + quoted
                              + "|" + quoted + r"\s*〔建议〕")
        if not hits:
            add("TXT1", None, literal, "未找到确认清单中的原文。")
        elif any(proposed.search(doc.lines[n]) for n in hits):
            n = next(n for n in hits if proposed.search(doc.lines[n]))
            add("TXT1", n, literal, "确认文案旁出现建议标记。")

    if filename is not None:
        slug_err = validate_file_slug(filename)
        if slug_err:
            add("SEC-2", 1, str(filename), slug_err)

    full_body = "\n".join(doc.lines.values())
    surface_match = next(((n, line) for n, line in doc.lines.items() if SURFACE_RE.search(line)), None)
    if surface_match:
        has_empty = bool(SEM1_EMPTY_RE.search(full_body))
        has_fail = bool(SEM1_FAIL_RE.search(full_body))
        has_perm = bool(SEM1_PERM_RE.search(full_body))
        has_fb = bool(SEM1_FALLBACK_RE.search(full_body))
        if not has_fail or sum((has_empty, has_fail, has_perm, has_fb)) < 2:
            add("SEM-1", surface_match[0], "异常与空状态", "涉及列表、表单或异步调用的规格未显式覆盖空状态、加载或处理失败、无权限、异常回退中的关键场景。")

    in_objectives = False
    obj_lines = []
    for n, line in doc.lines.items():
        stripped = line.strip()
        if OBJECTIVE_HEADING_RE.match(stripped):
            in_objectives = True
            continue
        elif stripped.startswith("#"):
            in_objectives = False
        if VAGUE_CLAIM_RE.search(stripped) and not METRIC_OR_DEFER_RE.search(stripped):
            add("SEM-2", n, "量化指标", "命中“提升体验 / 更流畅 / 优化效率”等模糊表述且无量化指标或待确认挂账。")
        elif in_objectives and not re.fullmatch(r"[|\s:-]+", stripped):
            vals = cells(stripped)
            if vals and any(re.search(r"目标|指标|objective|goal|metric", v, re.I) for v in vals) and len(obj_lines) == 0:
                continue
            obj_lines.append((n, stripped))
    if obj_lines and not any(METRIC_OR_DEFER_RE.search(t) or ID.search(t) for _, t in obj_lines):
        add("SEM-2", obj_lines[0][0], "核心目标", "核心目标缺少可测验收指标（耗时、准确率、报错率、人工介入率等）及关联规则/待确认编号。")

    if AI_TRIGGER_RE.search(full_body):
        ai_line = next((n for n, l in doc.lines.items() if AI_TRIGGER_RE.search(l)), 1)
        missing_ai = []
        if not AI_HARD_RULE_RE.search(full_body):
            missing_ai.append("哪些步走硬规则")
        if not AI_MODEL_STEP_RE.search(full_body):
            missing_ai.append("哪些步交模型")
        if not AI_FALLBACK_RE.search(full_body):
            missing_ai.append("模型不确定或失败时谁接管兜底")
        if missing_ai:
            add("SEM-4", ai_line, "AI边界", f"涉及 AI/自动化的文档缺少确定性边界说明：{'、'.join(missing_ai)}。")

    is_draft = bool(DRAFT_DOC_RE.search(text))
    q_lines = {row.number for row in questions.values()}
    for n, line in doc.lines.items():
        stripped = line.strip()
        if stripped.startswith("#") or n in q_lines:
            continue
        vals = cells(stripped)
        if vals and all(re.fullmatch(r":?-+:?", v) for v in vals):
            continue
        if vals and any(re.search(r"待确认问题|状态|status", v, re.I) for v in vals):
            continue
        if STRICT_OPEN_RE.search(stripped) and not OWNER_GATE_RE.search(stripped):
            add("SEM-5", n, "开放问题挂账", "正文出现“TBD / 暂定”但未附带责任人或决策节点，不允许进入正式评审。")
        elif "待确认" in stripped and not OWNER_GATE_RE.search(stripped):
            in_rule_or_ac = any(r.number == n for r in rules.values()) or any(c.number == n for c in cases.values())
            if not questions or not is_draft or in_rule_or_ac:
                add("SEM-5", n, "开放问题挂账", "正文出现“待确认”但未附带责任人或决策节点，不允许进入正式评审。")

    issues.sort(key=lambda i: (list(LEVELS).index(i["level"]), i["line"] or 0, i["code"]))
    counts = {level: sum(i["level"] == level for i in issues) for level in LEVELS}
    report = dict(exit_code=1 if counts["error"] else 2 if counts["finding"] else 0,
                  counts=counts, definitions={k: len(v) for k, v in doc.groups.items()}, issues=issues)
    if review_index:
        report["review_index"] = doc.review_index()
    return report


def selftest():
    """Each rule must fire on a specific mutation of the bundled example."""
    sample = Path(__file__).resolve().parents[1] / "examples/bulk-archive/prd.zh-CN.md"
    text = sample.read_text(encoding="utf-8")
    last = next(line for line in text.splitlines() if line.startswith("| AC-05 "))
    q = next(line for line in text.splitlines() if line.startswith("| Q-01 "))
    cases = {
        "ID1": (text + last, {}),
        "ID2": (text.replace("AC-05 | FR-006", "AC-05 | FR-099"), {}),
        "AC1": (text.replace(last, last.rsplit("|", 2)[0] + "| — |"), {}),
        "Q1": (text.replace(q + "\n", ""), {"upstream": {"old": text}}),
        "Q2": (text, {"upstream": {"old": text.replace(q, q.replace("待确认", "已确认"))}}),
        "Q3": (text + "\nQ-01 暂按首次校验结果执行。", {}),
        "Q4": (text, {"upstream": {"old": text.replace(q + "\n", "")}}),
        "AC2": (text.replace(last, last[:-1] + "见 Q-01 |"), {}),
        "REF1": (text + "\n详见 Q-99。", {}),
        "TXT1": (text, {"confirmed": ["旧版归档文案"]}),
        "AC3": (text.replace(last, ""), {}),
        "AC4": (text.replace("AC-05 | FR-006", "AC-05 | —"), {}),
        "DOC1": ("# Draft", {}),
        "SEC-2": (text, {"filename": "../Bad Name <spec>.md"}),
        "SEM-1": ("# 草稿\n| 编号 | 条件 | 结果 |\n|---|---|---|\n| FR-01 | 查看采购申请列表 | 展示列表 |\n| AC-01 | FR-01 | 打开列表 | 展示记录 |\n", {}),
        "SEM-2": (text + "\n本次优化旨在提升体验，让批量归档更流畅并优化效率。\n", {}),
        "SEM-4": (text + "\n系统引入 AI 大模型智能识别采购风险。\n", {}),
        "SEM-5": (text + "\n归档导出文件格式 TBD。\n", {}),
    }
    failures = []
    if lint(text)["issues"]:
        failures.append("baseline")
    for code in RULES:
        if code not in cases:
            failures.append(code)
            continue
        changed, options = cases[code]
        if code not in {item["code"] for item in lint(changed, **options)["issues"]}:
            failures.append(code)
    if failures:
        print("SELFTEST FAIL:", ", ".join(failures))
        return 1
    print(f"SELFTEST PASS: {len(cases)}/{len(RULES)} rules")
    return 0


def read(path):
    text = path.read_text(encoding="utf-8-sig")
    if not text.strip() or "\x00" in text:
        raise ValueError(f"{path} 需要非空 UTF-8 文本")
    return text


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # Reserve exit 2 for business findings.
        raise ValueError(message)


def main(argv=None):
    parser = Parser(description=__doc__)
    parser.add_argument("prd", nargs="?", type=Path)
    parser.add_argument("--upstream", type=Path, action="append", default=[],
                        help="同一范围的调研底稿或上一版 PRD，可重复")
    parser.add_argument("--confirmed", type=Path, help="含 confirmed_text 数组的 JSON 文件")
    parser.add_argument("--json", action="store_true", help="输出机器可读的检查结果")
    parser.add_argument("--review-index", action="store_true", help="输出 JSON 并附当前文档的编号定义与引用行号，供语义复核")
    parser.add_argument("--selftest", action="store_true")
    argv = sys.argv[1:] if argv is None else argv
    try:
        args = parser.parse_args(argv)
        if args.selftest:
            return selftest()
        if not args.prd:
            raise ValueError("请提供 PRD 文件或使用 --selftest")
        for p_check in [args.prd, *args.upstream, *([args.confirmed] if args.confirmed else [])]:
            slug_err = validate_file_slug(p_check)
            if slug_err:
                raise ValueError(f"[SEC-2] {slug_err}")
        upstream = {str(path): read(path) for path in args.upstream}
        confirmed = []
        if args.confirmed:
            data = json.loads(read(args.confirmed))
            confirmed = data.get("confirmed_text") if isinstance(data, dict) else None
            if not isinstance(confirmed, list) or not all(isinstance(t, str) and t.strip() for t in confirmed):
                raise ValueError("--confirmed 需要包含 confirmed_text 字符串数组的对象")
        report = lint(read(args.prd), upstream, confirmed, review_index=args.review_index)
        report.update(file=str(args.prd), upstream=list(upstream), confirmed_count=len(confirmed))
    except (OSError, ValueError) as err:
        if "--json" in argv or "--review-index" in argv:
            print(json.dumps({"exit_code": 3, "error": str(err)}, ensure_ascii=False))
        else:
            print(f"输入错误：{err}", file=sys.stderr)
        return 3
    if args.json or args.review_index:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        d = report["definitions"]
        print(f"{args.prd}  规则 {d['rules']}  验收 {d['acceptance']}  问题 {d['questions']}  来源 {d['sources']}")
        print(f"上游比对 {len(upstream)} 份，确认文案比对 {len(confirmed)} 条")
        for item in report["issues"]:
            path = args.prd if item["source"] == "prd" else item["source"]
            loc = f"{path}:{item['line']}" if item["line"] else str(path)
            print(f"{LEVELS[item['level']]} {loc} [{item['code']}] {item['subject']}  {item['message']}")
            print(f"  {item['fix']}")
        print("  ".join(f"{label} {report['counts'][level]}" for level, label in LEVELS.items()))
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
