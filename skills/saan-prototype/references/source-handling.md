# Source handling

## ID formats

By default `check.py` and `build.py` find open questions as `Q-<n>`, acceptance scenarios as `AC-<n>`, and rules as `FR-<n>` or `FR-<letters><n>` (for example `FR-3`, `FR-B05`). If the source uses other IDs, declare them in the manifest:

```json
"id_patterns": {"open": "TBD-\\d+", "acceptance": "TC-\\d+", "rule": "REQ-\\d+"}
```

Patterns replace the corresponding defaults. To keep both legacy `OQ-12` and new `Q-13`, use `"open": "O?Q-\\d+"`. Never renumber existing questions to fit the checker. The definition shown in a badge is the first table row whose first cell is the ID, otherwise the first line that mentions it.

Keep resolved Q rows in the source copy. In a Markdown question table, use a final `Status` or `Owner / Status` column (Chinese `状态` or `负责人／状态`). Put the decision in the evidence column. End the status cell with a separate token such as `confirmed`, `resolved`, `closed`, `已确认`, `已解决` or `已关闭`, e.g. `Admin / confirmed`. Ambiguous, missing or conflicting statuses stay open for review. Check legacy formats manually. Never infer closure from a passing check.

## Without IDs

When the source is a description, a screenshot, or notes without IDs:

1. Write a short `source.md` next to the manifest that restates the material. Preserve existing IDs and assign missing ones for supplied rules (`FR-01`…), open questions (`Q-01`…), and scenarios (`AC-01`…), continuing the project sequences. Mark it as your restatement.
2. Point `manifest.source` at it and tell the user the IDs are yours.
3. Treat every label as a proposal unless the user confirmed it.
4. When a phrase can be read in more than one way (for example "当天取消"), record the competing readings under one question ID. Mark the affected controls as pending.
5. Your restatement is checked against itself, so the checker cannot catch an invented rule or state there. Keep the restatement to what the user said and what follows from it directly.

## Conflicts and gaps

- When two source documents disagree, follow the precedence the user or the documents state. If none is stated, do not choose: add an open question and show a pending block.
- A source that is a draft stays a draft. The prototype does not make it confirmed.
- When a confirmed rule depends on an open boundary (for example whether "already started" includes the exact start time), handle only unambiguous inputs. At the boundary show a pending block with the original question ID and leave records unchanged. Do not use that case as a passing acceptance scenario.
- Missing visual design is normal. Do not claim the prototype reflects one.
