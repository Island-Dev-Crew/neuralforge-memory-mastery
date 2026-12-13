# Check a claim before citing it

A coding agent wants to say the service was blue on August 31. From this package directory, ask whether the note was valid then.

```sh
python3 scripts/memory_tool.py --root "$PWD/examples/sample-workspace" \
  --now 2026-09-10T12:00:00Z select --principal demo-reader \
  --subject synthetic-service --attribute color --as-of 2026-08-31T23:59:59Z --preview
```

Expect `insufficient_evidence` and an empty ID list, even though the process exits 0. Change the date to `2026-09-01T00:00:00Z`. The result now includes `sample-service`. The [sidecar](sample-workspace/memory/wiki/service.md.memory.json) shows why the exact boundary matters.

Ask the agent to cite the valid date and explain the earlier gap. Do not infer the August color from the September note.
