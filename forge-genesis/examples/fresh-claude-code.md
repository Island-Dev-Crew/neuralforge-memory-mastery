# Ask a coding agent for a setup plan

Supply a project path you are authorized to review. Keep the package intact. The host decides how to discover the skill.

> Check whether this workspace already contains a memory store. Summarize only the paths that would block fresh setup. Show me the files Genesis would create. Leave the repository, hooks and access policy unchanged.

Expect a decision between fresh setup and a [migration review](../docs/migration.md). If a store exists, keep it intact. If the directory is empty, compare the proposed writes with the [disposable workspace exercise](fresh-generic.md). An empty access policy should grant no reader access. No host hook is required.
