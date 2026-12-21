# PRD lint

Run from the skill directory. The checker reads UTF-8 Markdown and uses only the Python 3.9+ standard library. It writes diagnostics to stdout and leaves inputs untouched.

```bash
python3 scripts/check_prd.py examples/bulk-archive/prd.zh-CN.md
python3 scripts/check_prd.py /project/03-prd/prd.md --upstream /project/02-discovery/brief.md --confirmed /project/approved.json --json
python3 scripts/check_prd.py --selftest
```

- Repeat `--upstream` only for documents whose entire question register applies to this draft. It also supplies external definitions. An excerpt may need narrower input. Unrelated drafts can assign the same ID to different questions.
- `--confirmed` reads an object such as `{"confirmed_text":["已占用","已取消"]}`. A prototype manifest can supply the list if it reflects approved wording for this scope. Check its authority first. The script reads no other files named by the manifest.
- With `--json`, inspect `counts`, `definitions`, `upstream`, `confirmed_count` and all `issues`. Each issue includes its level, code, subject, message, fix and a 1-based line in the indicated source. Source `prd` denotes the current file. A missing literal has no line. Human diagnostics use Chinese. Explain findings in the requested language.
- `--review-index` implies JSON and adds `review_index` for the current draft. Each recognized ID has a group, first definition line and other mention lines (including expanded ranges). Navigate from a rule to its acceptance cases and questions or back from a question. Recheck unnumbered prose, actual source files and unsupported formats during [business semantic review](semantic-review.md). The index never changes severity or exit status.
- Exit 1 if errors exist, otherwise 2 for business findings, otherwise 0 including advice. Invalid inputs exit 3. An error can coexist with findings. A finding can remain open in a delivered draft. Record decisions in the PRD with attribution and scope. There is no automatic waiver or writeback.

## Rules and response

| Code | Level | Signal | Review action |
|---|---|---|---|
| ID1 | Must fix | Repeated definition of a rule, scenario, source or question | Check both lines. Retain one definition and correct the references. |
| ID2 | Must fix | Rule in an explicit acceptance link column has no recognized definition | Check the ID and any external baseline. |
| AC1 | Must fix | Recognized acceptance result cell is empty or a dash | Supply an observable result based on an approved rule. |
| Q1 | Must fix | An upstream question lacks a local row or recognized definition | Restore its original ID and decision history. Verify scope first. |
| SEC-2 | Must fix | Spec filename or output slug violates `^[a-z0-9][a-z0-9-]*$` or contains `..`, slashes, spaces, or HTML special chars | Rename the file/slug to lowercase ASCII letters, digits, and hyphens. |
| SEM-1 | Must fix | List, form, or async workflow defines only Happy Path without empty, failure, unauthorized, or rollback scenarios | Define applicable empty, load/processing failure, no-permission, and rollback/preservation rules (or register unconfirmed branches as `Q-NN`). |
| SEM-2 | Must fix | Unquantified improvement claim (`提升体验` / `更流畅` / `优化效率`) or core objective without a measurable metric | Attach a measurable metric (latency, accuracy, error rate, manual intervention rate, etc.) or record missing baselines under `Q-NN`. |
| REF1 | Finding | Unresolved standard ID elsewhere in the document | Check the first occurrence and any external reference or unsupported format. |
| Q2 | Finding | A previously closed question no longer has an explicit closed status | Check whether reopening was authorized. |
| Q3 | Finding | A tentative interpretation and an open question appear on the same line | Compare the actual rule and test outcomes with the unresolved alternatives. |
| Q4 | Finding | A new Q number falls within the known upstream sequence | Check omitted baselines and possible number reuse before assigning a new ID. |
| AC2 | Finding | An acceptance result refers to an open question or links to a rule marked for confirmation | Distinguish an unresolved expectation from a documented exclusion. |
| TXT1 | Finding | A supplied literal is absent or has a recognized proposal marker | Inspect the intended UI element and any approved replacement. |
| AC3 | Advice | No direct acceptance link to a rule | Inspect indirect coverage. Some explicitly undecided rows linked to questions are excluded. |
| AC4 | Advice | No recognizable rule reference for an acceptance case | Cite the rule or explain how the external baseline applies. |
| DOC1 | Advice | Missing recognized rule or acceptance definitions, or an unreadable numbering scheme upstream | Report partial coverage and review manually. |
| SEM-4 | Advice | AI / automation workflow omits hard-rule scope, model scope, or uncertainty/failure takeover | Specify which steps run deterministic hard rules, which steps delegate to the model, and who/what takes over on low confidence or failure. |
| SEM-5 | Advice | Body text contains `待确认` / `TBD` / `暂定` without an owner or decision node | Attach a responsible owner or `Q-NN` / milestone decision gate; unledgered items cannot enter formal review. |

## Recognition limits

Prefer the bundled templates. Put a bare ID in the first cell of a Markdown definition table with a header and delimiter. Use explicit rules and observable result columns. Short legacy IDs, numbered definitions like `1. **BOOK-01｜Title.**`, and `A-01` in acceptance tables are supported. Same-prefix ranges such as `FR-B01—FR-B04` expand up to 200 steps. Keep custom IDs and review unsupported formats manually.

End a question's final status column with a separate token such as `PM / confirmed` or `负责人；已确认`. Closed tokens include confirmed, closed, resolved, 已确认, 已关闭 and 已解决. A missing or ambiguous status does not establish closure.

The parser ignores fenced examples, HTML comments and block quotes. It does not interpret arbitrary Markdown, diagram code, rendered pages, Word files or images. Text matching cannot prove a literal belongs to the right control. The same ID can change meaning. Manually compare source precedence, roles, quantities, field constraints, state transitions, failure behavior and acceptance outcomes. Check the definition counts before relying on the result.
