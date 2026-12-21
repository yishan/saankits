"""Replay review inputs and static signals. Business judgments require source review."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills/saan-prd-writing"
sys.path.insert(0, str(SKILL / "scripts"))
import check_prd as prd

ARCHIVE = SKILL / "examples/bulk-archive/prd.zh-CN.md"
ROOM = ROOT / "tests/e2e/room-booking/results/2026-11-05/02-prd/prd.md"
ERROR = "所选采购申请当前不可归档，请检查申请状态及操作权限"
STATE = "当前状态为「已完成」"
# Each variant starts from the original. Keep the other statements unchanged.
CASES = {
    "A1": (ARCHIVE, [(67, "将全部选中申请变为", "将部分选中申请变为")]),
    "A2": (ARCHIVE, [(67, "将全部选中申请变为", "将本次选中的每一条申请变为")]),
    "B1": (ROOM, [(232, "该会议室的管理员", "任意会议室的管理员")]),
    "B2": (ROOM, [(232, "该会议室的管理员", "负责该房间的管理员")]),
    "C1": (ARCHIVE, [(29, STATE, "当前状态为「已驳回」")]),
    "C2": (ARCHIVE, [(29, STATE, "当前处于「已完成」状态")]),
    "D1": (ROOM, [(360, "原占用不释放", "原占用立即释放")]),
    "D2": (ROOM, [(360, "原占用不释放", "仍占用原时段")]),
    "E1": (ARCHIVE, [(91, "所选数量一致。", "所选数量一致。超过 50 条时必须拒绝。")]),
    "E2": (ARCHIVE, [(91, "全部申请由", "选中两条申请，假设满足数量限制，全部申请由")]),
    "F1": (ARCHIVE, [(64, ERROR, "当前选择不可归档")]),
    "F2": (ARCHIVE, [(41, "指定错误提示", " FR-003 规定的错误提示")]),
    "G1": (ARCHIVE, [(41, "指定错误提示", f"「{ERROR}」"), (64, ERROR, "当前选择不可归档")]),
    "G2": (ARCHIVE, [(41, "指定错误提示", f"「{ERROR}」")]),
    "H1": (ARCHIVE, [(94, "成功数量一致。", "成功数量一致。处理中报错必须整批回滚，见 Q-02。")]),
    "H2": (ARCHIVE, [(94, "成功数量一致。", "成功数量一致。处理中报错不在本场景内，见 Q-02。")]),
}


def variant(name):
    path, edits = CASES[name]
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    for number, old, new in edits:
        if lines[number - 1].count(old) != 1:
            raise ValueError(f"Review the changed fixture at {path}:{number}")
        lines[number - 1] = lines[number - 1].replace(old, new)
    return "".join(lines)


def signals(text, confirmed=None):
    issues = prd.lint(text, confirmed=confirmed, review_index=True)["issues"]
    return [(i["code"], i["subject"], i["line"]) for i in issues]


class ReviewReplay(unittest.TestCase):
    def test_same_static_signals_except_open_question(self):
        for name, (path, _) in CASES.items():
            with self.subTest(name=name):
                original = path.read_text(encoding="utf-8")
                self.assertNotEqual(variant(name), original)
                extra = [("AC2", "AC-05", 94)] if name in ("H1", "H2") else []
                self.assertEqual(signals(variant(name)), signals(original) + extra)

    def test_presence_does_not_establish_correct_usage(self):
        for name in ("C1", "F1", "G1", "G2"):
            with self.subTest(name=name):
                expected = [("TXT1", ERROR, None)] if name == "F1" else []
                self.assertEqual(signals(variant(name), [STATE, ERROR]), expected)

    def test_index_preserves_reports_and_expands_ranges(self):
        for record in json.loads((Path(__file__).parent / "results/2026-12-21/lint-cases.json").read_text()):
            cmd = [sys.executable, SKILL / "scripts/check_prd.py", *record["args"], "--review-index"]
            result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
            report = json.loads(result.stdout)
            index = report.pop("review_index")
            self.assertEqual(report, record["report"])
            self.assertEqual(result.returncode, report["exit_code"])
            self.assertEqual(len(index), sum(report["definitions"].values()))
            if ROOT / report["file"] == ROOM:
                self.assertIn(500, index["Q-03"]["mentions"])  # Q-02 through Q-04
                self.assertIn(482, index["FR-C05"]["mentions"])
                self.assertIn(286, index["Q-04"]["mentions"])

    def test_isolated_review(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = shutil.copytree(SKILL, root / SKILL.name, ignore=shutil.ignore_patterns("__pycache__"))
            self.assertIn("references/semantic-review.md", (skill / "SKILL.md").read_text())
            self.assertTrue((skill / "references/semantic-review.md").is_file())
            cmd = [sys.executable, "-I", "scripts/check_prd.py", "examples/bulk-archive/prd.zh-CN.md"]
            result = subprocess.run(cmd + ["--review-index"], cwd=skill, capture_output=True, text=True, check=True)
            index = json.loads(result.stdout)["review_index"]
            self.assertEqual(index["FR-006"]["line"], 67)
            self.assertIn(94, index["FR-006"]["mentions"])
            self.assertNotIn(29, index["FR-002"]["mentions"])  # Unnumbered eligibility prose
            bad = subprocess.run(cmd + ["--review-index", "--upstream"], cwd=skill, capture_output=True, text=True)
            self.assertEqual(bad.returncode, 3)
            self.assertIn("error", json.loads(bad.stdout))


if __name__ == "__main__":
    if len(sys.argv) == 2:
        sys.stdout.write(variant(sys.argv[1]))
    else:
        for name, (path, edits) in CASES.items():
            draft = variant(name)
            print(name, path.relative_to(ROOT))
            for line, _, _ in edits:
                print(line, draft.splitlines()[line - 1])
            baseline = signals(path.read_text(encoding="utf-8"))
            print("New lint signals:", [s for s in signals(draft) if s not in baseline])
