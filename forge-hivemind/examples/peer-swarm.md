# When two agents disagree

Work from the Hivemind package root. Two synthetic observations give different answers to the same question on August 20.

```sh
python3 scripts/memory_tool.py --root "$PWD/examples/sample-workspace" \
  --now 2026-09-10T12:00:00Z select --principal demo-reader \
  --tenant demo --project sample --as-of 2026-08-20T00:00:00Z \
  --subject synthetic-service --attribute color --preview --lineage
```

Expect `earlier-a` and `earlier-b` in the candidate pair. [Observer A](sample-workspace/memory/wiki/earlier-a.md) recorded amber. [Observer B](sample-workspace/memory/wiki/earlier-b.md) recorded green. Two root IDs are two declared sources. Their independence still needs review.

A useful answer is “The August records disagree. Check the deployment log for August 20 before relying on either color.” Remove the historical date and the September record is the only eligible match. It cannot resolve the earlier disagreement.
