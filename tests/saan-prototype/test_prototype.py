"""Validate the standalone Saan Prototype package: source index, build, check, themes."""
import copy
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "saan-prototype"
EXAMPLE = SKILL / "assets" / "example" / "manifest.json"
EXAMPLE_EN = SKILL / "assets" / "example-en" / "manifest.json"


_CACHE = {}


def mod(name):
    """Import skills/saan-prototype/scripts/<name>.py on first use."""
    if name not in _CACHE:
        sys.path.insert(0, str(SKILL / "scripts"))
        spec = importlib.util.spec_from_file_location(name, SKILL / "scripts" / f"{name}.py")
        _CACHE[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_CACHE[name])
    return _CACHE[name]


class SourceIndexTests(unittest.TestCase):
    TEXT = "| Q-01 | 期限多长？ | 表单 |\n正文提到 Q-01 和 FR-B01。\n| AC-01 | FR-B01 | 前置 |\n另见 XQ-02 与 Q-031a。\n"

    def test_ids_and_definitions(self):
        idx = mod("source_index").index(self.TEXT, mod("source_index").DEFAULT_PATTERNS)
        self.assertEqual(idx["open"], {"Q-01": "Q-01 | 期限多长？ | 表单"})
        self.assertEqual(idx["acceptance"]["AC-01"], "AC-01 | FR-B01 | 前置")
        self.assertEqual(idx["rule"]["FR-B01"], "正文提到 Q-01 和 FR-B01。")

    def test_ignores_ids_inside_other_tokens(self):
        self.assertNotIn("Q-02", mod("source_index").index(self.TEXT, mod("source_index").DEFAULT_PATTERNS)["open"])

    def test_manifest_can_override_patterns(self):
        p = mod("source_index").patterns({"id_patterns": {"open": r"OPEN-\d+"}})
        self.assertEqual(mod("source_index").index("OPEN-3 和 Q-01", p)["open"], {"OPEN-3": "OPEN-3 和 Q-01"})

    def test_decision_rows_keep_history_without_reopening_questions(self):
        src = mod("source_index")
        text = """Q-02 is linked to FR-B01.
| 编号 | 问题 | 影响 | 决议 | 负责人／状态 |
|---|---|---|---|---|
| Q-01 | 已确认？ | FR-B01 | 等待决策 | 部分已确认 |
| Q-02 | 期限 | FR-B01 | 2 天 | 业务方；已确认 |
| Q-03 | 范围 | FR-B02 | 待核 | 未解决 |

| ID | Question | Owner / Status |
|---|---|---|
| Q-04 | Who? | PM / closed |
| Q-05 | When? | unresolved |
| Q-06 | Where? | confirmed |
| Q-06 | Where? | pending |
| Q-08 | Which? | pending / confirmed |
| Q-09 | Why? | confirmed ||

| Q-07 | legacy row | confirmed |

```md
| ID | Question | Status |
|---|---|---|
| Q-03 | Example | closed |
```
"""
        idx = src.index(text, src.DEFAULT_PATTERNS)
        self.assertEqual(set(idx["open"]), {"Q-01", "Q-03", "Q-05", "Q-06", "Q-07", "Q-08", "Q-09"})
        self.assertEqual(set(idx["resolved"]), {"Q-02", "Q-04"})
        self.assertIn("2 天", idx["resolved"]["Q-02"])

    def test_first_mention_uses_whole_ids(self):
        src = mod("source_index")
        idx = src.index("Q-020 longer\nQ-02短", src.DEFAULT_PATTERNS)
        self.assertEqual(idx["open"]["Q-02"], "Q-02短")


class ThemeTests(unittest.TestCase):
    THEMES = {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((SKILL / "themes").glob("*.json"))}

    def test_bundled_themes_pass(self):
        self.assertEqual(sorted(self.THEMES), ["blue", "dark", "neutral"])
        for name, t in self.THEMES.items():
            self.assertEqual(mod("contrast").problems(t), [], name)
            self.assertIsInstance(t["label"], dict, name)
            self.assertTrue(t["label"].get("zh-CN"), name)
            self.assertTrue(t["label"].get("en"), name)

    def test_low_contrast_is_reported(self):
        t = dict(self.THEMES["neutral"], text="#C0C4CA")
        self.assertTrue(any(m.startswith("text 在 bg") for m in mod("contrast").problems(t)))

    def test_optional_success_is_checked_when_present(self):
        t = dict(self.THEMES["neutral"], success="#7FD39A")
        self.assertTrue(any(m.startswith("success 在 surface") for m in mod("contrast").problems(t)))
        self.assertEqual(mod("contrast").problems(dict(self.THEMES["neutral"], success="#1A7F37")), [])

    def test_known_ratio(self):
        self.assertAlmostEqual(mod("contrast").ratio("#000000", "#FFFFFF"), 21.0, places=1)


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.out = Path(self.td.name) / "p.html"

    def tearDown(self):
        self.td.cleanup()

    def test_example_builds_into_one_offline_file(self):
        html = mod("build").build(EXAMPLE, self.out).read_text(encoding="utf-8")
        self.assertNotRegex(html, r"""(?:src|href)=["']https?://""")
        self.assertEqual(html.count("<script"), 5)
        self.assertNotIn("/*@", html)
        data = json.loads(re.search(r'<script type="application/json" id="p-data">(.*?)</script>', html, re.S).group(1))
        self.assertEqual(data["defs"]["Q-01"], "Q-01 | 借用期限多长，超期怎么处理？ | 借用表单、提醒")
        self.assertEqual(sorted(data["themes"]), ["blue", "dark", "neutral"])

    def test_closing_script_tag_in_source_is_escaped(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "proto"
            src.mkdir()
            for f in ("manifest.json", "source.md", "rules.js", "scenarios.json", "worst-case.json", "trace.md"):
                (src / f).write_text((EXAMPLE.parent / f).read_text(encoding="utf-8"), encoding="utf-8")
            (src / "pages").mkdir()
            page = (EXAMPLE.parent / "pages" / "devices.js").read_text(encoding="utf-8")
            (src / "pages" / "devices.js").write_text(page + '\nvar s = "</script>";\n', encoding="utf-8")
            html = mod("build").build(src / "manifest.json", self.out).read_text(encoding="utf-8")
            self.assertIn('"<\\/script>"', html)

    def test_markup_in_data_keeps_json_valid(self):
        note = "<!-- review note --> </script>"
        p = mod("build").load(EXAMPLE)
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "proto"
            src.mkdir()
            for f in ("manifest.json", "source.md", "rules.js", "worst-case.json", "trace.md"):
                (src / f).write_text((EXAMPLE.parent / f).read_text(encoding="utf-8"), encoding="utf-8")
            p["scenarios"][0]["data"]["note"] = note
            (src / "scenarios.json").write_text(json.dumps(p["scenarios"], ensure_ascii=False), encoding="utf-8")
            (src / "pages").mkdir()
            (src / "pages" / "devices.js").write_text((EXAMPLE.parent / "pages" / "devices.js").read_text(encoding="utf-8"), encoding="utf-8")
            html = mod("build").build(src / "manifest.json", self.out).read_text(encoding="utf-8")
        raw = re.search(r'<script type="application/json" id="p-data">(.*?)</script>', html, re.S).group(1)
        self.assertNotIn("<", raw)
        self.assertEqual(json.loads(raw)["scenarios"][0]["data"]["note"], note)

    def test_unknown_theme_fails(self):
        with self.assertRaises(mod("build").BuildError):
            mod("build").build(EXAMPLE, self.out, theme="pink")

    def test_cli_reports_missing_file(self):
        with tempfile.TemporaryDirectory() as td:
            m = Path(td) / "manifest.json"
            m.write_text(json.dumps({"title": "x", "source": "nope.md", "roles": [{"id": "a"}], "scenarios": "s.json", "pages": ["p.js"]}), encoding="utf-8")
            r = subprocess.run([sys.executable, str(SKILL / "scripts" / "build.py"), str(m)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            self.assertIn("找不到", r.stderr)

    def test_worst_case_is_embedded_in_example_build(self):
        html = mod("build").build(EXAMPLE, self.out).read_text(encoding="utf-8")
        data = json.loads(re.search(r'<script type="application/json" id="p-data">(.*?)</script>', html, re.S).group(1))
        self.assertEqual(data["worst_case"]["data"]["total"], 1284)
        self.assertEqual(len(data["worst_case"]["data"]["devices"]), 40)

    def test_build_without_worst_case_sets_null(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "proto"
            src.mkdir()
            for f in ("source.md", "rules.js", "scenarios.json", "trace.md"):
                (src / f).write_text((EXAMPLE.parent / f).read_text(encoding="utf-8"), encoding="utf-8")
            m = json.loads((EXAMPLE).read_text(encoding="utf-8"))
            m.pop("worst_case", None)
            (src / "manifest.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
            (src / "pages").mkdir()
            (src / "pages" / "devices.js").write_text((EXAMPLE.parent / "pages" / "devices.js").read_text(encoding="utf-8"), encoding="utf-8")
            html = mod("build").build(src / "manifest.json", self.out).read_text(encoding="utf-8")
            self.assertEqual(mod("check").check(src / "manifest.json"), [])
        data = json.loads(re.search(r'<script type="application/json" id="p-data">(.*?)</script>', html, re.S).group(1))
        self.assertIsNone(data["worst_case"])

    def test_invalid_or_missing_worst_case_fails_build(self):
        cases = [
            None,
            "[]",
            '{"note": "x"}',
            '{"data": {}}',
            '{"note": 123, "data": {"devices": []}}',
        ]
        for payload in cases:
            with tempfile.TemporaryDirectory() as td, self.subTest(payload=payload):
                src = Path(td) / "proto"
                src.mkdir()
                for f in ("manifest.json", "source.md", "rules.js", "scenarios.json", "trace.md"):
                    (src / f).write_text((EXAMPLE.parent / f).read_text(encoding="utf-8"), encoding="utf-8")
                (src / "pages").mkdir()
                (src / "pages" / "devices.js").write_text((EXAMPLE.parent / "pages" / "devices.js").read_text(encoding="utf-8"), encoding="utf-8")
                if payload is not None:
                    (src / "worst-case.json").write_text(payload, encoding="utf-8")
                with self.assertRaises(mod("build").BuildError):
                    mod("build").build(src / "manifest.json", self.out)

    def test_markup_in_worst_case_keeps_json_valid(self):
        note = "<!-- worst-case --> </script>"
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "proto"
            src.mkdir()
            for f in ("manifest.json", "source.md", "rules.js", "scenarios.json", "trace.md"):
                (src / f).write_text((EXAMPLE.parent / f).read_text(encoding="utf-8"), encoding="utf-8")
            wc = json.loads((EXAMPLE.parent / "worst-case.json").read_text(encoding="utf-8"))
            wc["note"] = note
            (src / "worst-case.json").write_text(json.dumps(wc, ensure_ascii=False), encoding="utf-8")
            (src / "pages").mkdir()
            (src / "pages" / "devices.js").write_text((EXAMPLE.parent / "pages" / "devices.js").read_text(encoding="utf-8"), encoding="utf-8")
            html = mod("build").build(src / "manifest.json", self.out).read_text(encoding="utf-8")
        raw = re.search(r'<script type="application/json" id="p-data">(.*?)</script>', html, re.S).group(1)
        self.assertNotIn("<", raw)
        self.assertEqual(json.loads(raw)["worst_case"]["note"], note)

    def test_english_example_builds_offline_with_en_language(self):
        html = mod("build").build(EXAMPLE_EN, self.out).read_text(encoding="utf-8")
        self.assertIn('<html lang="en">', html)
        self.assertNotRegex(html, r"""(?:src|href)=["']https?://""")
        self.assertNotIn("/*@", html)
        data = json.loads(re.search(r'<script type="application/json" id="p-data">(.*?)</script>', html, re.S).group(1))
        self.assertEqual(data["language"], "en")
        self.assertEqual(data["labels"], {})
        self.assertEqual(len(data["worst_case"]["data"]["devices"]), 40)

    def test_manifest_labels_override_is_embedded_and_validated(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "proto"
            src.mkdir()
            for f in ("source.md", "rules.js", "scenarios.json", "worst-case.json", "trace.md"):
                (src / f).write_text((EXAMPLE_EN.parent / f).read_text(encoding="utf-8"), encoding="utf-8")
            (src / "pages").mkdir()
            (src / "pages" / "devices.js").write_text((EXAMPLE_EN.parent / "pages" / "devices.js").read_text(encoding="utf-8"), encoding="utf-8")
            m = json.loads(EXAMPLE_EN.read_text(encoding="utf-8"))
            m["labels"] = {"scenario": "Scénario", "back": "Retour"}
            (src / "manifest.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
            html = mod("build").build(src / "manifest.json", self.out).read_text(encoding="utf-8")
            data = json.loads(re.search(r'<script type="application/json" id="p-data">(.*?)</script>', html, re.S).group(1))
            self.assertEqual(data["labels"], {"scenario": "Scénario", "back": "Retour"})
            for bad in (["x"], {"scenario": 123}):
                m["labels"] = bad
                (src / "manifest.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
                with self.assertRaises(mod("build").BuildError):
                    mod("build").build(src / "manifest.json", self.out)

    def _copy_example(self, td, mutate_manifest=None):
        src = Path(td) / "proto"
        src.mkdir()
        for f in ("manifest.json", "source.md", "rules.js", "scenarios.json", "worst-case.json", "trace.md"):
            (src / f).write_text((EXAMPLE.parent / f).read_text(encoding="utf-8"), encoding="utf-8")
        (src / "pages").mkdir()
        (src / "pages" / "devices.js").write_text((EXAMPLE.parent / "pages" / "devices.js").read_text(encoding="utf-8"), encoding="utf-8")
        if mutate_manifest:
            m = json.loads((src / "manifest.json").read_text(encoding="utf-8"))
            mutate_manifest(m)
            (src / "manifest.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
        return src

    def test_relative_path_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            outside = Path(td) / "outside-canary.txt"
            outside.write_text("CANARY_OUTSIDE_ROOT_9f2a1b", encoding="utf-8")
            nested = Path(td) / "nested"
            nested.mkdir()
            for field in ("source", "rules", "scenarios", "worst_case", "trace", "design"):
                with self.subTest(field=field):
                    sub = nested / f"case_{field}"
                    sub.mkdir()
                    src = self._copy_example(sub, lambda m, f=field: m.update({f: "../../../outside-canary.txt"}))
                    with self.assertRaises(mod("build").BuildError):
                        mod("build").load(src / "manifest.json")
            sub = nested / "case_pages"
            sub.mkdir()
            src = self._copy_example(sub, lambda m: m.update(pages=["../../../outside-canary.txt"]))
            with self.assertRaises(mod("build").BuildError):
                mod("build").load(src / "manifest.json")

    def test_absolute_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            outside = Path(td) / "secret.txt"
            outside.write_text("SECRET", encoding="utf-8")
            src = self._copy_example(td, lambda m: m.update(rules=str(outside.resolve())))
            with self.assertRaises(mod("build").BuildError):
                mod("build").load(src / "manifest.json")
            # Even an absolute path inside root must be rejected
            inside_abs = str((src / "rules.js").resolve())
            m = json.loads((src / "manifest.json").read_text(encoding="utf-8"))
            m["rules"] = inside_abs
            (src / "manifest.json").write_text(json.dumps(m, ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(mod("build").BuildError):
                mod("build").load(src / "manifest.json")

    def test_symlink_escaping_root_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            outside = Path(td) / "outside.txt"
            outside.write_text("OUTSIDE_SYMLINK_SECRET", encoding="utf-8")
            src = self._copy_example(td, lambda m: m.update(rules="link.js"))
            (src / "link.js").symlink_to(outside)
            with self.assertRaises(mod("build").BuildError):
                mod("build").load(src / "manifest.json")

    def test_invalid_path_entries_raise_build_error(self):
        cases = [
            ("non_string_rules", lambda m: m.update(rules=123)),
            ("non_string_design", lambda m: m.update(design={"path": "design.json"})),
            ("empty_page_entry", lambda m: m.update(pages=[""])),
            ("non_string_page_entry", lambda m: m.update(pages=[123])),
            ("non_list_pages", lambda m: m.update(pages="pages/devices.js")),
            ("root_dot_path", lambda m: m.update(rules=".")),
        ]
        for name, mutate in cases:
            with tempfile.TemporaryDirectory() as td, self.subTest(case=name):
                src = self._copy_example(td, mutate)
                with self.assertRaises(mod("build").BuildError):
                    mod("build").load(src / "manifest.json")

    def test_html_and_case_insensitive_script_tags_are_escaped(self):
        title = 'Demo</title><meta name="inert-title-marker" content="1"><title>'
        lang = 'zh-CN" data-inert-lang-marker="1'
        with tempfile.TemporaryDirectory() as td:
            src = self._copy_example(td, lambda m: m.update(title=title, language=lang))
            page_path = src / "pages" / "devices.js"
            page_path.write_text(page_path.read_text(encoding="utf-8") + '\nvar x = "</SCRIPT>";\n', encoding="utf-8")
            out_html = mod("build").build(src / "manifest.json", self.out).read_text(encoding="utf-8")
        self.assertIn(
            '<html lang="zh-CN&quot; data-inert-lang-marker=&quot;1">',
            out_html,
        )
        self.assertIn(
            "<title>Demo&lt;/title&gt;&lt;meta name=&quot;inert-title-marker&quot; content=&quot;1&quot;&gt;&lt;title&gt;</title>",
            out_html,
        )
        self.assertNotIn("</SCRIPT>", out_html)
        self.assertIn('"<\\/script>"', out_html)
        self.assertEqual(out_html.count("<script"), 5)
        self.assertEqual(len(re.findall(r"</script>", out_html, re.IGNORECASE)), 5)

    def test_page_header_comment_rejects_bad_slug_and_script_safe_escapes(self):
        self.assertEqual(mod("build").script_safe("pages/a</SCRIPT>b.js"), "pages/a<\\/script>b.js")
        with tempfile.TemporaryDirectory() as td:
            bad_rel = "pages/a</SCRIPT>b.js"
            src = self._copy_example(td, lambda m: m.update(pages=[bad_rel]))
            (src / bad_rel).parent.mkdir(parents=True, exist_ok=True)
            (src / bad_rel).write_text((src / "pages" / "devices.js").read_text(encoding="utf-8"), encoding="utf-8")
            with self.assertRaisesRegex(mod("build").BuildError, r"SEC-2"):
                mod("build").build(src / "manifest.json", self.out)

    def test_sec4_blocks_dangerous_protocols_and_inline_events_in_build(self):
        payloads = [
            '\nvar u = "<a href=\\"javascript:alert(1)\\">x</a>";\n',
            '\nvar b = "<button onclick=\\"alert(1)\\">x</button>";\n',
            '\nvar s = "<script src=\\"https://evil.example/x.js\\"></script>";\n',
        ]
        for snippet in payloads:
            with tempfile.TemporaryDirectory() as td, self.subTest(snippet=snippet):
                src = self._copy_example(td)
                p = src / "pages" / "devices.js"
                p.write_text(p.read_text(encoding="utf-8") + snippet, encoding="utf-8")
                with self.assertRaisesRegex(mod("build").BuildError, r"SEC-4"):
                    mod("build").build(src / "manifest.json", self.out)


class CheckTests(unittest.TestCase):
    def codes(self, mutate):
        p = mod("build").load(EXAMPLE)
        mutate(p)
        return {c for _, c, _, _ in mod("check").check_parts(p)}

    def test_example_is_clean(self):
        self.assertEqual(mod("check").check(EXAMPLE), [])

    def test_english_example_is_clean(self):
        self.assertEqual(mod("check").check(EXAMPLE_EN), [])

    def test_selftest_passes(self):
        r = subprocess.run([sys.executable, str(SKILL / "scripts" / "check.py"), "--selftest"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_open_question_excused_in_trace(self):
        self.assertNotIn("T2", self.codes(lambda p: None))
        self.assertIn("T2", self.codes(lambda p: p.update(trace=p["trace"].replace("不涉及：", ""))))

    def test_another_id_or_commented_badge_cannot_cover_a_gap(self):
        self.assertIn("T2", self.codes(lambda p: p.update(trace=p["trace"].replace("Q-02", "Q-020"))))
        self.assertIn("T2", self.codes(lambda p: p.update(pages=[("page.js", '// data-open="Q-01"')])))

    def test_resolved_question_cannot_be_annotated_open(self):
        p = mod("build").load(EXAMPLE)
        p["source"] += "\n| ID | Question | Status |\n|---|---|---|\n| Q-01 | Term | resolved |\n"
        self.assertIn("T3", {c for _, c, _, _ in mod("check").check_parts(p)})
        p["pages"] = [(r, s.replace('data-open="Q-01"', "")) for r, s in p["pages"]]
        self.assertEqual(mod("check").check_parts(p), [])

    def test_confirmed_text_marked_as_proposed(self):
        for fragment in ('<h2 data-proposal="FR-B01">设备</h2>',
                         'c.flash("已借出", {proposal: "FR-B01"})',
                         'Proto.page("x", {label: "设备", proposal: "FR-B01"})'):
            with self.subTest(fragment=fragment):
                def append(p):
                    p["pages"].append(("page.js", fragment))
                self.assertIn("W3", self.codes(append))
        self.assertNotIn("W3", self.codes(lambda p: p["pages"].append(
            ("page.js", '<p data-proposal="FR-B01">设备说明</p>'))))

    def test_previous_snapshot_comparison_reports_lost_ids_and_text(self):
        previous = mod("build").load(EXAMPLE)
        current = copy.deepcopy(previous)
        current["manifest"]["confirmed_text"].remove("设备")
        current["source"] = current["source"].replace("Q-02", "Q-20")
        previous["source"] += "\n| ID | Question | Status |\n|---|---|---|\n| Q-01 | Term | closed |\n"
        issues = mod("check").check_parts(current, previous=previous)
        self.assertEqual({(level, code) for level, code, _, _ in issues},
                         {("finding", "W4"), ("finding", "T4"), ("error", "T2")})
        self.assertEqual(len([i for i in issues if i[1] == "T4"]), 2)

    def test_previous_snapshot_accepts_a_resolution(self):
        previous = mod("build").load(EXAMPLE)
        current = copy.deepcopy(previous)
        current["source"] += "\n| ID | Question | Status |\n|---|---|---|\n| Q-02 | Return | closed |\n"
        self.assertEqual(mod("check").check_parts(current, previous=previous), [])

    def test_assigned_annotation_counts_as_shown(self):
        add = '\nvar opt = {}; opt.open = "Q-01";\n'
        drop = lambda s: s.replace('data-open="Q-01"', "")
        self.assertIn("T2", self.codes(lambda p: p.update(pages=[(r, drop(s)) for r, s in p["pages"]])))
        self.assertNotIn("T2", self.codes(lambda p: p.update(pages=[(r, drop(s) + add) for r, s in p["pages"]])))

    def test_variable_annotation_is_a_note(self):
        add = '\nc.flash("x", { rule: why.rule });\n'
        self.assertIn("N2", self.codes(lambda p: p.update(pages=[(r, s + add) for r, s in p["pages"]])))

    def test_exit_codes(self):
        self.assertEqual(mod("check").report([]), 0)
        self.assertEqual(mod("check").report([("finding", "C1", "m", "x")]), 2)
        self.assertEqual(mod("check").report([("finding", "C1", "m", "x"), ("error", "T1", "m", "y")]), 1)

    def test_worst_case_invalid_status_is_c2(self):
        def mutate(p):
            p["worst_case"]["data"]["devices"][0]["status"] = "维修中"
        self.assertIn("C2", self.codes(mutate))

    def test_thin_worst_case_triggers_n3(self):
        def mutate(p):
            p["worst_case"] = {"data": {"devices": [{"id": "d1", "name": "投影仪", "status": "可借"}]}}
        items = mod("check").check_parts((lambda p: (mutate(p), p)[1])(mod("build").load(EXAMPLE)))
        n3 = [msg for lvl, code, _, msg in items if (lvl, code) == ("note", "N3")]
        self.assertEqual(len(n3), 2)

    def test_single_object_worst_case_with_long_text_has_no_n3(self):
        def mutate(p):
            p["worst_case"] = {"data": {"title": "超长单对象标题用于验证没有列表时不会误报行数不足的问题"}}
        self.assertNotIn("N3", self.codes(mutate))

    def test_missing_worst_case_is_m1(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "proto"
            src.mkdir()
            for f in ("manifest.json", "source.md", "rules.js", "scenarios.json", "trace.md"):
                (src / f).write_text((EXAMPLE.parent / f).read_text(encoding="utf-8"), encoding="utf-8")
            (src / "pages").mkdir()
            (src / "pages" / "devices.js").write_text((EXAMPLE.parent / "pages" / "devices.js").read_text(encoding="utf-8"), encoding="utf-8")
            self.assertIn("M1", {c for _, c, _, _ in mod("check").check(src / "manifest.json")})


class RuntimeWorstCaseTests(unittest.TestCase):
    def test_runtime_has_worst_case_features(self):
        js = (SKILL / "runtime" / "runtime.js").read_text(encoding="utf-8")
        css = (SKILL / "runtime" / "runtime.css").read_text(encoding="utf-8")
        for token in ("data-bar-content", "setContent", "worst_case", "演示数据", "最坏情况", "p-worst-on", "p-worst-banner"):
            self.assertIn(token, js)
        for token in (".p-seg", ".p-worst-banner", ".p-table-wrap", ".p-scroll", ".p-table-foot", "overflow-wrap: anywhere", "white-space: nowrap"):
            self.assertIn(token, css)

    def test_runtime_has_localization_and_accessible_overlay_features(self):
        js = (SKILL / "runtime" / "runtime.js").read_text(encoding="utf-8")
        css = (SKILL / "runtime" / "runtime.css").read_text(encoding="utf-8")
        for token in ("LOCALES", "D.labels", "themeLabel", "--p-changed-prefix", 'role="dialog"', 'aria-modal="true"', 'e.key !== "Escape"', "document.createElement(\"button\")"):
            self.assertIn(token, js)
        for token in ("--p-changed-prefix", "calc(100vw - 16px)", ".p-badge:focus-visible"):
            self.assertIn(token, css)


class PackageTests(unittest.TestCase):
    def test_frontmatter_name_matches_directory(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(text, r'\A---\nname: "saan-prototype"\ndescription: ".+"')

    def test_referenced_files_exist(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        refs = re.findall(r"\]\(([^)#]+)\)", text) + re.findall(r"`((?:scripts|assets|patterns|themes|references)/[^`]*)`", text)
        for rel in refs:
            self.assertTrue((SKILL / rel).exists(), rel)

    def test_package_has_no_paths_outside_itself(self):
        for f in SKILL.rglob("*"):
            if f.is_file() and f.suffix in {".md", ".py", ".js", ".json", ".html", ".yaml"}:
                self.assertNotIn("../../", f.read_text(encoding="utf-8"), f)


if __name__ == "__main__":
    unittest.main()
