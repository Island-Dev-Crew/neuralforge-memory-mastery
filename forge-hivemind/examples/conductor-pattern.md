# When two summaries agree

Imagine an issue report copied into two summaries. A coordinator receives three matching claims. Before treating them as three observations, ask for the underlying sources.

> For each eligible record, identify its original root IDs. Group repeated claims by shared source. Explain what remains uncertain without changing any record.

In an authorized scope, use `select --principal NAME --tenant TENANT --project PROJECT --preview --lineage`. The combined root list is a union. Inspect each record's `lineage` entry to find shared `root_ids` and direct parents in `derived_from`. Comparing IDs needs no raw note text.

```json
{
  "summary-a": {"derived_from": ["issue"], "root_ids": ["issue"]},
  "summary-b": {"derived_from": ["summary-a"], "root_ids": ["issue"]}
}
```

If both summaries descend from the original issue, count one declared source. Seek independent confirmation. If the claims conflict, try the [historical disagreement](peer-swarm.md). Registry roles and timestamps alone cannot settle a dispute.
