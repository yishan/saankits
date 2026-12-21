# Saan X-Ray

**English** | [简体中文](README.zh-CN.md)

X-ray an existing live system (via browser or Computer Use), codebase, or UI screenshots to answer a specific question, produce a **System Overview Briefing** or extract **As-Is module specifications**. The [introduction](https://kits.yishan.app/xray/) includes English and Chinese.

Skill version: **0.3.0**.

## When to use it

Use `saan-xray` when you need to understand what an existing system or project actually does today:

- Onboarding to an unfamiliar codebase or legacy system without up-to-date product documentation.
- Walking through a running web or desktop application (via browser automation or Computer Use) to map its modules, roles, user journeys, and business objects.
- Cross-checking live UI behavior against source code to uncover hidden features, dead UI stubs, or terminology drift before writing a redesign or change PRD.

`saan-discovery` focuses on customer interviews, field research, and product-fit assessment. `saan-prd-writing` writes target To-Be specifications and feature changes. `saan-xray` establishes the **As-Is system baseline** in plain business language and hands off cleanly to both.

## Installation

Install just Saan X-Ray from Saan Kits:

```bash
npx skills add yishan/saankits --skill saan-xray
```

Installation is project-level by default. For manual installation, copy the complete `skills/saan-xray/` directory into your agent's skills directory. The skill itself is text-only and requires no external runtime or other skill; inspecting a live application or repository uses whatever browser, Computer Use, or file-reading tools your agent has available.

The canonical instruction entry point is English. Outputs follow the requested language, otherwise the language of the request.

## How to start

To verify a single claim, bring the question ID from your earlier work.

> Use saan-xray for Q-17 only. Does “Paid” prove the employee received the money? Compare this employee snapshot with the backend code. Give a short answer and name the next record to inspect.

Start by finding which operations can write the state. For a specific transaction, compare the event with the receipt record. With new material you can request just the change to Q-17.

Ask for a quick overview briefing from a codebase, live URL, or screenshots:

```text
Use saan-xray to inspect this repository and give me a System Overview Briefing in plain product language: what it does, roles, module map, core user journeys, business objects and states, and blind spots.
```

Walk a live system safely in read-only mode:

```text
Use saan-xray in Observe-only mode on our staging portal. Walk the main menus and list views without submitting or deleting anything, and summarize the modules, statuses, and key flows.
```

Drill into a specific module for a change PRD baseline:

```text
Now run Pass 2 of saan-xray on the Room Booking module: extract the screen fields, validation rules, state transition table, and UI-vs-code discrepancies so we can feed them into saan-prd-writing.
```

## What to expect

1. **Safety first on live systems:** Defaults to **`Observe-only`** (navigating menus, tabs, list filters, and read-only modals without clicking `Save`, `Submit`, `Delete`, `Approve`, `Pay`, or `Send`). Skips actions that may create a draft or autosave. **`Sandbox / Test-walk`** requires a confirmed isolated environment and explicit authorization for the specific test.
2. **Two-pass progressive delivery:**
   - **Pass 1 — System Overview Briefing (default):** A 5-minute product-level briefing covering System Identity, Roles & Portals (≤4), Module & Capability Map (`Module → Function`, ≤6), Top User Journeys (2–4), Core Business Objects & Lifecycles (≤5), UI vs. Code Discrepancies, and Blind Spots.
   - **Pass 2 — As-Is Module Deep Dive (on demand):** Field inventories, validation rules, centralized state transition tables (`current state × trigger/actor/condition → target state`), and open questions structured to drop directly into `saan-prd-writing`.
3. **Explicit evidence tags:** Keeps **`[Observed-UI]`**, **`[Observed-Code]`**, **`[Inferred]`**, and **`[Unobserved]`** distinct so guesses are never presented as confirmed product rules.

See the [exploration playbook](../../skills/saan-xray/references/exploration-playbook.md), [briefing and As-Is templates](../../skills/saan-xray/references/briefing-and-asis-templates.md), [design note](../plans/2026-11-11-saan-xray-design.zh-CN.md), and [validation record](validation.zh-CN.md).

## Package

```text
saan-xray/
  SKILL.md
  agents/openai.yaml
  references/
    exploration-playbook.md
    briefing-and-asis-templates.md
```

## Changes

### v0.3.0

Add shared filename slug (`SEC-2`) and product semantic inspection rules covering non-happy-path states (`SEM-1`), measurable baselines (`SEM-2`), AI/deterministic boundaries (`SEM-4`), and open-question attribution (`SEM-5`).

### v0.2.1

Link baseline findings to source IDs and preserve existing question IDs. Record observed labels separately from confirmed wording. [Handoff contract](../handoff-contract.md)

### v0.2.0

Single questions get a focused check. Follow-ups preserve question IDs and separate snapshots, implementation, runtime records and reported practice. [Research and multi-turn evaluation (Chinese)](../e2e/problem-to-interview.zh-CN.md)

### v0.1.1

- The skill description now ends with a `Triggers on:` list of English and Chinese request phrases, so agents pick the skill more reliably. Chinese keywords that were in parentheses moved into this list.

Back to [Saan Kits](../../README.md).
