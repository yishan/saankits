# [Feature / Requirement] — Brief PRD

Status: Draft. Version: [version]. Date: [actual date]. Sources: [materials actually read, versions, dates, locations].

Writing guidance: use this form for quick alignment, pre-review discussion, or lightweight features. Replace prompts before delivery. Use the [change template](change.en.md) when full UI and business field tables are needed, or the [full template](specification.en.md) for a six-chapter specification.

## 1. Current state

[Who currently handles what work, in which scenario, and what concrete problem or pain point exists? Identify the affected roles, entry points, and business objects, plus adjacent items explicitly out of scope.]

## 2. Purpose

[What this change aims to achieve, with at least one measurable acceptance metric (latency, accuracy, error rate, manual intervention rate, etc.; avoid unquantified slogans like "improve experience" or "more seamless", and log missing baselines under `Q-NN`, `SEM-2`).]

## 3. Business design and rules

[Concisely describe the core workflow, role actions, and key interaction changes. When a business object has state transitions across operations, list all confirmed states (marking initial and terminal states) and define transitions (`current state × trigger/actor/condition → target state`) here first so rules reference them instead of forming an implicit state machine.]

| ID | Trigger / condition | Business rule and data / state result | Feedback / exception |
|---|---|---|---|
| FR-01 | [Who acts in which state and conditions] | [Validation, processing, referenced state transition or state preservation, data effects] | [Feedback, navigation, or rejection; mark unconfirmed copy as proposed] |

[For AI or model-driven automation, state which steps run deterministic hard rules, which steps delegate to the model, and who/what takes over on uncertainty or failure (`SEM-4`). Separate UI and business field tables are optional; add key field limits only where they affect rule evaluation.]

## 4. Edge cases and acceptance criteria

### Edge cases

[Explicitly cover applicable non-happy-path scenarios: empty state, load/processing failure, unauthorized rejection, cancellation/concurrency conflicts, and rollback or state preservation (`SEM-1`). Move unconfirmed boundaries to open decisions rather than inventing defaults.]

### Acceptance criteria

| ID | Rule IDs | Preconditions and action | Observable result |
|---|---|---|---|
| AC-01 | [FR-01] | [Confirmed conditions, data, action] | [Verifiable outcome derived from confirmed rules] |

## 5. Open decisions — optional

| ID | Question / conflict and source | Affected rules | Decision or evidence needed | Owner / status |
|---|---|---|---|---|
| Q-01 | [Specific gap or conflict] | [FR-01] | [Smallest decision needed] | [Actual owner, otherwise unassigned] / pending |

Keep resolved rows and original IDs. Every `TBD` / tentative item in body text must name an owner or decision gate (`SEM-5`). Omit this section only after verifying no gaps or inherited upstream questions remain.
