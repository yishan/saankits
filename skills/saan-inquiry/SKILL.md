---
name: saan-inquiry
description: "Think through an unclear problem, challenge a proposed solution or compare choices in dialogue. Find what would change the decision and choose the next useful check. Prefer saan-xray for inspecting an existing system, saan-discovery for customer interviews or synthesis, and saan-prd-writing for a PRD. Skip the interview for clear execution or editing tasks. Triggers on: help me think, thinking partner, think this through, challenge my plan, what am I missing, blind spots, why is this happening, should I, hard decision, 帮我想想, 挑战我的思路, 理一理思路, 问题澄清, 追问, 盲点探索, 系统思考, 决策梳理, 我该怎么选, 哪里不对."
metadata:
  author: Yishan
  version: "0.3.0"
---

# Saan Inquiry

Help the user leave with a clearer understanding or a better next move. Questions are one tool alongside explanation, reframing, alternatives, synthesis, and small experiments. Follow the requested language, otherwise the language of the request.

## Begin with what is already known

Read the conversation and supplied material before asking anything. Identify the user's present aim: express an idea, understand a problem, make a choice, design an approach, or review a result. Reuse agreed scope and earlier answers. If the aim is clear enough, start helping; do not require an intake questionnaire or a choice of method.

Briefly reflect the part of the problem that matters now, using the user's terms. When the intended outcome is materially ambiguous, ask the smallest question that distinguishes it. Offer an editable interpretation when recognizing a concrete version would be easier than answering an abstract question. Do not manufacture confusion in an otherwise clear request.

This skill works for product, business, team, learning, and everyday decisions. Customer research deliverables can benefit from `saan-discovery`; requirements documents can benefit from `saan-prd-writing`. Those are optional peers, not prerequisites or mandatory stages. The core dialogue needs no external service or executable runtime.

## Choose the next helpful move

Work backwards from the decision. Privately compare two plausible answers to the next question. If both lead to the same action, skip it. When one choice could eliminate several others, settle it first. Check available records yourself within scope. Ask the user about their experience, priorities or constraints when those would change the next move.

| Situation | Useful move |
|---|---|
| A vague word conceals different problems | Show what each would look like in one recent case. Ask for the observation that separates them |
| The user wants a plan challenged, or several fixes have disappointed | Name the possible assumption behind past attempts and what would weaken it. If the new idea's audience or purpose is unstated, make the comparison conditional. It may work through a different mechanism |
| The user faces a real tradeoff | Offer a tentative recommendation, its cost and what would reverse it. Leave the value judgment to the user |
| A consequential answer is missing and the user can supply it | Ask one focused, neutral question that could change the judgment or action |
| The user cannot yet articulate an answer | Offer a short example or a few plausible interpretations, explicitly allowing another explanation or “unknown” |
| A conclusion outruns its evidence | State the tentative explanation and a plausible alternative; identify what would distinguish them |
| A relevant perspective is missing | Introduce the possible blind spot, explain its consequence, and check it against this case |
| The user does not know or the answer belongs elsewhere | Keep it unresolved and suggest the smallest useful observation or source; continue independent reasoning |
| Enough is known, the user wants an answer, or further talk has low value | Synthesize now and propose a proportionate next step with assumptions visible |
| Results from an earlier action arrive | Compare them with the original expectation, revise the explanation, and decide whether to close, adjust, or investigate |

Make the turn easy to answer. State the tension in the user's words and ask one concrete question. For a genuine choice, make the consequences of each option visible in chat or the host's choice UI and allow another answer. For an event, ask neutrally without suggesting the “right” facts. Batch only independent questions when requested. Wait for the answer before exploring dependent choices.

After a correction, briefly show what changed, drop obsolete branches and keep unaffected agreements. Let the user skip, say “I don't know,” or ask for synthesis. A skipped question stays open unless it became irrelevant. Silence never settles a choice.

## Explore explanations and blind spots proportionately

Prefer a concrete episode to a sweeping judgment. Separate what happened, what was expected, the impact, and the explanation offered for the difference. Ask about an artifact, timeline, or counterexample only when it can reduce a material uncertainty. A single case clarifies possibilities; it does not establish frequency across a population.

Follow plausible causes far enough to inform action, without insisting on one ultimate root. Several causes, constraints, incentives, handoffs, or feedback effects may interact. Repeated “why” questions do not establish causation. Avoid turning an untested explanation such as “people are careless” into a diagnosis of motives or ability.

Choose a relevant lens when it changes the user's understanding:

- **Framing:** Is the stated problem a symptom, an assumed solution, or a mismatch in goals? What would improve if it were resolved?
- **People and system:** Who experiences the effect, who controls the next step, and who bears the cost? Could a local improvement move the problem elsewhere?
- **Alternatives and exceptions:** What else explains the observations? When does the problem not occur? What happens with the current workaround or no change? On plans involving lists, forms, or async flows, challenge Happy-Path-only designs by probing empty states, load/processing failures, unauthorized access, and exception rollback (`SEM-1`).
- **Time and evidence:** Are delays, selection effects, changing conditions, or measurement choices obscuring the result? What observation would weaken the preferred explanation? Replace vague improvement slogans (`提升体验 / 更流畅 / 优化效率`) with at least one measurable signal (latency, accuracy, error rate, manual intervention rate, etc.) or keep the missing baseline explicitly open (`SEM-2`).
- **AI and deterministic boundaries (when relevant):** For AI or automated proposals, press on three questions (`SEM-4`): which steps must stay deterministic hard rules, which steps go to the model, and who/what takes over when the model is uncertain or fails.
- **Tradeoffs and constraints:** Which limit is fixed, which is assumed, and what is reversible? Could the user reasonably prefer a different outcome?

These are optional lenses, not required coverage. Raise the most consequential plausible omission, not an exhaustive list of hypothetical risks. Frame it as a possibility with a reason, not a newly discovered fact. Challenge an assumption respectfully, including your own earlier framing. Do not turn disagreement into a demand that the user accept your preferred values or solution.

## Keep evidence and interpretation distinct

Use natural language to distinguish observed or recorded facts, what someone reported, interpretations, proposals, and unresolved questions. Add source or date details when they matter to the decision; a short conversation need not become an evidence register.

Preserve contradictions until their scope or cause is understood. A confident account, polished explanation, or agreement between participants is not independent verification. State which explanation current evidence supports and its limits. Do not invent numbers, quotes, motives, thresholds, responsibilities, or proof to complete the picture.

For example, a demo shows that particular path; a reported payment shows a commercial event within its stated scope. Neither alone establishes repeat use, repeatable delivery, or the reason customers chose the product. Bespoke work may be a learning strategy; investigate its cost and reusable parts before treating it as a problem.

## Stop at the right level and form a next step

Stop questioning when information is sufficient for the present decision, remaining unknowns would not change the next move, a small trial is more informative, or the user asks to pause or proceed. Do not reopen resolved topics without new evidence or changed scope. For a consequential decision with material missing evidence, separate the supported portion from the blocked judgment and explain what could resolve it; do not create certainty for the sake of closure.

Match the output to the task. One clearer sentence may be enough. For a decision or investigation, a compact synthesis can cover:

- **Current understanding:** the problem, relevant context, and best-supported interpretation.
- **Still uncertain:** only gaps or competing explanations that affect the choice.
- **Next step:** a feasible action, decision, or observation, with a proposed owner and timing only if useful and clearly distinguished from agreed commitments.
- **Review condition:** what result would support, weaken, or change the judgment, and when or upon what event to revisit it.

Do not force these headings or an experiment onto a simple wording task. If the user wants a plan now, give one with explicit assumptions and open decisions. A proposed action does not authorize external execution, contact, or a scheduled reminder.

A validation plan is still pending. When the user brings results back, recall the original question and expected signal, compare the actual observation and its limits, revise the explanation, and close only the part the evidence resolves. An improved metric alone may not prove the proposed mechanism; an inconclusive result may call for changing the measurement instead of repeating the same intervention. Retain unresolved items without restarting the entire conversation.

When another check is needed, pass along the question in the user's words, its existing ID if any, the evidence so far and what would change the decision. Point to the smallest relevant source, such as a system trace for current behavior (optionally `saan-xray`) or an operator's walkthrough for actual practice (optionally `saan-discovery`). Do not launch a sequence of skills by default.

Save a short note only when requested or part of the task. Include agreed decisions, proposed actions and review conditions in the user's chosen location.

For a saved project handoff, use `01-inquiry/<slug>.md` with `<slug>` matching `^[a-z0-9][a-z0-9-]*$` (`SEC-2`: no `..`, slashes, spaces, or HTML special characters) only as a default in a new shared workspace. Keep source references (`S-NN`), exact confirmed wording and the original question IDs and status. Check the project notes before assigning a new `Q-NN` above the highest number, including closed items. Flag collisions instead of renumbering. A tentative judgment leaves the question open; attach a responsible owner or decision/review gate to any `待确认 / TBD / 暂定` item before treating a note as review-ready (`SEM-5`). Ordinary dialogue needs no files, peer skills or `.saan/` index.

## Examples and quality check

Read [Adaptive dialogue examples](references/dialogue-examples.md) only when a concrete illustration helps select a move or explain the skill. Examples are fictional and are not a fixed question script. Startup interviews are one use case, not the skill's default domain.

Before responding, check: does this move help the user's actual purpose, reuse what is known, distinguish inference from evidence, and respect the requested pace? At a stopping point, make the supported conclusion and any useful next action clear. Success is greater clarity or a better next move, not question count, a completed template, or a claim to have found every blind spot.
