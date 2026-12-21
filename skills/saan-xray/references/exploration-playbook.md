# Exploration Playbook: Live UI, Codebase, and Hybrid X-Ray

Use this playbook to gather high-signal product and business facts without getting lost in framework noise or triggering unsafe actions in a live system.

---

## 1. Live System Exploration (Browser / Computer Use)

### 1.1 Establish the Safety Boundary First
Before clicking through any live application:
1. Check the URL, environment indicator, and logged-in identity.
2. Default to **`Observe-only`** unless the user explicitly states that the target is a disposable sandbox/test environment and authorizes **`Sandbox / Test-walk`**.

| Action type | `Observe-only` (Default) | `Sandbox / Test-walk` (Explicit Opt-in) |
|---|---|---|
| Top/side navigation, tabs, breadcrumbs | Allowed | Allowed |
| Search, filter dropdowns, sorting, pagination | Allowed | Allowed |
| Opening detail views, read-only drawers/modals | Allowed | Allowed |
| Opening "New / Edit" to inspect fields, then closing | Only if no creation, autosave or other effect | Within the authorized test scope |
| Submitting forms with empty/boundary values to read validation errors | **Blocked** | Allowed with `XRAY-TEST-*` data |
| Creating, editing, or transitioning test records | **Blocked** | Allowed on `XRAY-TEST-*` records only |
| Destructive, financial, or external actions (`Delete`, `Pay`, `Send email/SMS`, `Publish`) | **Blocked** | **Stop before the action** |

### 1.2 4-Step UI Walk Sequence
1. **Shell & Navigation Pass:**
   - Record the global layout: portal switcher, role badge, top/side navigation items, notification center, and settings entry.
   - Group navigation items into business modules (`Module → Function`).
2. **List & Filter Pass (High-Signal Shortcut):**
   - List pages reveal the domain model fast:
     - **Status tabs / filter dropdowns** show labels available to this role. Check the implementation for omitted or grouped states.
     - **Table columns** expose primary business attributes and identifiers.
     - **Row-level actions** show which controls are offered. Verify actual permission checks separately.
3. **Detail & Form Pass:**
   - Open 1–2 representative detail views to see status timelines, sub-tables (child entities), and audit logs.
   - Where safe, inspect form fields, required markers (`*`), default values, helper text and unit/format hints. Otherwise use a captured form or its source.
4. **Role & State Comparison (When Multiple Accounts or Sandbox Are Available):**
   - Compare what changes across roles (hidden menu items, disabled buttons, masked columns, data scope filters).
   - In `Sandbox / Test-walk` mode, walk one test record from creation to completion/cancellation and record the exact state transitions and validation messages.

---

## 2. Codebase & API Exploration

When reading a repository, avoid reading every file linearly. Follow a **top-down business extraction order**:

### 2.1 High-Signal Entry Points (Read First)
1. **Routes & Navigation Config:**
   - Frontend router (`routes.*`, `app/`, `pages/`, menu config) → maps directly to user-facing modules and screens.
   - Backend API router (`urls.py`, `routes/`, OpenAPI/GraphQL schema, controller annotations) → maps to actions and resources.
2. **Domain Models, Schemas & Enums:**
   - Database schemas, ORM models, Prisma/SQL migrations, TypeScript/Pydantic types, and status enums → reveals core business objects, relationships, and all possible states (including states rarely seen in the UI).
3. **State Transitions, Validators & Permission Guards:**
   - Service/use-case methods, state machine definitions, form validation schemas (`zod`, `yup`, backend validators), and RBAC/permission middleware → reveals the exact conditions, validation priorities, and rejection rules.
4. **Background Jobs & External Integrations:**
   - Cron jobs, queue workers, webhooks, and third-party clients → reveals invisible business rules (e.g., *"auto-release unconfirmed bookings after 15 minutes"*) that black-box UI exploration cannot see.

### 2.2 What to Ignore During Pass 1
- Build toolchains, CSS styling utilities, generic UI primitives (`Button`, `Modal`), boilerplate state plumbing, and third-party vendor bundles—unless they contain hardcoded business rules.

---

## 3. Hybrid Cross-Check (UI + Code Together)

When both a running system (or screenshots) and the codebase are available, cross-check them to find high-value insights:

1. **Map UI Terms to Code Identifiers:**
   - Record a compact glossary when names diverge (e.g., UI says *"Released / 已释放"*, API returns `EXPIRED`, DB column is `status = 4`).
2. **Spot Discrepancies Explicitly:**
   - **Code-only:** A route or rule lacks an entry in the inspected view. Check role, feature flag and version before inferring it is unused.
   - **UI-only (Stub/Mock/Broken):** A button, filter, or tab renders in the UI, but its handler is empty, mocked, or unconnected.
   - **Rule mismatch:** Normalize units before comparing boundaries. A four-hour inclusive limit matches ≤240 minutes. A guard rejecting exactly 240 minutes would disagree.
3. **Fill UI Blind Spots from Code:**
   - Cite the exact guard or write as `[Observed-Code]`. Keep the UI finding and any unobserved runtime effect separate.

## 4. Test the interpretation behind a question

Suppose someone asks whether “Released” means a guest checked out. The booking screen offers that label. Trace who or what can write the state, including alternate transitions such as a timeout. If both checkout and timeout set it, the label alone cannot distinguish them. The next useful check is the event for that booking, with its actor and trigger. A generic request for more screenshots would add little.

If the user wants to explore together, explain the choice in their terms. “To explain this booking, I’d check its event history first. To plan a migration, I’d map every release path. Which outcome do you need?” Skip this question when the goal is known. If the record is unavailable, give the supported answer and identify the missing evidence without performing a transition.
