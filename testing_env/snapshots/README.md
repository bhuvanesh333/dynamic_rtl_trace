# Preserved Level 1 test evidence

`level1_runtime_snapshot.zip` preserves the independently verified candidates,
actual/expected/result JSON, schematic expectations and summaries, and generated
Yosys outputs from the week-43 AI testing session. Paths in the archive are
relative to the repository root. Runtime logs and rebuildable caches are omitted.

To restore locally from the repository root:

```powershell
Expand-Archive -LiteralPath testing_env/snapshots/level1_runtime_snapshot.zip -DestinationPath . -Force
```

The normal test scripts can regenerate these ignored runtime files instead.
