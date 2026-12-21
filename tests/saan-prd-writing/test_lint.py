"""Real case regressions and controlled changes. No access to a host or model."""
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

RESULTS = ROOT / "tests/e2e/room-booking/results"
CHAIN = RESULTS / "2026-11-05"
SPEC = CHAIN / "02-prd/prd.md"
BRIEF = CHAIN / "01-discovery/discovery-room-booking.md"
MANIFEST = RESULTS / "2026-11-05-rerun/05-prototype/prototype/manifest.json"
ARCHIVE = SKILL / "examples/bulk-archive/prd.zh-CN.md"
EARLY = ROOT / "tests/saan-prd-writing/results/2026-11-04/room-booking/prd.md"
SAMPLE = """# Review
| ID | Condition | Processing |
|---|---|---|
| FR-A01 | Click | Save |
| FR-A02 | Fail | Preserve input |
| FR-A03 | Close | Cancel |

| ID | Rule IDs | Action | Observable result |
|---|---|---|---|
| AC-01 | FR-A01—FR-A03 | Submit | Saved |

| ID | Question | Impact | Evidence | Owner / Status |
|---|---|---|---|---|
| Q-02 | When? | FR-A01 | Policy | PM / pending |
"""


def codes(text, **kwargs):
    return [i["code"] for i in prd.lint(text, **kwargs)["issues"]]


class ExistingCases(unittest.TestCase):
    def test_archive_and_equipment(self):
        for path in (ARCHIVE, ROOT / "skills/saan-prototype/assets/example/source.md"):
            with self.subTest(path=path):
                self.assertEqual(codes(path.read_text()), [])

    def test_legacy_numbered_rules_and_ranges(self):
        report = prd.lint(EARLY.read_text())
        self.assertEqual(report["definitions"], dict(rules=20, acceptance=22, questions=14, sources=2))
        self.assertEqual(report["issues"], [])

    def test_full_handoff_with_actual_register_and_labels(self):
        report = prd.lint(SPEC.read_text(), {"brief": BRIEF.read_text()},
                          json.loads(MANIFEST.read_text())["confirmed_text"])
        self.assertEqual(report["definitions"], dict(rules=37, acceptance=24, questions=26, sources=2))
        self.assertEqual(report["exit_code"], 0)
        self.assertEqual([i["code"] for i in report["issues"]], ["AC3"] * 6)
        self.assertEqual([i["subject"] for i in report["issues"]],
                         ["FR-C01", "FR-B01", "FR-B04", "FR-L01", "FR-R01", "FR-M01"])

    def test_interpretation_is_a_finding_not_a_syntax_error(self):
        for run, subject in [("2026-11-05", "Q-1"), ("2026-11-05-rerun", "Q-03")]:
            path = ROOT / "tests/saan-prototype/results" / run / "no-prd/prototype/source.md"
            report = prd.lint(path.read_text())
            self.assertEqual(report["exit_code"], 2)
            self.assertEqual([(i["code"], i["subject"]) for i in report["issues"]], [("Q3", subject)])

    def test_changed_question_and_literal(self):
        text = SPEC.read_text().replace("Q-02", "Q-27").replace("已占用", "忙碌")
        report = prd.lint(text, {"brief": BRIEF.read_text()}, ["已占用"])
        self.assertEqual(report["exit_code"], 1)
        first = report["issues"][0]
        self.assertEqual((first["code"], first["source"], first["line"]), ("Q1", "brief", 114))
        self.assertIn("TXT1", [i["code"] for i in report["issues"]])


class Boundaries(unittest.TestCase):
    def test_english_range_and_real_missing_middle(self):
        self.assertEqual(codes(SAMPLE), [])
        text = SAMPLE.replace("| FR-A02 | Fail | Preserve input |\n", "")
        self.assertEqual(codes(text), ["ID2"])

    def test_comments_fences_quotes_and_reference_matrix(self):
        extra = """
<!-- FR-88 -->
~~~mermaid
FR-99
~~~
> AC-44
| Rule IDs | Expected result |
|---|---|
| FR-A01 | Saved |

- S-01 and S-02 disagree.
"""
        sources = "\n| ID | Source |\n|---|---|\n| S-01 | Notes |\n| S-02 | Brief |\n"
        self.assertEqual(codes(SAMPLE + extra + sources), [])

    def test_empty_result_and_escaped_pipe(self):
        self.assertIn("AC1", codes(SAMPLE.replace("Submit | Saved", r"Submit A \| B | —")))
        self.assertEqual(codes(SAMPLE.replace("Submit", r"Submit A \| B")), [])

    def test_duplicate_and_unknown_references(self):
        self.assertEqual(codes(SAMPLE + SAMPLE.splitlines()[-1]), ["ID1"])
        self.assertEqual(codes(SAMPLE + "参考Q-020，见S-04。"), ["REF1", "REF1"])

    def test_review_of_wording_does_not_invalidate_business_rule(self):
        self.assertEqual(codes(SAMPLE.replace("Click", "请评审确认表述")), [])
        self.assertEqual(codes(SAMPLE.replace("Click", "pending confirmation")), ["AC2"])
        self.assertEqual(codes(SAMPLE.replace("Saved", "See Q-02")), ["AC2"])

    def test_previous_status_and_append_only(self):
        closed = SAMPLE.replace("pending", "confirmed")
        self.assertEqual(codes(SAMPLE, upstream={"old": closed}), ["Q2"])
        self.assertEqual(codes(closed, upstream={"old": SAMPLE}), [])
        self.assertEqual(codes(SAMPLE.replace("Q-02", "Q-01"), upstream={"old": SAMPLE}), ["Q1", "Q4"])
        self.assertEqual(codes(SAMPLE.replace("Q-02", "Q-01"), upstream={"old": SAMPLE, "other":
                         SAMPLE.replace("Q-02", "Q-01")}), ["Q1"])

    def test_recognize_limited_proposed_labels(self):
        self.assertEqual(codes(SAMPLE + "〔建议：「已占用」〕", confirmed=["已占用"]), ["TXT1"])
        self.assertEqual(codes(SAMPLE + "「已占用」〔建议〕", confirmed=["已占用"]), ["TXT1"])
        self.assertEqual(codes(SAMPLE + "「已占用」已确认，其余为建议。", confirmed=["已占用"]), [])

    def test_no_claim_of_full_coverage_for_plain_prose(self):
        self.assertEqual(codes("# Short note\nNo IDs"), ["DOC1"])

    def test_reference_to_external_rule(self):
        change = SAMPLE.replace("FR-A01—FR-A03", "FR-A01—FR-A03, FR-09")
        self.assertEqual(codes(change), ["ID2"])
        self.assertEqual(codes(change, upstream={"external": "- FR-09: external rule"}), [])

    def test_security_and_semantic_rules(self):
        self.assertIn("SEC-2", codes(SAMPLE, filename="../Bad Name.md"))
        happy_only = "# 草稿\n| 编号 | 条件 | 结果 |\n|---|---|---|\n| FR-01 | 打开审批列表 | 展示全部数据 |\n| AC-01 | FR-01 | 查看列表 | 显示列表 |\n"
        self.assertIn("SEM-1", codes(happy_only))
        self.assertIn("SEM-2", codes(SAMPLE + "\n目标：提升体验，让页面更流畅并优化效率。\n"))
        self.assertNotIn("SEM-2", codes(SAMPLE + "\n目标：提升体验，首屏耗时 ≤ 500ms，报错率 < 0.5%。\n"))
        self.assertIn("SEM-4", codes(SAMPLE + "\n引入 AI 大模型智能审核报销单。\n"))
        complete_ai = SAMPLE + "\n引入 AI 大模型智能审核：金额与字段校验走硬规则，语义风险由模型负责识别，置信度低于 0.8 或模型失败时由财务人工复核兜底。\n"
        self.assertNotIn("SEM-4", codes(complete_ai))
        self.assertIn("SEM-5", codes(SAMPLE + "\n导出上限 TBD。\n"))
        self.assertNotIn("SEM-5", codes(SAMPLE + "\n导出上限 TBD（负责人：行政主管，评审会前确认）。\n"))


class Standalone(unittest.TestCase):
    def test_cli_and_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = shutil.copytree(SKILL, root / SKILL.name, ignore=shutil.ignore_patterns("__pycache__"))
            cmd = [sys.executable, "-I", str(skill / "scripts/check_prd.py")]
            subprocess.run(cmd + ["--selftest"], cwd=root, check=True, capture_output=True)
            doc = root / "spec.md"
            for expected, text in [(0, SAMPLE), (1, SAMPLE.replace("Saved", "—") + "See Q-09"),
                                   (2, SAMPLE + "See Q-09"), (3, "")]:
                doc.write_text(text, encoding="utf-8")
                result = subprocess.run(cmd + ["--json", str(doc)], cwd=root, capture_output=True, text=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                self.assertEqual(json.loads(result.stdout)["exit_code"], expected)
                self.assertEqual(doc.read_text(), text)
            self.assertFalse((root / ".saan").exists())

    def test_bad_confirmation_input_fails_clearly(self):
        result = subprocess.run([sys.executable, SKILL / "scripts/check_prd.py", ARCHIVE, "--confirmed",
                                 ARCHIVE, "--json"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 3)
        self.assertIn("error", json.loads(result.stdout))

    def test_bad_option_is_not_a_business_finding(self):
        result = subprocess.run([sys.executable, SKILL / "scripts/check_prd.py", "--json", "--upstream"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 3)
        self.assertIn("error", json.loads(result.stdout))
