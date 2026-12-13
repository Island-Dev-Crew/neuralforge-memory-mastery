# Review an existing notebook before import

Work on a disposable copy of a notebook with the owner’s permission. Use this workflow with any host that can run the package locally. It requires no installed adapter.

> Inventory the approved notebook with a dry run. Report how many proposed records lack a known writer, date or scope. Keep the original notes and host settings intact.

From the package directory, point `--root` at the absolute workspace containing the notebook’s `memory/` folder. Run `migrate` locally. The result should be `dry_run_only`. Keep proposals private because paths and IDs can reveal project details.

Review [migration rules](../docs/migration.md). A proposed record remains quarantined until the owner supplies evidence for admission. The proposal itself grants no access.
