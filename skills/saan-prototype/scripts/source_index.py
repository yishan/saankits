"""Find the IDs a source specification defines, and the line that defines each one."""
import re

DEFAULT_PATTERNS = {"open": r"Q-\d+", "acceptance": r"AC-\d+", "rule": r"FR-[A-Z]*\d+"}


def patterns(manifest):
    p = dict(DEFAULT_PATTERNS)
    p.update(manifest.get("id_patterns") or {})
    return p


def id_pattern(pat):
    return re.compile(rf"(?<![A-Za-z0-9-])({pat})(?![A-Za-z0-9])")


def resolved_questions(lines, questions):
    """Only explicit status cells close a question. Keep conflicting rows open."""
    closed = {"confirmed", "resolved", "closed", "已确认", "已解决", "已关闭"}
    pending = {"open", "pending", "unresolved", "conflict", "待确认", "未解决", "冲突未决", "未讨论"}
    decisions = {}
    width = 0
    fence = None
    for line in lines:
        line = line.strip()
        if line.startswith(("```", "~~~")):
            if not fence:
                fence = line[:3]
            elif line.startswith(fence):
                fence = None
        if fence or not line.startswith("|"):
            width = 0
            continue
        body = line[1:-1] if line.endswith("|") else line[1:]
        cells = [s.strip() for s in re.split(r"(?<!\\)\|", body)]
        key = cells[0].strip("*")
        if key in questions and width:
            parts = [v.strip().lower() for v in re.split(r"[/／;；]", cells[-1])]
            done = len(cells) == width and parts[-1] in closed and pending.isdisjoint(parts)
            decisions[key] = decisions.get(key, True) and done
        elif re.fullmatch(r"(?:(?:owner|负责人)\s*[/／]\s*)?(?:status|状态)", cells[-1], re.I):
            width = len(cells)
    return {key for key, done in decisions.items() if done}


def index(text, pats):
    """Return {kind: {id: definition}}. The definition is the first table row whose
    first cell is the ID; otherwise the first line that mentions it."""
    lines = text.splitlines()
    out = {}
    for kind, pat in pats.items():
        rx = id_pattern(pat)
        found = {}
        for line in lines:
            for m in rx.finditer(line):
                found.setdefault(m.group(1), line)
        for i in found:
            row = re.compile(rf"^\|\s*\**{re.escape(i)}\**\s*\|")
            line = next((l for l in lines if row.match(l.strip())), found[i])
            found[i] = clean(line)
        out[kind] = found
    for key in resolved_questions(lines, out.get("open", {})):
        out.setdefault("resolved", {})[key] = out["open"].pop(key)
    return out


def clean(line, limit=300):
    line = line.strip()
    if line.startswith("|"):
        line = " | ".join(c.strip() for c in line.strip("|").split("|") if c.strip())
    return line[:limit]


def all_ids(idx):
    return {i for ids in idx.values() for i in ids}
