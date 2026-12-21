# Business semantic review

The agent performs this review against the actual evidence. Use it while drafting, on an impacted portion of a revision, or for a read-only review. Apply each relevant check even if the Markdown checker has no issues. A short change can be reviewed in a few sentences.

## Establish the comparison

1. Read the user's scope, original sources and applicable decisions. Record their locations and precedence. Separate approved intent, current behavior, proposals, inference, examples and open choices. If raw evidence is missing, review internal consistency only and state which external claims remain unverified.
2. For each material action, reconstruct one concrete before-and-after case from the evidence. Pin the actor, object and ownership, selected records, current state, time, trigger and outcome. Identify what must change, what must stay unchanged, and which message is shown. Derive the expected outcome from the source before reading the proposed acceptance result.
3. Compare that same case across prose, fields, functional rules, UI, diagrams, ACs and Qs where present. Follow dependencies in both directions. In a revision include unchanged rules affected by the new condition. Read shared preconditions and unnumbered text even when an ID index is available.
4. Try a counterexample. Change one variable while holding the others fixed. Ask whether the source and draft now permit different outcomes. For an open choice, try both plausible answers and see whether a test or default silently selects one. Demonstration data alone does not establish policy.

## Five checks

| Check | Boundary probe | Control against false alarms |
|---|---|---|
| Quantity and scope | Try two eligible records, then one ineligible member. Compare selected, eligible, updated and reported counts. Test zero against “at most one” and “exactly one”. | Compare the same population, unit, time and success condition. A smaller sample, a page count or an explicitly conditional minimum can be valid. |
| Roles and data | Hold the action fixed and switch from own to another person's record, inside to outside the managed scope, or one role to another. Check visibility, response data and submission separately. | A person holding two roles can act in different capacities. Access to a list does not grant access to every field or action. |
| State and operations | Compare every occurrence of the eligibility condition against a named source. Try the adjacent state, equality at the boundary, and a change between opening and submission. Check allowed and rejected transitions. | Distinguish stored state, derived time condition, display label and proposed grouping. Do not convert an ambiguous boundary into an approved policy. |
| Failure and data effects | Compare validation failure, cancellation, processing failure, timeout and partial success separately. Track identity, values, reservations, side effects and audit records before and after. For any list, form or async call, verify explicit coverage of empty state, load/processing failure, unauthorized access and rollback/preservation (`SEM-1`), never Happy Path alone. | A rejected validation does not establish rollback after a write. Form contents and persisted records can have different outcomes. An unknown write result needs evidence. |
| Quantified targets and AI boundaries | Verify core requirements and objectives attach measurable indicators (latency, accuracy, error rate, manual intervention rate) rather than vague claims like `提升体验 / 更流畅 / 优化效率` (`SEM-2`). For AI/automation features, verify all three answers (`SEM-4`): which steps use deterministic hard rules, which use the model, and who/what takes over when the model is uncertain or fails. | When source material provides no numeric baseline, keep the metric explicitly registered under `Q-NN` instead of inventing numbers. |
| Open decisions and acceptance | Trace each material Q, assumption and disputed value to branches and acceptance expectations. Check whether a threshold, a disabled check, a default or a precise result would settle the question. Ensure every `待确认 / TBD / 暂定` mention in body text attaches an owner or decision node (`SEM-5`), otherwise flag that it cannot enter formal review. | A fixture that satisfies an unspecified condition can be valid. Flag a test only if it relies on an unsupported answer. Keep the original Q and preserve any resolved part. |

For every check compare **confirmed wording at the point of use**. Bind the literal to its event, control, role and outcome. Check punctuation, variables and units against the original. A correct copy elsewhere cannot compensate for an altered message here. A proposed label or a paraphrase in explanatory prose does not override confirmed UI text.

## Decide and respond

- **Must fix / 必须修改** when a concrete case contradicts an authoritative requirement or approved literal, or two active statements for the same case cannot both hold. Cite both locations, the case, divergent outcomes and the smallest supported correction. If the correct policy is disputed, identify the conflict without choosing a winner.
- **Business finding / 业务发现** when an open decision is being taken implicitly, or the outcome requires a business choice. Reuse the relevant Q, give the competing outcomes, the affected rules and the evidence or decision needed. Keep supported work moving. Missing authority alone does not prove a defect.
- **Advice / 建议** for an improvement that does not change the outcome, such as a useful direct AC reference. Omit harmless wording differences and adequately documented exclusions. Record unreviewable scope separately.

Before reporting, try to disprove each finding using an explicit exception, later approved decision, distinct actor, narrower scope or different failure stage. Cite the surviving evidence. If a lint issue describes the same cause, include its code once and explain any change in judgment. Leave the script's exit code intact.

For example, an AC2 signal can mean either “on error roll back the batch, see Q-02” or “processing errors are outside this success case, see Q-02”. With rollback undecided, keep the first as a business finding and dismiss the second with its reason. Conversely, if TXT1 reports a missing string and the approved instruction and actual control show a substitution, report one must-fix item. A missing string alone may reflect the scope of an excerpt.

For each material finding give the source and PRD locations (file and line, section or stable ID), concrete counterexample, impact, and correction or decision. State what was checked and what could not be checked. For a clean review, give the checked boundaries without inventing findings. Do not create a separate review file unless requested or part of the deliverable.

After authorized changes, reread the modified passage, replay the failing example and a neighboring valid case, and rerun relevant lint. Preserve unrelated IDs, decisions and history. Flag affected downstream artifacts without silently rewriting them. Review-only requests leave the original intact.

## Worked comparison

For the [archive brief](../examples/bulk-archive/input.zh-CN.md) and [draft](../examples/bulk-archive/prd.zh-CN.md), take two eligible requests by the current user. On confirmed success, FR-006 and AC-05 require both records to change. A draft allowing only one change conflicts with that evidence even if its references resolve. Now make one record ineligible. FR-003 leaves both untouched and requires the specified error message. A failure after processing begins belongs to Q-02. Neither of the first two examples decides that rollback policy.
