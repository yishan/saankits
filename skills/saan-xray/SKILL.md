---
name: saan-xray
description: "Inspect an existing application, repository or UI snapshot to explain current behavior. Trace a disputed rule, brief a new owner or extract an As-Is module specification before a change. Prefer saan-inquiry for deciding what problem to solve, saan-discovery for field practice and saan-prd-writing for target requirements. Triggers on: understand this system, onboard to a project, legacy system, reverse-engineer, as-is spec, current-state analysis, walk through the app, explain this codebase in business terms, 系统摸底, 存量系统梳理, 现状梳理, 核实现有逻辑, 代码逆向业务说明, 项目全景简报, 现状规格提取, 接手项目, 老系统."
metadata:
  author: Yishan
  version: "0.3.0"
---

# Saan X-Ray

Help the user quickly understand what an existing system or project actually does today—who uses it, how its modules and journeys fit together, what business objects and states it manages, and what remains unseen—before drilling into detailed As-Is module specifications. Follow the requested output language, otherwise the language of the request.

## Start with scope, evidence sources, and safety mode

Start with the user's question and any earlier findings. Check accessible sources before asking the user to describe the system:

- **Live system (browser or Computer Use):** URL or window, current account/role, and environment (production, staging, local).
- **Static visuals:** Screenshots, screen recordings, or existing prototypes.
- **Codebase or API:** Routes, views/pages, domain models, state enums, permissions, background jobs, and API schemas.

If the target is clear, begin read-only. For broad onboarding, state a reasonable starting scope and follow a representative journey. Ask one focused question only when the answer changes the target or safe scope, e.g. which of two installations is being replaced. If nothing inspectable is available, request the smallest useful input (a redacted screen, route or file) and say what it would let you check. Never invent a tour or ask for credentials.

When operating a live system through a browser or Computer Use tool, enforce an explicit **Safety Mode**:

1. **`Observe-only` (default):** Use read-only navigation, lists, filters and details. Inspect forms only if opening and closing them is safe. Skip actions that might create a draft, autosave, acknowledge a task, submit, approve, delete, pay, send or otherwise change state. Use source or existing records instead. Apply the same boundary to APIs and scripts.
2. **`Sandbox / Test-walk`:** Require both a confirmed isolated test environment and explicit permission for the intended test. A test account alone is insufficient. Use clearly prefixed test records (e.g., `XRAY-TEST-*`) for authorized validation and transitions. Stop before any real payment, external notification or destructive action.

Read [Exploration playbook](references/exploration-playbook.md) when planning a UI walk, codebase pass, or hybrid cross-check.

## Match the answer to the scope

**A specific question about current behavior:** answer it directly. Trace one business object from the visible cue to the condition and resulting record. Look for another way to reach the same state or an exception that would change the answer. Lead with what the user can conclude, cite the decisive evidence and identify the smallest remaining check. Skip the full templates for a short answer.

**An overview or specification:** use the two passes below. Go straight to Pass 2 with a short context header for a requested screen, flow or module breakdown. Treat the budgets as guides. If only one path is visible, leave the rest open.

| Pass | Default scope & budget | Read |
|---|---|---|
| **Pass 1: System Overview Briefing** *(default first output)* | Concise product-language briefing: 1-paragraph identity, ≤4 role groups, ≤6 top-level modules (`Module → Function`), 2–4 core user journeys, ≤5 core business objects with lifecycles, UI/code discrepancies, and blind spots | [Briefing and As-Is templates](references/briefing-and-asis-templates.md) |
| **Pass 2: As-Is Module Deep Dive** *(when requested or scoped to one feature)* | Screen regions, field inventory (type, required, default/source, validation), explicit state transition table (`current state × trigger/actor/condition → target state`), permissions, and open questions aligned with `saan-prd-writing` | [Briefing and As-Is templates](references/briefing-and-asis-templates.md), [Exploration playbook](references/exploration-playbook.md) |

**A guided walk or follow-up:** at a useful stopping point, show the finding that changes the next step. If there is a real choice of direction, recommend a path with a reason and let the user steer. Continue independent read-only checks within scope. On new evidence, update only affected claims and name the uncertainty that remains. Do not restart the overview.

## Translate implementation into business behavior

Whether reading UI or code, express findings in **user, business, and domain terms** rather than framework mechanics:

- **Organize by `Module → Function`, not directory trees.** Group routes, components, and controllers into the business capabilities users recognize. Keep file paths or route URLs as compact evidence citations rather than section headings.
- **Trace end-to-end journeys.** Connect the trigger, actor, sequence of screens/actions, and resulting record or state change across modules. For lists, forms, and async calls, explicitly inspect and record empty states, load/submission failures, unauthorized/disabled states, and failure rollback/preservation (`SEM-1`); flag Happy-Path-only implementations as gaps.
- **Extract explicit state lifecycles.** Identify each core business object's confirmed states (marking initial and terminal states) and observed transitions (`current state × trigger/actor/condition → target state`), including which actions are hidden or disabled in each state.
- **Separate measurable baselines and AI boundaries.** Distinguish observed numeric limits/thresholds (timeouts, rates, counts) from unquantified claims (`SEM-2`). When reverse-engineering AI or automated features (`SEM-4`), explicitly document which steps run deterministic code rules, which call models, and what fallback or human takeover executes on low confidence or error.
- **Surface UI vs. code discrepancies.** When combining live UI/screenshots with code, explicitly flag:
  - **Hidden or gated capabilities:** Routes, fields, or actions present in code but absent or disabled in the UI (e.g., behind feature flags, role checks, or unlinked pages).
  - **Dead or stubbed UI:** Buttons, filters, or tabs visible in the interface that call no backend logic or hardcode mock responses.
  - **Terminology drift:** Where UI labels, API field names, and database enums use different names for the same concept (record the mapping so downstream PRDs stay unambiguous).

## Keep evidence status explicit

Never invent business rules, validation order, background timers, or permission boundaries to make the system look complete. Tag nontrivial claims with their evidence basis:

- **`[Observed-UI]`:** Directly seen on a live screen, DOM, captured page, response during a walk or screenshot. Cite the source and distinguish snapshots from live observations. A displayed option proves visibility in that view only.
- **`[Observed-Code]`:** Verified in an implementation, binding, validator or test (cite `path:line` or symbol). State what the inspected code checks or writes. Comments describe intent. A code path alone cannot establish deployment, execution or a specific transaction's outcome.
- **`[Inferred]`:** Deduced from partial clues—such as status values in a filter dropdown that were never triggered, or a field name suggesting a rule—requiring confirmation.
- **`[Unobserved]`:** Outside the current account's permissions, hidden in an unvisited service, or dependent on offline/human processes.

Keep runtime records and stakeholder accounts attributed in plain language with environment, role, version and case where known. Do not relabel either as direct UI or code observations. Check record identity before joining sources. Without a matching identifier, describe what the sample shows and leave the specific case unmatched. For apparent conflicts, preserve both accounts and explain what observation would distinguish them.

## Connect cleanly to downstream skills

For a project handoff, keep the requested or existing location, ensuring saved filename `<slug>` values match `^[a-z0-9][a-z0-9-]*$` (`SEC-2`: no `..`, slashes, spaces, or HTML special characters). Default to `00-xray/` for files in a new shared workspace. Give new baselines or discrepancies `X-NN` IDs and cite original `S-NN` locators. Check project records and append new `Q-NN` above the highest number, including closed items. Flag ID collisions. Attach a responsible role or verification/decision gate (`Q-NN`) to every `待确认 / TBD / 暂定` item before formal review handoff (`SEM-5`). Preserve confirmed wording verbatim alongside differing observed labels. An observation alone does not change a decision. No `.saan/` index is required.

When a next step would help, select one that fits the user's goal. Carry forward existing source and question IDs (including `Q-NN` or `OQ-*`), the supported finding, the unresolved part and what would settle it. Keep inspectable implementation gaps here. Route only questions about real practice or intent to people.

- **To plan a redesign, v2, or scoped feature change (`saan-prd-writing`):** Hand off the As-Is module breakdown, object state lifecycle, terminology mapping, and `[Inferred]` / `[Unobserved]` open decisions as the baseline for a `change` or `specification` document.
- **To visualize architecture, swimlanes, data models, or state machines (`saan-diagram` / `saan-mermaid`):** Turn the module map, cross-role flow, entity relationships, or state lifecycle into a diagram spec or Mermaid chart. Keep `[Inferred]` paths distinct from confirmed flows.
- **To resolve business blind spots (`saan-discovery`):** Convert `[Inferred]` and `[Unobserved]` items (e.g., unknown policy thresholds, offline approvals, unvisited roles) into targeted stakeholder questions.
- **To build an interactive review baseline (`saan-prototype`):** Use the extracted screens, role switches, and state transitions to build an offline review prototype.

Peer skills are optional integrations, not required dependencies; `saan-xray` completes its briefing and As-Is specifications independently.
