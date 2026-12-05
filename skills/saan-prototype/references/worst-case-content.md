# Worst-Case Content ("Use Your Worst Content" / 最糟糕内容实践)

If content is dynamically generated from user data, test the worst cases in the prototype: overly long names, two-line titles, unbreakable strings, missing optional values, and forty-row lists. Finding layout and boundary problems during prototype review is far cheaper than discovering them in production.

## Why keep worst-case content separate from `scenarios.json`

- `scenarios.json` holds clean, minimal datasets (usually 1–3 records) so reviewers can verify acceptance rules (`AC-*`) without visual noise.
- `worst-case.json` supplies a dedicated stress dataset that mirrors `scenarios.json`'s `data` shape. When `"worst_case": "worst-case.json"` is set in `manifest.json`, the review bar adds a **演示数据 / 最坏情况** toggle so reviewers can stress-test the current screen in place without resetting their role, page, or theme.

## When to include `worst-case.json`

Include it whenever any page renders dynamic or user-generated data: lists, tables, member directories, detail cards, timelines, prefilled forms, or confirmation dialogs. Skip it only when the prototype has no dynamic user records at all.

## File format

Declare `"worst_case": "worst-case.json"` in `manifest.json`. The file is a JSON object:

```json
{
  "note": "超长名称、两行标题与说明、无空格长邮箱/编号、单字与缺省字段、以及 40 条列表数据",
  "data": {
    "total": 1284,
    "members": [ ... ]
  }
}
```

- `data` must match the keys and record structure expected by `pages/*.js` and `rules.js`.
- Every `status` field inside `data` must still be one of `manifest.states` (`check.py` enforces `C2` on `worst-case.json`).
- `note` is optional; when present, the runtime displays it in a review-only banner above the page whenever **最坏情况** is active.

## The 6 Worst-Case Content Dimensions

Design the first 5–8 rows (or primary detail object) to hit every applicable stress dimension, then scale lists to 40 rows:

1. **Overly long names & two-line titles/subtitles**
   - Multi-part or long CJK/Western names (16–30+ characters, e.g. `亚历山大·维希涅夫斯卡·科瓦尔奇克`) and role/department subtitles that wrap to two or more lines.
   - Verify line-height, vertical alignment (`vertical-align: top`), and badge/action alignment when a row grows taller than a single line.
2. **Unbreakable long strings (no spaces)**
   - Long hyphenated email addresses (`bartholomew.fitzgerald@northwind-industries-holdings.example.com`), URLs, or asset/order IDs (`ASSET-NORTHWIND-2026-INFRA-9948102-REV4`).
   - Verify `.p-table td` wraps (`overflow-wrap: anywhere`) instead of blowing out table width or squishing adjacent status tags and buttons (keep `.p-tag`, `.p-status`, `.p-btn` at `white-space: nowrap`).
3. **Ultra-short (1-char) & missing/empty optional fields**
   - A 1-character name (`"乔"` / `"笔"`) alongside empty (`""`) or `null` optional fields (e.g. title, subtitle, holder, note).
   - Render missing optional display fields as `"—"` (never `"null"` or `"undefined"`), and check that compact rows remain readable and aligned.
4. **Long status/metadata strings & extreme numbers/counts**
   - Long explanatory status/deadline messages next to short tags (e.g. `邀请已于12天前过期。` vs. `积极的`), large totals (`显示 40 条，共 1284 条`), or high-digit amounts/durations.
   - Check that labels do not clip or wrap awkwardly inside narrow pills.
5. **High row volume & scroll pressure (40 rows)**
   - Populate primary lists and tables with **40 rows** (and a realistic total count when applicable) rather than 2–3 tidy items.
   - Use `.p-table-wrap.p-scroll` (sticky table header + bounded scroll area) and `.p-table-foot` (`显示 40 条，共 1284 条`) so reviewers immediately see scrolling behavior and whether search, filtering, or pagination rules are missing from the PRD.
6. **Interactive stress on worst-case records**
   - Trigger actions, confirmation dialogs (`c.confirm` / `c.dialog`), prefilled edit forms, and `c.flash` feedback on the worst-case rows (especially long names and empty fields).
   - Confirm `.p-dialog > div` scrolls cleanly when content is tall and wraps long titles/changes without horizontal overflow.

## Stay honest: surface gaps instead of inventing rules

Worst-case testing often exposes missing product decisions:

- No maximum character length or truncation policy (ellipsis vs. multi-line wrap).
- No pagination, page-size, or search/filter rule for 40+ or 1,000+ rows.
- No empty-value placeholder convention (`—` vs. blank vs. hidden row).

**Never invent business rules to hide layout stress.** Keep any unconfirmed truncation, page size, or placeholder as a proposal (`data-proposal`) or record the gap as an open question/review point in `trace.md` (and `Q-*` if in the source).

## Self-check in the browser

After running `build.py` and `check.py`, open `prototype.html` and for every page that renders dynamic data:

1. Switch the review bar toggle from **演示数据** to **最坏情况**.
2. Inspect wrapping, alignment, scroll area, and sticky headers; verify no text overlaps, clips, or forces buttons/tags to wrap vertically.
3. Click at least one primary action or dialog on a worst-case row (with a long name or missing field) to verify interactive states and flash messages hold up.
