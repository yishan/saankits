# Empty, error, and pending states

| State | Markup | When |
|---|---|---|
| Empty | `<div class="p-empty">…</div>` | A list or area with no records |
| Error message | `c.flash(text, {kind: "error", rule: "FR-…"})` | A rule rejected an action |
| Success message | `c.flash(text, {proposal: "FR-…"})` | Unless the source fixes the wording, it is a proposal |
| Pending decision | `<p class="p-pending p-review-only" data-open="Q-…">…</p>` | The source leaves this behaviour open |

- Give every empty and error state that the source mentions a scenario that shows it. Never ship a Happy-Path-only prototype for lists, forms, or async actions (`SEM-1`): explicitly cover empty state, load/action failure, no-permission restriction, and rollback/state preservation (or mark unconfirmed failure/permission branches as pending `Q-NN` blocks).
- A pending block names the open question and where the decision lands. It never shows a guessed answer, and any `待确认 / TBD / 暂定` note must carry its `data-open="Q-…"` decision node or owner (`SEM-5`).
- For AI or automated steps (`SEM-4`), show which steps run deterministic hard rules, which come from the model, and what fallback/human takeover happens when the model is uncertain or fails.
