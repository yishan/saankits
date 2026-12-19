"""Unit tests for scripts/render_smoke.py."""
import contextlib
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
import threading
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import render_smoke


def _write_fake_artifacts(cmd, png=False):
    spec = Path(cmd[2])
    out = Path(cmd[cmd.index("--outdir") + 1])
    svg = Path(cmd[cmd.index("--svg") + 1])
    wb = Path(cmd[cmd.index("--wb") + 1])
    stem = spec.stem
    svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50"></svg>', encoding="utf-8")
    wb.write_text(json.dumps({"nodes": [stem]}), encoding="utf-8")
    artifacts = {
        "svg": {"status": "generated"},
        "html": {"status": "generated"},
        "wb": {"status": "generated"},
    }
    if png:
        png_header = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + struct.pack(">II", 120, 80) + b"\x08\x02\x00\x00\x00"
        (out / f"{stem}.png").write_bytes(png_header)
        artifacts["png"] = {"status": "generated"}
    (out / f"{stem}.result.json").write_text(
        json.dumps({"status": "generated", "artifacts": artifacts}),
        encoding="utf-8",
    )


def _expected_stems():
    skill = REPO / "skills/saan-diagram"
    examples = sorted((skill / "assets").glob("*.yaml")) + sorted((skill / "assets/en").glob("*.yaml"))
    return [p.stem for p in examples]


class RenderSmokeTests(unittest.TestCase):
    def test_default_jobs_is_bounded(self):
        cases = [(None, 1), (1, 1), (2, 2), (4, 4), (16, 4)]
        for cpu_count, expected in cases:
            with patch("render_smoke.os.cpu_count", return_value=cpu_count):
                self.assertEqual(render_smoke.default_jobs(), expected)

    def test_jobs_argument_parsing_and_validation(self):
        with patch("render_smoke.os.cpu_count", return_value=8):
            args = render_smoke.build_parser().parse_args([])
            self.assertEqual(args.jobs, 4)

        self.assertEqual(render_smoke.build_parser().parse_args(["--jobs", "3"]).jobs, 3)
        self.assertEqual(render_smoke.build_parser().parse_args(["-j", "1"]).jobs, 1)

        for bad in ("0", "-1", "abc"):
            with contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as ctx:
                    render_smoke.build_parser().parse_args(["--jobs", bad])
                self.assertNotEqual(ctx.exception.code, 0)

    def test_concurrent_execution_and_deterministic_ordering(self):
        stems = _expected_stems()
        self.assertEqual(len(stems), 18)

        lock = threading.Lock()
        active = 0
        max_active = 0
        barrier = threading.Barrier(2, timeout=2.0)
        barrier_hit = threading.Event()

        def fake_run(cmd, capture_output=True, text=True):
            nonlocal active, max_active
            spec = Path(cmd[2])
            idx = stems.index(spec.stem)
            with lock:
                active += 1
                if active > max_active:
                    max_active = active
            try:
                if not barrier_hit.is_set():
                    try:
                        barrier.wait()
                        barrier_hit.set()
                    except threading.BrokenBarrierError:
                        pass
                # Invert delays on early items so later items complete first.
                if idx < 4:
                    time.sleep(0.03 * (4 - idx))
                _write_fake_artifacts(cmd, png="--all" in cmd)
                return SimpleNamespace(returncode=0, stdout="", stderr="")
            finally:
                with lock:
                    active -= 1

        buf = io.StringIO()
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("render_smoke.subprocess.run", side_effect=fake_run):
                with contextlib.redirect_stdout(buf):
                    render_smoke.main(["--outdir", tmpdir, "--jobs", "4"])

        self.assertGreaterEqual(max_active, 2, "Expected concurrent worker execution")
        lines = buf.getvalue().splitlines()
        expected_lines = [f"PASS {stem}: SVG + HTML + DSL" for stem in stems] + ["PASS 18 examples"]
        self.assertEqual(lines, expected_lines)

    def test_png_mode_passes_all_flag_and_validates_png(self):
        stems = _expected_stems()
        seen_all = []

        def fake_run(cmd, capture_output=True, text=True):
            seen_all.append("--all" in cmd)
            _write_fake_artifacts(cmd, png=True)
            return SimpleNamespace(returncode=0, stdout="", stderr="")

        buf = io.StringIO()
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("render_smoke.subprocess.run", side_effect=fake_run):
                with contextlib.redirect_stdout(buf):
                    render_smoke.main(["--outdir", tmpdir, "--png", "-j", "2"])

        self.assertEqual(len(seen_all), 18)
        self.assertTrue(all(seen_all))
        lines = buf.getvalue().splitlines()
        expected_lines = [f"PASS {stem}: SVG + HTML + DSL + PNG" for stem in stems] + ["PASS 18 examples"]
        self.assertEqual(lines, expected_lines)

    def test_failure_propagation_includes_stem_exit_stdout_stderr(self):
        stems = _expected_stems()
        failing_stem = stems[5]

        def fake_run(cmd, capture_output=True, text=True):
            spec = Path(cmd[2])
            if spec.stem == failing_stem:
                return SimpleNamespace(returncode=3, stdout="render stdout", stderr="render stderr")
            _write_fake_artifacts(cmd, png=False)
            return SimpleNamespace(returncode=0, stdout="", stderr="")

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("render_smoke.subprocess.run", side_effect=fake_run):
                with contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaises(RuntimeError) as ctx:
                        render_smoke.main(["--outdir", tmpdir, "--jobs", "4"])

        msg = str(ctx.exception)
        self.assertIn(failing_stem, msg)
        self.assertIn("exit 3", msg)
        self.assertIn("render stdout", msg)
        self.assertIn("render stderr", msg)

    def test_assertion_failure_propagates(self):
        stems = _expected_stems()
        bad_stem = stems[2]

        def fake_run(cmd, capture_output=True, text=True):
            _write_fake_artifacts(cmd, png=False)
            spec = Path(cmd[2])
            if spec.stem == bad_stem:
                svg = Path(cmd[cmd.index("--svg") + 1])
                svg.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 0 0"></svg>', encoding="utf-8")
            return SimpleNamespace(returncode=0, stdout="", stderr="")

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch("render_smoke.subprocess.run", side_effect=fake_run):
                with contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaises(AssertionError) as ctx:
                        render_smoke.main(["--outdir", tmpdir, "--jobs", "4"])

        self.assertIn(bad_stem, str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
