[Deutsch](AGENTS.md) · English

# Development guidelines

- Use real sources for all production data. Keep test data confined to isolated tests. Treat Codex files as read-only. Allow only explicitly listed metadata fields in `schema.py` and `collector/main.py`.
- When changing token accounting, add tests for older and newer log formats, inherited history, and idempotent imports. Preserve unknown values. Never infer quota usage from token counts.
- Add database changes as sequentially numbered SQL files. Verify the backup before running a production migration. Never reset existing volumes.
- For frontend changes, run the build in `ui/` and then run the Playwright checks from the project directory. The interface defaults to German and offers English as an option. Format dates in the selected language. Use `Europe/Berlin` for calendar boundaries in both languages. Keep the overview compact.
- Never commit secrets, `.env`, local data, backups, or private certificates. Publish only when explicitly asked.
- See the [test report](TESTBERICHT.en.md) for tests and prerequisites.
