"""Offline package checks and replay of recorded handoffs, without an agent or host."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

SKILLS = Path(__file__).resolve().parents[1] / "skills"
RESULTS = Path(__file__).resolve().parent / "e2e/room-booking/results"
RUN = RESULTS / "2026-11-05"
PROTOTYPE = RESULTS / "2026-11-05-rerun/05-prototype/prototype"


class HandoffTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)

    def install(self, name):
        return shutil.copytree(SKILLS / name, self.work / name,
                               ignore=shutil.ignore_patterns("__pycache__"))

    def cli(self, script, *args, expected=0):
        result = subprocess.run([sys.executable, "-E", script, *args], cwd=self.work,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
        return result.stdout

    def test_only_local_runtime_references(self):
        for package in SKILLS.glob("saan-*"):
            with self.subTest(skill=package.name):
                root = self.install(package.name)
                entry = (root / "SKILL.md").read_text()
                meta = yaml.safe_load(entry.split("---", 2)[1])
                self.assertEqual(meta["name"], package.name)
                self.assertTrue(meta["description"])
                for doc in root.rglob("*.md"):
                    for link in re.findall(r"\]\(([^) #]+)", doc.read_text()):
                        if ":" not in link:
                            target = (doc.parent / link).resolve()
                            self.assertTrue(target.is_relative_to(root.resolve()) and target.is_file(),
                                            f"{doc}: {link}")

    def test_prd_templates(self):
        for template in (self.install("saan-prd-writing") / "templates").glob("*.md"):
            with self.subTest(template=template.name):
                text = template.read_text()
                self.assertRegex(text, r"(?m)^\| AC-01 \| .*FR")
                lines = text.splitlines()
                i = next(i for i, line in enumerate(lines) if line.startswith("| Q-01 |"))
                header, divider, row = lines[i - 2:i + 1]
                self.assertRegex(header, r"(?i)rules \|.*status \||规则 \|.*状态 \|")
                for line in (header, divider, row):
                    self.assertEqual(line.count("|"), 6)

    def test_recorded_ids_and_confirmed_text(self):
        brief = (RUN / "01-discovery/discovery-room-booking.md").read_text()
        prd = (RUN / "02-prd/prd.md").read_text()
        questions = lambda s: re.findall(r"^\| (Q-\d+) \|", s, re.M)
        self.assertEqual(questions(brief), [f"Q-{n:02d}" for n in range(1, 19)])
        self.assertEqual(questions(prd), questions(brief) + [f"Q-{n:02d}" for n in range(19, 27)])
        self.assertRegex(prd, r"(?m)^\| Q-02 \| .*FR-C08、FR-B04.*冲突未决")
        self.assertEqual(prd, (PROTOTYPE / "source.md").read_text())
        manifest = json.loads((PROTOTYPE / "manifest.json").read_text())
        self.assertEqual(manifest["confirmed_text"], ["会议室", "我的预约", "已占用", "已取消"])
        for path in ("03-diagram/room-booking-swim.yaml", "04-mermaid/review.md"):
            self.assertIn("Q-02", (RUN / path).read_text())
        self.assertIn("已取消", (RUN / "04-mermaid/booking-state.mmd").read_text())

    def test_standalone_diagram_lint(self):
        skill = self.install("saan-diagram")
        spec = self.work / "approval.yaml"
        spec.write_text("# Q-02 unresolved\n" + (skill / "assets/en/approval-flow.yaml").read_text())
        result = self.work / "approval.result.json"
        self.cli(skill / "scripts/render.py", spec, "--lint", "--result-json", result)
        self.assertEqual(json.loads(result.read_text())["validation"], "passed")

    def test_standalone_control_review_keeps_missing_control(self):
        checker = self.install("saan-mermaid") / "scripts/check_mermaid.py"
        source = shutil.copytree(RUN / "04-mermaid", self.work / "review")
        controls = (source / "controls.txt").read_text()
        report = self.cli(checker, "--json", "--controls", source / "controls.txt",
                          source / "room-booking-swim.mmd", expected=1)
        issues = json.loads(report)["issues"]
        self.assertTrue(any(i["code"] == "CP1" and i["level"] == "error" for i in issues))
        self.assertEqual(controls, (source / "controls.txt").read_text())

    def test_standalone_prototype_decision_sync(self):
        scripts = self.install("saan-prototype") / "scripts"
        proto = shutil.copytree(PROTOTYPE, self.work / "prototype")
        manifest = proto / "manifest.json"
        self.cli(scripts / "check.py", manifest)
        # Simulate only the change in question status. A stale pending badge must fail.
        source = proto / "source.md"
        source.write_text(re.sub(r"(?m)^(\| Q-02 \| .*?)冲突未决", r"\1已确认", source.read_text()))
        report = self.cli(scripts / "check.py", manifest, expected=1)
        self.assertRegex(report, r"\[T3\].*Q-02")
        page = proto / "pages/book.js"
        page.write_text(page.read_text().replace("Q-02 Q-04 Q-16", "Q-04 Q-16").replace("最小提前量、", ""))
        previous = PROTOTYPE / "manifest.json"
        self.cli(scripts / "check.py", manifest, "--previous", previous)
        self.cli(scripts / "build.py", manifest)
        html = (self.work / "prototype.html").read_text()
        self.assertIn('data-open="Q-04 Q-16"', html)
        self.assertNotIn('data-open="Q-02', html)
        self.assertIn("已占用", html)
        data = json.loads(manifest.read_text())
        data["confirmed_text"].remove("已占用")
        manifest.write_text(json.dumps(data))
        report = self.cli(scripts / "check.py", manifest, "--previous", previous, expected=2)
        self.assertRegex(report, r"\[W4\].*已占用")
        self.assertEqual(json.loads(previous.read_text())["confirmed_text"], ["会议室", "我的预约", "已占用", "已取消"])
        self.assertFalse((self.work / ".saan").exists())
