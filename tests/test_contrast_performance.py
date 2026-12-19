"""Parity, exact paint-order containment, and performance regressions for contrast_findings."""
import cProfile
import io
import pstats
import re as _re
import statistics
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "skills/saan-diagram/scripts"
sys.path.insert(0, str(SCRIPTS))
import render as r


def _ref_lum(h):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    rv, gv, bv = (ch(v) for v in r._rgb(h))
    return 0.2126 * rv + 0.7152 * gv + 0.0722 * bv


def _ref_contrast(a, b):
    la, lb = sorted((_ref_lum(a), _ref_lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _ref_ct_attr(tag, name):
    m = _re.search(rf'\b{name}="([^"]*)"', tag)
    return m.group(1) if m else None


def _ref_ct_color(v):
    return v if v and _re.fullmatch(r"#[0-9a-fA-F]{6}", v) else None


def reference_contrast_findings(svg):
    """Reference implementation of the original unoptimized contrast_findings algorithm."""
    items = []
    for m in _re.finditer(r"<(rect|text)\b([^>]*)>(?:([^<]*)</text>)?", svg):
        kind, tag, body = m.group(1), m.group(2), m.group(3)
        if kind == "rect":
            try:
                x, y, w, h = (float(_ref_ct_attr(tag, a) or 0) for a in ("x", "y", "width", "height"))
            except ValueError:
                continue
            items.append(("rect", x, y, w, h, _ref_ct_color(_ref_ct_attr(tag, "fill")),
                          "#000000" if 'data-ct="stroked"' in tag else _ref_ct_color(_ref_ct_attr(tag, "stroke")),
                          _ref_ct_attr(tag, "data-ct"), _ref_ct_attr(tag, "opacity")))
        else:
            try:
                x, y = float(_ref_ct_attr(tag, "x") or 0), float(_ref_ct_attr(tag, "y") or 0)
                op = float(_ref_ct_attr(tag, "fill-opacity") or _ref_ct_attr(tag, "opacity") or 1)
            except ValueError:
                continue
            items.append(("text", x, y, _ref_ct_color(_ref_ct_attr(tag, "fill")),
                          float(_ref_ct_attr(tag, "font-size") or 12), body or "",
                          _ref_ct_color(_ref_ct_attr(tag, "data-ct-bg")), op))
    rects = [i for i in items if i[0] == "rect"]
    has_child = set()
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            if a[1] <= b[1] and a[2] <= b[2] and a[1] + a[3] >= b[1] + b[3] and a[2] + a[4] >= b[2] + b[4] and b[3] > 2 and b[4] > 2:
                has_child.add(i)
                break
    out, seen, painted, ri = [], set(), [], -1

    def under(px, py, pw=0, ph=0):
        for rect in reversed(painted):
            if rect[1] <= px and rect[2] <= py and rect[1] + rect[3] >= px + pw and rect[2] + rect[4] >= py + ph:
                return rect[5]
        return "#FFFFFF"

    for it in items:
        if it[0] == "rect":
            ri += 1
            _, x, y, w, h, fill, stroke, role, op = it
            if not fill or w <= 2 or h <= 2 or (op and float(op) == 0):
                continue
            bg = under(x, y, w, h)
            mask = fill.upper() == bg.upper() and not stroke and (role == "titlebar" or h <= 20 or w >= 400 or h > 60)
            if not mask:
                ok = _ref_contrast(fill, bg) >= (r.CT_CONTAINER if ri in has_child else r.CT_ELEMENT)
                if stroke and _ref_contrast(stroke, bg) >= r.CT_STROKE:
                    ok = True
                if not ok and (fill, bg) not in seen:
                    seen.add((fill, bg))
                    out.append(("CT1", f"[CT1] 形状 {fill} 和背景 {bg} 对比度只有 {_ref_contrast(fill, bg):.2f}，看不出边界：换深一档或加描边"))
            painted.append(it)
        else:
            _, x, y, fill, size, body, backdrop, op = it
            if not fill or not _re.search(r"[0-9A-Za-z\u4e00-\u9fff]", body):
                continue
            bg = backdrop or under(x, y - size / 2)
            eff = r.mix(bg, fill, max(0.0, min(1.0, op))) if op < 1 else fill
            need = r.CT_TEXT
            if _ref_contrast(eff, bg) <= need and (eff, bg, "t") not in seen:
                seen.add((eff, bg, "t"))
                out.append(("CT2", f"[CT2] 文字『{body[:12]}』{eff} 在背景 {bg} 上对比度 {_ref_contrast(eff, bg):.2f}，低于 {need}"))
    return out


def make_synthetic_svg(n_pairs):
    """Build a synthetic SVG with canvas, zones, and n_pairs of rect + text."""
    parts = ['<svg xmlns="http://www.w3.org/2000/svg">']
    parts.append('<rect x="0" y="0" width="4000" height="4000" fill="#FFFFFF"/>')
    for z in range(max(1, n_pairs // 25)):
        zx = (z % 5) * 700 + 20
        zy = (z // 5) * 400 + 20
        parts.append(f'<rect x="{zx}" y="{zy}" width="660" height="360" fill="#EFF5FF" stroke="#B8D0F8"/>')
    for i in range(n_pairs):
        col = i % 20
        row = i // 20
        x = col * 140 + 40
        y = row * 80 + 40
        parts.append(f'<rect x="{x}" y="{y}" width="120" height="52" fill="#E5EAF1" stroke="#BAC4D3"/>')
        parts.append(f'<text x="{x + 60}" y="{y + 30}" fill="#1E2430" font-size="13">Node {i}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


class ContrastParityTests(unittest.TestCase):
    @unittest.skipIf(r.yaml is None, "PyYAML required to load shipped YAML examples")
    def test_parity_across_all_examples_and_mutations(self):
        r._m_setup()
        for name in sorted(r.EXAMPLES):
            with self.subTest(example=name):
                d, *_ = r.build_spec(r._load_example(name))
                svg = d.svg("ct")[0]
                self.assertEqual(r.contrast_findings(svg), reference_contrast_findings(svg))

        for idx, (code, what, mk) in enumerate(r.MUTATIONS):
            with self.subTest(mutation=f"{idx}:{code}:{what}"):
                try:
                    d, *_ = r.build_spec(mk())
                except r.SpecError:
                    continue
                svg = d.svg("ct")[0]
                self.assertEqual(r.contrast_findings(svg), reference_contrast_findings(svg))

    def test_parity_on_overlapping_and_edge_case_svgs(self):
        cases = [
            # Duplicate attributes (first-match semantics)
            '<svg><rect x="0" y="0" width="200" height="100" fill="#FFFFFF" fill="#000000"/>'
            '<rect x="10" y="10" width="80" height="40" fill="#FAFAFA" fill="#111111"/>'
            '<text x="20" y="30" fill="#CCCCCC" fill="#000000" font-size="12">Dup</text></svg>',
            # Malformed numeric attributes skipped without raising
            '<svg><rect x="bad" y="0" width="100" height="50" fill="#FFFFFF"/>'
            '<rect x="10" y="10" width="80" height="40" fill="#FAFAFA"/>'
            '<text x="nan_bad" y="20" fill="#EEEEEE">Skip</text>'
            '<text x="20" y="30" fill="#EEEEEE" fill-opacity="bad">SkipOp</text>'
            '<text x="20" y="30" fill="#EEEEEE" font-size="12">Keep</text></svg>',
            # Negative coordinates, translucent text, data-ct="stroked", data-ct-bg, non-word text
            '<svg><rect x="-300" y="-200" width="800" height="600" fill="#1E2430"/>'
            '<rect x="-250" y="-150" width="120" height="50" fill="#1F2531" data-ct="stroked"/>'
            '<rect x="-100" y="-150" width="120" height="50" fill="#1F2531"/>'
            '<text x="-200" y="-120" fill="#222222" font-size="14">中文A1</text>'
            '<text x="-200" y="-120" fill="#222222" font-size="14">---</text>'
            '<text x="-200" y="-120" fill="#FFFFFF" fill-opacity="0.3" font-size="12">Fade</text>'
            '<text x="-200" y="-120" fill="#1E2430" data-ct-bg="#FFFFFF" font-size="12">Backed</text></svg>',
            # Synthetic dense diagram with intentional CT1 and CT2 failures
            make_synthetic_svg(120).replace(
                "</svg>",
                '<rect x="60" y="50" width="80" height="30" fill="#E6EBF2"/>'
                '<text x="80" y="70" fill="#D8DDE6" font-size="12">LowContrast</text></svg>',
            ),
        ]
        for idx, svg in enumerate(cases):
            with self.subTest(case=idx):
                self.assertEqual(r.contrast_findings(svg), reference_contrast_findings(svg))


class ContrastExactContainmentTests(unittest.TestCase):
    def test_paint_order_tie_breaking_between_grid_and_large_backdrop(self):
        # Case 1: Large dark backdrop painted AFTER a small light rect covers it.
        # Text inside the overlap must see the dark backdrop (#1E2430), so dark text (#222222) fails CT2.
        svg_large_on_top = (
            '<svg>'
            '<rect x="40" y="40" width="100" height="60" fill="#FFFFFF" stroke="#000000"/>'
            '<rect x="0" y="0" width="2000" height="2000" fill="#1E2430"/>'
            '<text x="60" y="70" fill="#222222" font-size="12">DarkOnDark</text>'
            '</svg>'
        )
        findings = r.contrast_findings(svg_large_on_top)
        self.assertEqual(findings, reference_contrast_findings(svg_large_on_top))
        self.assertTrue(any(code == "CT2" and "#1E2430" in msg for code, msg in findings), findings)

        # Case 2: Small light rect painted AFTER a large dark backdrop covers it.
        # Text inside the small rect must see #FFFFFF, so dark text (#222222) passes CT2.
        svg_small_on_top = (
            '<svg>'
            '<rect x="0" y="0" width="2000" height="2000" fill="#1E2430"/>'
            '<rect x="40" y="40" width="100" height="60" fill="#FFFFFF" stroke="#000000"/>'
            '<text x="60" y="70" fill="#222222" font-size="12">DarkOnLight</text>'
            '</svg>'
        )
        self.assertEqual(r.contrast_findings(svg_small_on_top), [])
        self.assertEqual(r.contrast_findings(svg_small_on_top), reference_contrast_findings(svg_small_on_top))

    def test_has_child_exact_paint_order_and_size_rules(self):
        # #F3F5F8 on #FFFFFF has contrast ~1.09: passes CT_CONTAINER (1.05) but fails CT_ELEMENT (1.15).
        container_fill = "#F3F5F8"
        self.assertGreaterEqual(r.contrast(container_fill, "#FFFFFF"), r.CT_CONTAINER)
        self.assertLess(r.contrast(container_fill, "#FFFFFF"), r.CT_ELEMENT)

        # Child painted AFTER container with w>2, h>2 -> container uses CT_CONTAINER (passes).
        with_child_after = (
            '<svg><rect x="0" y="0" width="500" height="500" fill="#FFFFFF"/>'
            f'<rect x="20" y="20" width="160" height="100" fill="{container_fill}"/>'
            '<rect x="40" y="40" width="40" height="20" fill="#1E2430"/></svg>'
        )
        self.assertEqual(r.contrast_findings(with_child_after), [])
        self.assertEqual(r.contrast_findings(with_child_after), reference_contrast_findings(with_child_after))

        # Child painted BEFORE container -> NOT a child of container -> fails CT_ELEMENT.
        with_child_before = (
            '<svg><rect x="0" y="0" width="500" height="500" fill="#FFFFFF"/>'
            '<rect x="40" y="40" width="40" height="20" fill="#1E2430"/>'
            f'<rect x="20" y="20" width="160" height="100" fill="{container_fill}"/></svg>'
        )
        self.assertEqual(r.contrast_findings(with_child_before), reference_contrast_findings(with_child_before))
        self.assertTrue(any(code == "CT1" for code, _ in r.contrast_findings(with_child_before)))

        # Tiny child (w=2) does NOT qualify as a child -> fails CT_ELEMENT.
        with_tiny_child = (
            '<svg><rect x="0" y="0" width="500" height="500" fill="#FFFFFF"/>'
            f'<rect x="20" y="20" width="160" height="100" fill="{container_fill}"/>'
            '<rect x="40" y="40" width="2" height="20" fill="#1E2430"/></svg>'
        )
        self.assertEqual(r.contrast_findings(with_tiny_child), reference_contrast_findings(with_tiny_child))
        self.assertTrue(any(code == "CT1" for code, _ in r.contrast_findings(with_tiny_child)))

        # Wide backdrop container (> _CT_CHILD_MAX_CELLS) with child at the end -> uses early-exit scan and passes.
        wide_container = (
            '<svg><rect x="0" y="0" width="4000" height="4000" fill="#FFFFFF"/>'
            f'<rect x="10" y="10" width="3000" height="3000" fill="{container_fill}"/>'
            '<rect x="2500" y="2500" width="80" height="40" fill="#1E2430"/></svg>'
        )
        self.assertEqual(r.contrast_findings(wide_container), [])
        self.assertEqual(r.contrast_findings(wide_container), reference_contrast_findings(wide_container))

    def test_duplicate_attributes_preserve_first_match_semantics(self):
        # First fill (#FFFFFF) matches background (#FFFFFF) on a 100x30 rect -> CT1 failure.
        # Second fill (#1E2430) would have passed if last-match were mistakenly used.
        svg = '<svg><rect x="20" y="60" width="100" height="30" fill="#FFFFFF" fill="#1E2430"/></svg>'
        findings = r.contrast_findings(svg)
        self.assertEqual(findings, reference_contrast_findings(svg))
        self.assertTrue(any(code == "CT1" and "#FFFFFF" in msg for code, msg in findings), findings)


class ContrastPerformanceRegressionTests(unittest.TestCase):
    def test_memoization_and_single_pass_parsing_active(self):
        self.assertTrue(hasattr(r._lum, "cache_info"))
        self.assertTrue(hasattr(r.contrast, "cache_info"))
        r._lum.cache_clear()
        r.contrast.cache_clear()

        svg = make_synthetic_svg(50)
        with patch.object(r, "_ct_attr", side_effect=AssertionError("_ct_attr must not be called in hot path")):
            findings = r.contrast_findings(svg)
        self.assertEqual(findings, [])

        c_info = r.contrast.cache_info()
        l_info = r._lum.cache_info()
        self.assertGreater(c_info.hits, c_info.misses * 5)
        self.assertGreater(l_info.hits, 0)

    def test_scaling_benchmark_is_sub_quadratic_and_faster_than_reference(self):
        sizes = (50, 150, 300, 600)
        opt_medians = {}
        for n in sizes:
            svg = make_synthetic_svg(n)
            self.assertEqual(r.contrast_findings(svg), [])
            runs = []
            for _ in range(5):
                t0 = time.perf_counter()
                r.contrast_findings(svg)
                runs.append((time.perf_counter() - t0) * 1000.0)
            opt_medians[n] = statistics.median(runs)

        # 12x input growth (50 -> 600): linear is ~12x, quadratic baseline was ~19.4x.
        scaling_ratio = opt_medians[600] / max(opt_medians[50], 1e-6)
        self.assertLess(
            scaling_ratio,
            16.5,
            f"Expected sub-quadratic scaling from 50 to 600 pairs, got {scaling_ratio:.2f}x ({opt_medians})",
        )

        # Compare directly against naive reference on n=600 (hardware-independent regression guard).
        svg_600 = make_synthetic_svg(600)
        ref_runs = []
        for _ in range(3):
            t0 = time.perf_counter()
            reference_contrast_findings(svg_600)
            ref_runs.append((time.perf_counter() - t0) * 1000.0)
        ref_median = statistics.median(ref_runs)
        speedup = ref_median / max(opt_medians[600], 1e-6)
        self.assertGreater(
            speedup,
            3.0,
            f"Expected >3x speedup over naive reference at n=600, got {speedup:.2f}x "
            f"(ref={ref_median:.2f}ms, opt={opt_medians[600]:.2f}ms)",
        )

    @unittest.skipIf(r.yaml is None, "PyYAML required to run selftest")
    def test_selftest_cprofile_uses_cached_contrast_and_zero_ct_attr(self):
        r._lum.cache_clear()
        r.contrast.cache_clear()
        pr = cProfile.Profile()
        with io.StringIO() as buf:
            old_stdout = sys.stdout
            sys.stdout = buf
            try:
                pr.enable()
                ok = r.selftest()
                pr.disable()
            finally:
                sys.stdout = old_stdout
        self.assertTrue(ok)
        stats = pstats.Stats(pr).stats
        by_name = {func[2]: data for func, data in stats.items()}
        self.assertNotIn("_ct_attr", by_name)
        self.assertIn("contrast_findings", by_name)
        c_info = r.contrast.cache_info()
        self.assertGreater(c_info.hits, c_info.misses * 10)


if __name__ == "__main__":
    unittest.main()
