#!/usr/bin/env python3
"""Render every shipped YAML through the public CLI, with optional real PNGs."""
import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET


def default_jobs():
    return min(4, os.cpu_count() or 1)


def positive_int(value):
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"invalid positive integer: {value!r}") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("--jobs must be >= 1")
    return parsed


def build_parser():
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", action="store_true")
    ap.add_argument("--outdir", default="out/smoke")
    ap.add_argument("-j", "--jobs", type=positive_int, default=default_jobs(),
                    help="Number of concurrent worker threads (default: bounded by CPU count, max 4)")
    return ap


def render_example(spec, skill, out, png):
    stem = spec.stem
    svg, wb = out / f"{stem}.svg", out / f"{stem}.wb.json"
    cmd = [sys.executable, str(skill / "scripts/render.py"), str(spec), "--outdir", str(out),
           "--svg", str(svg), "--wb", str(wb)]
    if png:
        cmd.append("--all")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode:
        raise RuntimeError(f"{stem}: exit {proc.returncode}\n{proc.stdout}\n{proc.stderr}")
    root = ET.parse(svg).getroot()
    _, _, width, height = map(float, root.attrib["viewBox"].split())
    assert width > 0 and height > 0, stem
    assert json.loads(wb.read_text()), stem
    result = json.loads((out / f"{stem}.result.json").read_text())
    assert result["status"] == "generated", result
    assert all(x["status"] == "generated" for x in result["artifacts"].values()), result
    if png:
        data = (out / f"{stem}.png").read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n", stem
        assert all(n > 0 for n in struct.unpack(">II", data[16:24])), stem
    return f"PASS {stem}: SVG + HTML + DSL" + (" + PNG" if png else "")


def main(argv=None):
    args = build_parser().parse_args(argv)
    repo = Path(__file__).resolve().parents[1]
    skill = repo / "skills/saan-diagram"
    out = Path(args.outdir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    examples = sorted((skill / "assets").glob("*.yaml"))
    if len(examples) != 15:
        raise RuntimeError(f"Expected 15 shipped examples, found {len(examples)}")
    english = sorted((skill / "assets/en").glob("*.yaml"))
    if len(english) != 3:
        raise RuntimeError(f"Expected 3 English examples, found {len(english)}")
    examples += english
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as executor:
        futures = [
            executor.submit(render_example, spec, skill, out, args.png)
            for spec in examples
        ]
        try:
            for future in futures:
                print(future.result(), flush=True)
        except BaseException:
            for future in futures:
                future.cancel()
            raise
    print(f"PASS {len(examples)} examples")


if __name__ == "__main__":
    main()
