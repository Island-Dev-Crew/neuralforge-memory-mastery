# Start an empty project

From the package root, try the [packaged sample](sample-workspace/memory/wiki/service.md) first. A sample reader has an explicit grant. A real new project starts with none.

For a disposable exercise, the following commands create a new directory and initialize it. Run them only if you want those local writes. Leave existing projects untouched.

```sh
workspace=$(mktemp -d) && python3 scripts/memory_tool.py --root "$workspace" init --plan
```

Expect `planned`, zero reader grants and two proposed files. Inspect the list of directories. Only after approving these writes, use the same shell to initialize the disposable directory.

```sh
python3 scripts/memory_tool.py --root "$workspace" init
```

Expect `initialized_no_runtime_hooks`. Record the printed directory from `printf '%s\n' "$workspace"`. If setup failed, stop here. In the same shell, run the following separately.

```sh
python3 scripts/memory_tool.py --root "$workspace" audit
python3 scripts/memory_tool.py --root "$workspace" select --principal visitor --preview
```

Both exit 1. The audit returns `incomplete` because there are no records. Selection returns `denied` because there are no grants. Review [the policy format](../docs/memory-contract.md) before adding any real reader. You can discard the specific temporary workspace after inspection.
