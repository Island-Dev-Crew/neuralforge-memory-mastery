# When two summaries agree

Imagine an issue report copied into two summaries. A coordinator receives three matching claims. Before treating them as three observations, ask for the underlying sources.

> For each eligible record, identify its original root IDs. Group repeated claims by shared source. Explain what remains uncertain without changing any record.

In an authorized scope, start with `select --principal NAME --preview`. The root list is a union. It cannot tell you which record supplied each root. When permitted, repeat the same selection without preview and inspect each record’s `root_ids` and `derived_from`.

If both summaries descend from the original issue, count one declared source. Seek independent confirmation. If the claims conflict, try the [historical disagreement](peer-swarm.md). Registry roles and timestamps alone cannot settle a dispute.
