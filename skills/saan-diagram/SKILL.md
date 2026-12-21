---
name: "saan-diagram"
description: "Create consistent business diagrams from descriptions, requirements, or whiteboard screenshots. Use for business architecture, process flows, role handoffs, data relationships, and milestones in English or Chinese. Render HTML/SVG/PNG; publish to a Feishu/Lark whiteboard when requested. Not for sequence diagrams, state machines, physical database schemas, or task-level Gantt charts. Triggers on: business diagram, architecture diagram, process flow, flowchart, swimlane, role handoff, data flow diagram, entity relationship, org chart, fishbone, quadrant, milestone timeline, whiteboard screenshot, Feishu or Lark whiteboard, 画个图, 业务架构图, 系统架构图, 流程图, 泳道图, 数据流图, 实体关系图, 组织架构图, 鱼骨图, 四象限, 里程碑图, 飞书画板."
metadata:
  author: "Yishan"
  version: "1.8.0"
---

# Saan Diagram

Turn business information into diagrams with a consistent visual language. Write a YAML spec using stages, lanes, and rows. `scripts/render.py` owns coordinates, routing, colors, typography, legends, and validation. Standardize the rules, not the business solution.

## Output language

**Follow the user's explicitly requested output language. Otherwise, use the language of the user's request.** The language of this file, a template, or a source document must not override that choice.

- Use the selected language for titles, labels, edge captions, explanatory notes, and the delivery response. Preserve proper names, identifiers, and any original wording the user asks to retain.
- Set `language: en` for English or `language: zh-CN` for Chinese in the spec. `--language en|zh-CN` overrides the spec. Omission retains the renderer's Chinese default for existing specs; do not rely on that default when creating an English diagram.
- Quote YAML labels such as `"Yes"`, `"No"`, `"On"`, and `"Off"` so they remain strings, not booleans.
- The renderer localizes its own legends and generated annotations. It does **not** translate user-provided spec content. Adapt template text to the requested language and keep IDs and references consistent. Stable IDs help avoid breaking edges when labels change.
- English examples are in `assets/en/`. Most other templates and detailed guides are in Chinese; read only the relevant guide and explain findings in the user's language. Some CLI diagnostics remain in Chinese; that does not require a Chinese deliverable.
- English and Chinese are the currently implemented caption locales. Do not claim another locale is supported or silently substitute it; explain the limitation if a different language is requested.

## Choose a diagram

When a user requests a diagram, proceed. For an explanation-only request, use this skill only if a diagram materially helps communicate relationships.

Start with one question: does the diagram explain **what exists** or **how work runs**? Architecture nodes are capabilities; flow nodes are business actions. Do not mix them in one diagram. Swimlanes are a flow option, not a separate diagram decision.

| What the user needs | Diagram | Variant | `--init` | `--guide` |
|---|---|---|---|---|
| What exists | Architecture | By lifecycle stage, with connected systems | `arch` | `stages` |
| What exists | Architecture | By platform layer, with integrations | `layers` | `layers` |
| How work runs | Flow | One process with decisions and returns | `flow` | `stages` |
| How work runs | Flow | Handoffs between roles | `swim` | `stages` |
| How work runs | Flow | End-to-end overview across systems | `overview` | `stages` |
| How work runs | Flow | Documents and controls | `audit` | `profile`, `verify` |
| How work runs | Flow | Value-adding versus other steps | `opportunity` | `profile` |
| Different approaches across common stages | Path comparison | | `paths` | `stages` |
| Activity inputs, controls, outputs, and mechanisms | IDEF0 | | `idef0` | `idef0` |
| Data sources, processing, and storage | Data flow | | `dfd` | `profile` |
| Entities, relationships, and cardinality | Entity relationship | | `er` | `er` |
| Reporting lines and declared access scopes | Organization and data isolation | | `org` | `org` |
| Causes behind an outcome | Fishbone | | `fishbone` | `fishbone` |
| Priorities across two dimensions | Quadrant | | `quadrant` | `quadrant` |
| Milestones and schedule variance | Timeline | | `timeline` | `timeline` |

Choose the flow variant by purpose. An overview shows the forward path only. Approval and audit flows must keep decisions and returns, because removing them hides control risk.

For sequence diagrams, state machines, physical database schemas, or task-level Gantt charts, use `saan-mermaid` if it is available, or another suitable tool such as a database modeler. For mixed needs, decide what exists versus how work runs first, then choose the axis: stages or layers, step order, roles, or systems. Do not add swimlanes, alternate paths, or highlighted capabilities when the source does not call for them.

## Establish necessary context

Infer the diagram type from the request and source. Unless specified, use horizontal orientation, the default blue brand color, a borderless title bar, and HTML + PNG delivery. Ask only when missing information changes business meaning, the delivery target, or the scope of an external write. Reuse existing authorization and preferences.

- Do not invent core functions, controls, completion states, role permissions, or other missing business facts. Do not split a single atomic outcome (such as updating status and writing its audit record in the same action) into sequential steps, or add a retry loop back to an input step when the source only says the request is rejected.
- When the source does not specify the order of multiple validation checks, note in the spec comments and delivery response that the drawn sequence is for layout only, and list any open questions (including prerequisite ones) that affect the drawn checks. Keep parallel paths symmetric when the source rules are symmetric, and give repeated checks or outcomes across paths distinct IDs (and disambiguated labels when needed for downstream review).
- Only when whiteboard delivery is selected, run `python3 scripts/wb_publish.py --probe` and read `guides/feishu.md`. Local rendering does not require a Feishu probe.
- A supplied board target and append instruction authorize that write. Overwriting existing content requires explicit approval. Without an external target, deliver local files and clarify the destination if publishing is still needed.

## Project handoff

Keep requested or existing paths, ensuring every spec filename and output `<slug>` matches `^[a-z0-9][a-z0-9-]*$` (`SEC-2`: no `..`, slashes, spaces, or HTML special characters). Default to `04-diagrams/<slug>.yaml` for new shared projects. Use the supplied files directly, without peer skills or a `.saan/` index.

- Map stable node and edge IDs to relevant source, `FR-*` and `AC-NN` references in YAML comments. For JSON use accompanying notes. Account for upstream `Q-NN` by original ID, including prerequisites and omitted paths with reasons. Keep unknown branches out of the business graph. Whenever a note or comment mentions `待确认 / TBD / 暂定`, attach its responsible role or decision gate (`Q-NN`, `SEM-5`). Preserve confirmed wording verbatim. If it will not fit, reference the full wording in notes and distinguish any short caption.
- When drawing AI or automated workflows (`kind: ai` / `special`), keep the three boundaries explicit from the source (`SEM-4`): which steps run deterministic hard rules, which steps delegate to the model, and who/what takes over on uncertainty or failure; leave unconfirmed fallback paths as open `Q-NN` gaps instead of inventing branches.
- Match findings to existing questions first. For genuinely new gaps check the project ledger and append above the highest Q including closed rows. Flag collisions. Never edit the PRD or accept a finding just to clear lint.
- On an approved PRD change, compare the affected Q and diff with the current spec. Update only affected comments, nodes, edges and checks. Keep resolved IDs as history, remove stale pending notes and verify unrelated paths and confirmed labels survived. Regenerate requested outputs and inspect findings and artifact statuses even on failure.

## Workflow

Run commands from the installed skill root, or use absolute paths to its scripts and resources.

```bash
uv run scripts/render.py --init audit > pay.yaml
uv run scripts/render.py --guide verify
# Edit the spec content and set its output language before rendering.
uv run scripts/render.py pay.yaml --all
```

For an English starting point, copy a matching file from `assets/en/`, such as `approval-flow.yaml`, `platform-layers.yaml`, or `release-timeline.yaml`. These are examples, not business rules.

1. Extract stages, steps, modules, systems, edges, decisions, roles, and controls from the source. Read screenshot content explicitly.
2. Start with the nearest template and adapt its content and language.
3. Remove redundant decoration and repeated wording. Preserve business steps, branches, roles, and controls; never remove facts to fit the layout or pass validation.
4. Run `--all`. Fix layout errors using the reported guidance, then rerun. Handle business findings as described below.
5. Inspect the generated PNG with the available image tool for overlaps, text, and routing. If PNG generation fails, read the error in the result file (usually no browser found; set `SAAN_CHROME`), or agree on HTML/SVG delivery and inspect that output. Passing script checks is not visual acceptance.
6. Deliver the requested artifacts and their editable spec.

## Visual constraints

- Layers, stage/swimlane headers, and neutral zones default to a low-saturation multi-hue pastel palette (with matching thin borders and dark titles). Ordinary business nodes are elevated white cards with subtle borders and shadows; mainline `hub` nodes use cool slate. Internal and external systems both use light brand-tinted fills with dark text (distinguished by tint depth and border weight). Use no more than three core highlights by default; `core_limit` raises the limit when the user asks. Pale orange highlights one capability category, named by `special: {label: ...}` with `kind: special`.
- Layered architectures (`layout: layers`) wrap each layer's top-left title and blocks inside one unified pastel container, and omit cross-cutting side `rails` by default unless explicitly requested.
- Never shrink text to force a fit. Node labels have a 10-unit width budget; ordinary edge labels have 8 units. A CJK character counts as 1 unit and a typical Latin character as 0.5. These are width budgets, not English word limits. Keep English words intact; abbreviate only when meaning remains clear. Use the layout's measured fit checks and inspect the result.
- Connectors are orthogonal, do not cross nodes or share overlapping strokes, and retain a visible segment before the arrowhead.
- Align connected elements: put vertically connected nodes in the same `lane` and horizontally connected nodes in the same `row`, so an edge bends at most once. The renderer nudges slightly-off neighbors into line; auto-routed edges that still bend twice fail lint (G5).
- Keep shapes distinguishable from their background and ensure all page text has a contrast ratio > 4.51 (W3C WCAG AA 4.5:1) against its background: `CT1` / `CT2` check contrast on every diagram. Put white items on tinted zones instead of stacking similar grays.
- For overview flows: no internal role lanes by default, business actions as nodes, forward path only, borderless tinted zones (`kind: zone`), solid gray connectors (`connector_style: solid`). Approval and audit flows must keep decisions and returns.
- The default title bar is borderless and left-aligned (`titlebar: plain`, 18px) and does not consume a core highlight.
- Correct problematic routing or colors in source diagrams and identify substantive corrections in the delivery notes.

Read `--guide style` for detailed visual rules and `--guide lint` for rule-specific fixes.

## Validation and business findings

`--all` distinguishes two categories:

- **Layout errors:** adjust the spec until checks pass.
- **Business findings:** report the finding and its counterexample. Do not hide missing controls, bypasses, data sinks, overlapping access scopes, or conflicting duties by removing edges, moving actors, or inventing policies. Correct a misrepresented diagram from user clarification; if the user confirms the current process, record the finding in `accept` with its rule code, a matching phrase, and the user's explanation.

```yaml
accept:
  - code: P1
    match: Emergency approval
    note: Emergency payments have written authorization and a later review.
```

Use the actual finding text for `match`; keep it aligned if labels or language change. Confirming a finding does not mean its risk has been resolved.

For approval, audit, and swimlane flows, consider `verify`. `verify: {}` enables default checks, including disconnected business steps. Separation of duties uses node `actor` values or explicitly declared `column_semantics: roles`; stage columns do not imply roles. Verification checks declarations in the graph, not real system permissions. Read `--guide verify` when needed.

Renderer exit codes: `0` success, `1` layout errors, `2` unconfirmed business findings, `3` invalid spec or security/input block (`SEC-1` color/style allowlist: `fill`, `stroke`, `color`, `brand`, `system_color` accept only `#rgb`/`#rrggbb` or predefined palette keys and reject quotes, angle brackets, semicolons, `url()`, and inline `style`; `SEC-2` filename/slug check: spec and output slugs must match `^[a-z0-9][a-z0-9-]*$`), `4` failed or incomplete artifacts. All dynamic fields interpolated into SVG/HTML pass through `html.escape(..., quote=True)` (`SEC-3`). Read `exit_code`, `findings` and `artifacts` in `<slug>.result.json`. Layout errors can coexist with business findings. For a check without rendering use `--lint --result-json <slug>.result.json`. Report that as validation only.

## Delivery

- **HTML + PNG:** confirm both artifact statuses are `generated`. `--all` also creates `<slug>.wb.json`. Show the PNG and provide the spec location. Future edits belong in the spec; `--orient` and `--brand` change presentation.
- **Feishu/Lark:** use `scripts/wb_publish.py`; do not construct direct write commands. Read `--guide feishu` first. All boxed shapes (nodes, systems, layer frames, panels, stage headers, zones) must keep their text embedded inside the shape (`composite_shape.text`) rather than split into a box plus a floating `text_shape`; `render.py` and `wb_publish.py` enforce this automatically and record `embedded_shapes` / `standalone_texts` in the publish result JSON. Exit `20` means review the exported existing board and choose a write mode; a failed read is not an empty board. Exit `10` is a confirmation gate: relay it and use `--pass=--yes` only when requested by the gate and authorized by the user. Exit `21` means the write succeeded but readback failed: retry with `--verify-only`, not another write. Exit `0` still requires distinguishing conversion, readback-only, and write-plus-readback in the result JSON, then inspecting the exported image. Do not create a document when the user has not supplied a target. To keep existing boards, add one with `--resolve-doc <url> --new-board`. Feishu previews render asynchronously and can look incomplete: check `readback.nodes` before reporting a problem.
- **Both:** deliver the PNG first, then follow the authorized whiteboard workflow.

Before delivery: validation passes, the main process is understandable from its main nodes and solid edges, systems have connections, and assumptions and confirmed findings are disclosed in the selected language.

## Runtime boundaries

Install the entire skill directory, including `scripts/`, `guides/`, and `assets/`. Guides and templates are loaded on demand from their source files; do not load them all or reconstruct a missing renderer from memory.

**Only two prerequisites**, neither needs a virtual environment:

- **uv**: `render.py` declares its PyYAML dependency inline (PEP 723), so `uv run scripts/render.py …` prepares and caches the environment automatically. Without uv, run `pip install -r requirements.txt` and use `python3 scripts/render.py …`. `wb_publish.py` uses only the standard library; run it with `python3`.
- **No PyYAML at all?** Write the spec as `.json` (same fields as YAML) and run `python3 scripts/render.py spec.json --all` with the standard library only. `uv run scripts/render.py --init audit --json` prints a starter template as JSON. YAML specs, `--selftest`, and `--init --json` still need PyYAML and exit with code `3` and a fix when it is missing.
- **A local Chrome** (or Chromium / Edge / Brave): PNGs are screenshots from the system browser in headless mode; Playwright is not needed. If the browser is installed in a non-default location, set `SAAN_CHROME=<path to executable>`.

After installation or updates, run `uv run scripts/render.py --selftest`. Self-tests validate examples and rule triggers; they do not replace inspection of the current diagram or whiteboard readback.
