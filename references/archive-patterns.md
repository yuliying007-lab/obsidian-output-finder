# Archive Patterns

Use these patterns when creating Obsidian notes for Codex outputs.

## Minimal Note

```markdown
# Title

Codex provenance:
- Thread ID:
- Original Codex path:
- Output directory:
- Updated:

Outputs:
- [file.ext](attachments/file.ext)

Continuation:
Ask Codex to read this note and the listed output files, then continue from the latest version.
```

## Folder Naming

Prefer searchable names:

```text
YYYY-MM-DD_topic_codex-output.md
YYYY-MM-DD_topic/
  index.md
  attachments/
```

## Migration Rule

Copy finished outputs into Obsidian. Keep temporary build folders, caches, and `.codex` runtime files out of the vault.
