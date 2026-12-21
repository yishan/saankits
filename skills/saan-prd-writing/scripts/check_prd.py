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
    "REF1": ("finding", "核对本地定义和外部基线，勿按引用自行补写规则。"),
    "Q2": ("finding", "对照旧决策，确认是否授权重开，或补全状态。"),
    "Q3": ("finding", "请决策人核对暂定解释，未明确前保留备选解释和待定边界。"),
    "Q4": ("finding", "核对其他基线中是否已有该编号，新增问题应在项目最大编号后顺延。"),
    "AC2": ("finding", "核对该验收是否依赖尚未确认的判断，保留推导来源。"),
    "TXT1": ("finding", "对照确认清单和适用范围，核实是否有获准的文案变更。"),
    "AC3": ("advice", "检查已有场景是否间接覆盖，必要时补充关联编号。"),
    "AC4": ("advice", "补充可追溯的规则引用，或说明外部依据。"),
    "DOC1": ("advice", "核对文档范围和编号形式，未识别的部分须人工检查。"),
}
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


def lint(text, upstream=None, confirmed=None, *, review_index=False):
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
