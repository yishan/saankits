# Saan Prototype

**English** | [简体中文](README.zh-CN.md)

[Introduction and live example](https://kits.yishan.app/prototype/)

Turn a requirements specification into an interactive prototype for review: one HTML file that opens in a browser with nothing to install or build. Reviewers switch roles and scenarios and see how the interface responds to success and failure. They can also see which wording is still a proposal and which questions are still open.

The prototype aligns interactions, states, and rules. It is not production front-end code and does not replace visual design.

## When to use it

| Use Saan Prototype | Use something else |
|---|---|
| Before a review, so people can click through pages, roles, and states | Writing the requirements themselves: [Saan PRD Writing](../saan-prd-writing/README.md) |
| Checking that confirmed rules make sense in the interface | Explaining business structure and processes: [Saan Diagram](../saan-diagram/README.md), [Saan Mermaid](../saan-mermaid/README.md) |
| Marking open questions where they affect the interface | Front-end projects, visual comps, mobile device frames: out of scope |

The preferred input is a specification like the ones `saan-prd-writing` produces, with numbered functions, interface descriptions, rules, acceptance scenarios, and open questions. That skill is an optional peer, not a prerequisite. A description or screenshots also work: the prototype then lists its assumptions first and marks unconfirmed labels as proposals.

## Installation

```bash
npx skills add yishan/saankits --skill saan-prototype
```

For manual installation, copy the complete `skills/saan-prototype/` directory into the target agent's skills directory.

## Dependencies

- Python 3 for `scripts/build.py` and `scripts/check.py`, standard library only.
- A browser to open the result. The prototype makes no network requests.

## How to use it

Give your agent the specification:

```text
Use saan-prototype to build a review prototype from prd.md. List the pages, roles, and scenarios first.
```

The agent proposes a scope (for example "4 pages, 2 roles, 9 scenarios") and then writes these files to your working directory:

| Output | Contents |
|---|---|
| `prototype.html` | One file with the runtime, theme, and pages inlined |
| `prototype/` | A copy of the specification, `manifest.json`, `rules.js`, `scenarios.json`, optional `worst-case.json`, and `pages/*.js`, which you can edit and rebuild |
| `prototype/trace.md` | How pages and scenarios map to source IDs, which open questions are not shown and why, and any layout/boundary questions surfaced by worst-case content |

Open `prototype.html`. The review bar at the top lets you:

- **Switch scenarios.** Each scenario maps to one or more acceptance IDs and carries its own initial data and current time, because rules such as "already started" depend on time. Switching resets the data and returns to demo data.
- **Switch roles.** See what each role can view and do on the same page.
- **Switch Demo data / Worst-case (`演示数据 / 最坏情况`).** When `worst-case.json` is configured, toggle in place between clean scenario data and stress-test data without changing your current page, role, or theme.
- **Switch themes.** `neutral`, `blue`, and `dark` are included.
- **Toggle annotations.** On by default. Proposed wording carries a badge. Each open question shows as a placeholder ("decided by Q-xx") that opens the original question. Confirmed rules show only their ID. Turn annotations off for a clean demo.

Only **confirmed** rules become logic. An open question is shown as a placeholder, never implemented as a guess.

## Worst-case content

When a page renders dynamic or user-generated data, `scenarios.json` stays small (1–3 tidy records) so acceptance rules are easy to verify, while `worst-case.json` (linked via `"worst_case"` in `manifest.json`) tests real-world layout stress before development:

1. **Overly long names & two-line titles/subtitles** — multi-part names and descriptions that wrap across lines.
2. **Unbreakable long strings** — long hyphenated emails, URLs, or asset IDs without spaces.
3. **Single-character & missing values** — 1-character labels alongside `""` or `null` optional fields (rendered as `—`).
4. **Long status explanations & large counts** — long status notes next to short tags, and high-digit totals (`显示 40 条，共 1284 条`).
5. **High row volume (40 rows)** — scroll pressure, sticky table headers, and missing pagination or search rules.
6. **Interactive stress** — triggering actions, dialogs, and flash messages on worst-case records.

Do not invent business rules (character limits, truncation rules, page sizes, or new states) to hide layout problems; record undecided boundaries in `trace.md` as open questions or proposals. See [worst-case content](../../skills/saan-prototype/references/worst-case-content.md).

## Design profiles

A design profile makes the prototype match an existing design system: its themes, its component names, and its wording rules. It changes how the prototype looks and reads. It does not add pages, steps, or rules.

A profile is a folder with two files:

| File | Contents | Read by |
|---|---|---|
| `design.json` | Name and version, themes (same keys as the bundled ones), components (name, the runtime component it maps to, when to use it), and wording rules (`forbid`, `button_forbid`) | The scripts and the agent |
| `guide.md` | Layout and interaction rules that cannot be written as fixed text, in prose | The agent only |

Name the folder in your request:

```text
Use saan-prototype to build a review prototype from prd.md, following the design profile in design/.
```

The agent copies the profile to `prototype/design/`, so the prototype still builds after it is moved. The theme menu shows only the profile's themes. If you have design-system documents but no profile, the agent can draft one, marked 草稿，待确认 (draft, awaiting confirmation). It uses the draft only after you confirm it. `skills/saan-prototype/assets/design-example/` is a fictional profile that shows the format. If you do not mention a design system, the agent uses a bundled theme and does not ask.

With a profile:

- The review bar has a **组件名** (component names) switch. It is off by default and works separately from annotations. Turn it on to see which design-system component each block stands for.
- `trace.md` gets a page-to-component table (页面—组件): each page, the components it uses, and which are only approximate (外观近似) because the profile has nothing that fits.
- When the profile and the specification disagree, the specification wins. Additions the profile asks for, such as a confirmation step the specification does not have, are marked as proposals, and every conflict is listed in `trace.md`.

Limits: the prototype looks close to the design system, not pixel-exact. Nothing checks the rules in `guide.md`; read the pages yourself. D2 and D4 are text scans of the code and can miss or misread a line.

## Checks

```bash
python3 skills/saan-prototype/scripts/build.py prototype/manifest.json -o prototype.html
python3 skills/saan-prototype/scripts/check.py prototype/manifest.json
```

`check.py` exits with 0 when clean, 1 when something must be fixed, and 2 when there are only business findings. Messages are in Chinese.

| Output | Codes | Meaning | What to do |
|---|---|---|---|
| Must fix (必须修改) | T1, T3 | An annotation ID is missing from the source or is the wrong kind | Fix the prototype |
| | T2 | An open question is neither shown nor listed as not covered (「不涉及」) in `trace.md` | Show it or give the reason |
| | S1, S3, S4 | A scenario cites an unknown acceptance ID or undeclared role, or repeats an ID | Fix the scenario |
| | C2 | Scenario data or `worst-case.json` uses a state outside the manifest | Prototypes cannot add states |
| | W1 | Confirmed wording does not appear verbatim | Fix the page |
| | W3 | A literal label or message in confirmed_text is marked as a proposal | Check the annotation and keep the wording |
| | B1, B2 | An external resource is requested, or a theme fails contrast | Fix the prototype or theme |
| | M1 | The manifest, a referenced file (including `worst-case.json`), or `design.json` is missing or has the wrong shape | Fix the files |
| | D1 | A component name is not in the design profile | Use a name from the profile |
| | D2 | Page or rule wording contains text the profile forbids, or a button label is a forbidden word | Change the wording |
| | D4 | A page or rule file writes a color value | Use the runtime classes or theme tokens |
| Business finding (业务发现) | C1, W2 | A declared state or confirmed wording is not in the source | Report it; do not edit just to pass |
| | T4, W4 | A previous question disappeared or reopened, or confirmed wording left the list | With `--previous`, verify changes against the decision |
| | D2 | The forbidden text is inside wording the source confirms | Report it; keep the confirmed wording as it is |
| Note (提示) | N1 | An acceptance scenario is not covered by any scenario | Explain in `trace.md` why it cannot be shown |
| | N2 | An annotation ID is only known at runtime and cannot be checked | Write it literally where possible |
| | N3 | `worst-case.json` has only short strings or too few rows | Add long/unbreakable strings and 20–40 rows |
| | D3 | A page file has more than one primary button | Check whether the buttons are in different branches |

Use the [source conventions](../../skills/saan-prototype/references/source-handling.md) for the final status column. Explicitly resolved rows remain in the source. Marking one with `data-open` triggers T3. W3 checks common literal forms only.

For a revision append `--previous old/prototype/manifest.json` to the check command when a complete earlier copy of the same prototype is available. The comparison reads both local sources and confirmation lists. Review changed meanings, dynamic wording and intentional replacements separately. Without the option, checks use only the current files.

IDs default to `Q-01`, `AC-01`, and `FR-B01` (the letters are optional). If your source uses another format, set `id_patterns` in the manifest. The D checks run only when the manifest names a design profile.

## Limitations

- The prototype is a review tool. Sample data is fictional, and only confirmed rules are simulated.
- The checker matches IDs and text. It does not judge whether the interaction is good, whether an action really goes through the rule functions, or in which scenario an annotation is visible.
- Without a specification, the source is the agent's own restatement, so the check only compares the agent's work with itself.
- Themes are checked for contrast only, not brand compliance.
- There has been no usability testing with real users. The reviewer during validation was the session that arranged the runs, not a blind reviewer.

## Development and validation

```bash
python3 skills/saan-prototype/scripts/check.py --selftest
python3 -m unittest discover -s tests/saan-prototype -v
```

Two cases, the room-booking PRD and a short description with no PRD, were each run twice in fresh contexts against review criteria written before generation. The [validation record (Chinese)](validation.zh-CN.md) lists the process, the issues found, and the fixes.

The design profile was run once in a fresh context with the room-booking PRD and the fictional example profile, against criteria written before generation. See the [design profile validation record (Chinese)](validation-design.zh-CN.md).

## Changes

### v0.5.0

Add blocking security lint (`SEC-1` theme color allowlist, `SEC-2` path/slug validation, `SEC-3` mandatory template escaping, `SEC-4` dangerous protocol/inline-event/external-script blocking) and semantic lint (`SEM-1`, `SEM-2`, `SEM-4`, `SEM-5`) across `build.py`, `check.py`, `design.py`, and `runtime.js`.

### v0.4.0

Keep resolved questions in the source without reopening them. Check whole question IDs and flag confirmed literals marked as proposals. Undecided boundaries stay pending without changing records. [Handoff contract](../handoff-contract.md)

### v0.3.0

- Added first-class **Worst-Case Content** support (`worst-case.json`, manifest `worst_case` field, and a `演示数据 / 最坏情况` segmented toggle in the review bar) so reviewers can stress-test dynamic UIs in place with overly long names, two-line titles, unbreakable strings, single-char/missing values, and 40-row lists.
- Added worst-case layout resilience CSS (`.p-table-wrap`, `.p-scroll` with sticky headers, `.p-table-foot`, word-wrapping in table cells/cards/dialogs, and `white-space: nowrap` on buttons and status pills).
- Added [worst-case content guide](../../skills/saan-prototype/references/worst-case-content.md), `C2`/`N3` checks for `worst-case.json` in `check.py`, and a 40-row stress dataset in the bundled device-borrowing example.

### v0.2.1

- The skill description now ends with a `Triggers on:` list of English and Chinese request phrases, so agents pick the skill more reliably. Chinese keywords that were in parentheses moved into this list.
