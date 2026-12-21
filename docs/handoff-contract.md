# Saan Kits Handoff Contract (v1)

**English** | [简体中文](handoff-contract.zh-CN.md)

> This document defines the **file layout, traceability IDs, lineage index, and change-sync conventions** for combining `saankits` skills inside a single project directory.
> It works both for **standalone CLI/Agent users** (Layer 1: file & ID conventions, zero extra tooling) and for **host applications** such as Saan PM Workbench (Layer 2: optional `.saan/` machine index). It never breaks standalone installation or single-skill usage.

---

## 1. Design Principles

1. **File-first (Local files as the single source of truth)**
   All substantive work lives in human-readable files (`.md` / `.yaml` / `.mmd` / `.html`). Files under `.saan/` are optional machine-readable indexes for fingerprints, lineage, and decision logs; deleting `.saan/` loses no business content and can be rebuilt by scanning the directory.
2. **Two-layer progressive adoption (Zero breakage for standalone skills)**
   - **Layer 1 (Standalone-friendly)**: Directory layout, traceability IDs (`S-NN` / `Q-NN` / `FR-*` / `AC-NN`), and content invariants apply immediately even if you only run individual skills manually in Claude Code, Codex, or Antigravity—no `.saan/` files required.
   - **Layer 2 (Tooling / Workbench-managed)**: `.saan/manifest.json` and `.saan/decisions.json` are generated and maintained by a host workbench or pipeline runner to power stale detection, incremental sync, and one-click bundling.
3. **Three content invariants (from end-to-end validation)**
   - **Preserve open questions**: Upstream `Q-xx` items keep their original IDs downstream; downstream steps must not invent values or silently drop them.
   - **Do not regress confirmed decisions**: Confirmed rules and wording (such as prototype `confirmed_text`) must not be reverted to draft status or overwritten.
   - **Do not fabricate**: Missing metrics, stacks, roles, or policies remain `Q-xx` rather than being filled in by the model.

---

## 2. Recommended Project Layout

Host tools create new projects with the layout below. When opening an **existing non-standard directory** (for example, a folder where skills were already run manually), tools scan by artifact signature and register actual relative paths in `.saan/manifest.json` without forcing file moves.

```text
<project-root>/
├── .saan/                     # (Optional, Layer 2) Tool-managed index & decision logs
│   ├── manifest.json          # Project metadata, artifact index, SHA-256 fingerprints, lineage
│   ├── decisions.json         # (Optional) Structured Q-xx resolutions recorded by workbench
│   └── runs/                  # (Optional) Per-run execution logs and pre-write backups
├── sources/                   # Raw source materials (S-01, S-02...: briefs, notes, screenshots)
├── 00-xray/                   # saan-xray: system briefing, module map, As-Is specs
├── 01-inquiry/                # saan-inquiry: problem framing, tentative judgments, review triggers
├── 02-discovery/              # saan-discovery: research drafts (D-xx), interview guides, gap lists
├── 03-prd/                    # saan-prd-writing: PRD / requirement specs / change specs
├── 04-diagrams/               # saan-diagram: *.yaml, *.svg, *.png, *.html, *.wb.json, *.result.json
├── 05-mermaid/                # saan-mermaid: *.mmd, controls.txt, review.md
├── 06-prototype/              # saan-prototype: prototype.html and prototype/ source folder
└── exports/                   # Generated offline review bundles and dev handoff packages
```

---

## 3. Cross-Artifact Traceability IDs

Use stable ASCII prefixes across artifacts so both humans and parsers can extract references unambiguously:

| Prefix | Meaning | Typical Producer | Regex | Carry-Over Rule |
|---|---|---|---|---|
| `S-NN` | Raw source material / evidence | User (`sources/`) | `\bS-\d{2,}\b` | Immutable ID, read-only citation across the chain |
| `X-NN` | As-Is system baseline / UI-code discrepancy | `saan-xray` | `\bX-\d{2,}\b` | Cited by discovery and change PRDs |
| `D-NN` | Discovery draft / secondary synthesis | `saan-discovery` | `\bD-\d{2,}\b` | PRDs verify rules back against original `S-NN` |
| `I-NN` | Derived inference (pending review) | `saan-discovery` | `\bI-\d{2,}\b` | Preserve derivation marker when promoted to PRD |
| `Q-NN` | Open question / conflict / gap | `discovery` / `prd` / reviews | `\bQ-\d{2,}\b` | **Globally unique, append-only**; reuse upstream IDs, append new IDs |
| `FR-[A-Z]?\d{2,}` | Functional requirement / business rule | `saan-prd-writing` | `\bFR-[A-Z]?\d{2,}\b` | Cited by diagrams, control lists, prototype rules & trace |
| `AC-NN` | Acceptance scenario | `saan-prd-writing` | `\bAC-\d{2,}\b` | Mapped 1-to-1 in prototype `scenarios.json` and `trace.md` |

### `Q-xx` Table Parsing Convention (Markdown)

Keep open-question tables in standard Markdown with `Q-NN` in the first column:

```markdown
| ID | Open Question / Conflict | Affected Sections & Rules | Needed Evidence or Decision | Owner / Status |
|---|---|---|---|---|
| Q-02 | Minimum lead time for new bookings... | FR-C08, FR-B04 | Clarify decision owner, then set value | Suggested: Review host; High; Conflict unresolved |
```

Parsers extract:
- **ID**: Column 1 matching `^Q-\d{2,}$`;
- **Summary**: Column 2 text;
- **Affected rules**: All `FR-*` / section references in Column 3;
- **Raw status**: Status keywords from the last column (e.g., unresolved / pending / conflict / confirmed / closed, or their Chinese equivalents).

---

## 4. `.saan/manifest.json` Schema (v1, Layer 2)

`.saan/manifest.json` tracks managed artifacts, SHA-256 content fingerprints, and upstream dependencies (`depends_on`) to drive **Stale detection** and **incremental sync**.

```json
{
  "schema_version": 1,
  "project": {
    "id": "room-booking",
    "title": "Meeting Room Booking & Rescheduling",
    "playbook": "greenfield",
    "language": "zh-CN",
    "created_at": "2026-11-05T10:00:00+08:00",
    "updated_at": "2026-11-05T15:30:00+08:00"
  },
  "artifacts": {
    "s-01": {
      "kind": "source",
      "source_id": "S-01",
      "path": "sources/brief.md",
      "sha256": "d6cbbce0...",
      "depends_on": []
    },
    "prd-main": {
      "kind": "prd",
      "skill": "saan-prd-writing",
      "skill_version": "1.0.0",
      "path": "03-prd/prd.md",
      "sha256": "3b0409b3...",
      "depends_on": [
        { "artifact_id": "s-01", "sha256": "d6cbbce0..." }
      ],
      "updated_at": "2026-11-05T12:00:00+08:00"
    },
    "diag-swim": {
      "kind": "diagram",
      "skill": "saan-diagram",
      "skill_version": "1.5.1",
      "path": "04-diagrams/room-booking-swim.yaml",
      "sha256": "42b137a4...",
      "outputs": {
        "svg": "04-diagrams/room-booking-swim.svg",
        "png": "04-diagrams/room-booking-swim.png",
        "html": "04-diagrams/room-booking-swim.html",
        "whiteboard_dsl": "04-diagrams/room-booking-swim.wb.json",
        "result_json": "04-diagrams/room-booking-swim.result.json"
      },
      "depends_on": [
        { "artifact_id": "prd-main", "sha256": "3b0409b3..." }
      ],
      "validation": {
        "status": "passed",
        "exit_code": 0
      },
      "updated_at": "2026-11-05T13:00:00+08:00"
    },
    "proto-main": {
      "kind": "prototype",
      "skill": "saan-prototype",
      "skill_version": "1.0.0",
      "path": "06-prototype/prototype/manifest.json",
      "sha256": "9a18e4c1...",
      "outputs": {
        "html": "06-prototype/prototype.html",
        "trace": "06-prototype/prototype/trace.md",
        "scenarios": "06-prototype/prototype/scenarios.json"
      },
      "depends_on": [
        { "artifact_id": "prd-main", "sha256": "3b0409b3..." }
      ],
      "validation": {
        "status": "passed",
        "exit_code": 0
      },
      "updated_at": "2026-11-05T15:30:00+08:00"
    }
  }
}
```

### Field Definitions

- `project.playbook`: `greenfield` | `legacy-change` | `quick-change` | `ad-hoc`.
- `artifacts.<id>.kind`: `source` | `xray` | `inquiry` | `discovery` | `prd` | `diagram` | `mermaid` | `prototype`.
- `depends_on`: Upstream `artifact_id` values and the `sha256` snapshots consumed when the downstream artifact was last generated or synced.

### Stale Detection Rules

1. If any upstream dependency `A` of artifact `B` has `A.current_sha256 != B.depends_on[A].sha256`, mark `B` as **`stale`**.
2. If an upstream dependency `A` is missing or unreadable, mark `B` as **`broken_dep`**.
3. After incremental sync updates `B` and the user approves the write, refresh `B.sha256` and update `B.depends_on[A].sha256` to `A.current_sha256`, clearing `stale`.

---

## 5. Open-Question Resolution Protocol (`.saan/decisions.json`, Layer 2)

Resolving a `Q-xx` item in a workbench uses a **two-step commit** to keep local Markdown files authoritative:

1. **Record the structured decision** in `.saan/decisions.json`:

```json
{
  "schema_version": 1,
  "decisions": [
    {
      "id": "Q-02",
      "status": "resolved",
      "resolution": "Minimum lead time for new bookings is 2 hours; past slots cannot be booked.",
      "decided_by": "Admin Lead + Business Rep (Review Meeting)",
      "decided_at": "2026-11-06T14:20:00+08:00",
      "affected_rules": ["FR-C08", "FR-B04"],
      "applied_to": ["prd-main"],
      "pending_sync": ["diag-swim", "mmd-state", "proto-main"]
    }
  ]
}
```

2. **Apply to source document & propagate Stale**:
   - Invoke `saan-prd-writing` in targeted-revision mode to update the affected rules (`FR-C08`, `FR-B04`) and Appendix B in `03-prd/prd.md`, presenting a Diff for approval;
   - Writing `prd.md` changes its `sha256`, automatically marking dependent diagrams and prototypes as `stale`;
   - Triggering downstream sync feeds only the **change delta** (resolved `Q-02` + `prd.md` Diff) to downstream skills for targeted updates rather than full rewrites.

---

## 6. Per-Skill Input / Output & Validation Contract

| Skill | Typical Upstream Inputs | Primary Artifact (`path`) | Auxiliary Outputs (`outputs`) | Machine Validation Signal |
|---|---|---|---|---|
| `saan-xray` | Codebase / live app / screenshots | `00-xray/*.md` | Module map / As-Is spec | Manual review |
| `saan-inquiry` | Ambiguous problem / `sources/` | `01-inquiry/*.md` | — | Manual review |
| `saan-discovery` | `sources/` / `00-xray/` | `02-discovery/*.md` | Interview guide / gap list | Parse `D-xx` / `I-xx` / `Q-xx` |
| `saan-prd-writing` | `sources/` / `02-discovery/` / `00-xray/` | `03-prd/*.md` | — | Parse `FR-xx` / `AC-xx` / `Q-xx` |
| `saan-diagram` | `03-prd/*.md` | `04-diagrams/<slug>.yaml` | `.svg` / `.png` / `.html` / `.wb.json` / `.result.json` | `<slug>.result.json` `exit_code` (`0` pass, `1` layout error, `2` unconfirmed business finding) & `findings` |
| `saan-mermaid` | `03-prd/*.md` / `<slug>.yaml` | `05-mermaid/<slug>.mmd` | `controls.txt` / `review.md` | `check_mermaid.py` exit code & control-point findings |
| `saan-prototype` | `03-prd/*.md` | `06-prototype/prototype/manifest.json` | `prototype.html` / `trace.md` / `scenarios.json` / `worst-case.json` | `check.py` exit code (`0` clean, `1` must fix, `2` business finding) |

> **Important**: When `saan-diagram` or `saan-prototype` exits with code `2` (business finding / unconfirmed finding), host tools must surface it for PM judgment (e.g., promote to a new `Q-xx`) and **never** instruct an agent to alter upstream PRDs or confirmed wording just to make checks pass.

---

## 7. Export Bundles (Layer 2)

1. **Offline Review Bundle (`exports/review-bundle-<date>.html` or `.zip`)**
   - Self-contained, zero external network dependencies: project overview, rendered PRD, inline SVG/Mermaid diagrams, interactive prototype (sandboxed iframe), and open `Q-xx` review list. Includes `.wb.json` when available.
2. **Dev Handoff Package (`exports/dev-handoff-<date>/`)**
   - Contains `HANDOFF.md` (locked `FR-xx`, `AC-xx`, remaining `Q-xx` risks/blockers), latest PRD, state diagrams/controls, and prototype `trace.md` + `rules.js` ready as context for engineers or coding agents.

## 8. Shared Security & Product Semantic Lint Rules

All Saan Kits skills share two lint layers:

- **Security & Input Layer (all `error`, blocking on hit):**
  - **`SEC-1` Color & Style Allowlist:** `saan-diagram` `fill`, `stroke`, `color` (`brand`/`system_color`) accept only `#rgb`/`#rrggbb` or predefined palette keys (`saan-mermaid` and `saan-prototype` theme colors accept `#rgb`/`#rrggbb`); quotes, angle brackets, semicolons, `url()`, and inline `style` are forbidden.
  - **`SEC-2` Filename & Slug Validation:** All spec filenames and output slugs must match `^[a-z0-9][a-z0-9-]*$`, forbidding `..`, slashes, spaces, and HTML special characters.
  - **`SEC-3` Mandatory Template Escaping:** All dynamic fields interpolated into SVG/HTML in `render.py` and `build.py` must pass through `html.escape(..., quote=True)`, and prototype page templates must escape dynamic values via `c.esc(...)`.
  - **`SEC-4` Dangerous Protocol & Script Blocking:** `saan-prototype` (and `saan-mermaid` `click` links) forbid `javascript:`/`vbscript:`/`data:text/html` protocols, inline raw-string event handlers (`on*=`, `eval`, `new Function`), and unwhitelisted external scripts.
- **Product Semantic Layer (structure/keyword scripts + Agent review):**
  - **`SEM-1` Exception & Empty-State Coverage (`error`):** PRDs and prototypes involving lists, forms, or async calls must explicitly cover key scenarios among empty state, load/processing failure, unauthorized access, and exception rollback—never Happy Path alone.
  - **`SEM-2` Quantified Acceptance Metrics (`error`):** Core requirements must attach at least one measurable metric (latency, accuracy, error rate, manual intervention rate, etc.); vague claims (`提升体验 / 更流畅 / 优化效率`) without numbers (or explicit `Q-xx` deferrals when baselines are absent) fail lint.
  - **`SEM-4` AI & Deterministic Boundary (`warn`):** Documents involving AI/automation must answer three questions: which steps use hard rules, which use the model, and who/what takes over on uncertainty or failure.
  - **`SEM-5` Open-Question Ledger (`warn`):** Any `待确认 / TBD / 暂定` in body text must attach an owner or decision gate (`Q-xx`), otherwise it warns that the artifact cannot enter formal review.
