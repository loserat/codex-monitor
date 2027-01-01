[Deutsch](CONTRIBUTING.md) · English

# Contributing

A useful bug report includes the version or commit ID, operating system, browser, a short sequence of steps, and the expected and actual behavior. Use fictional project and model names. For sensitive issues, use the [private reporting process](SECURITY.en.md).

## Local development

1. Fork the repository and create a branch for your change. Use an isolated installation for database or browser tests.
2. Run the relevant [tests](TESTBERICHT.en.md). To build the frontend, run `cd ui`, `npm ci`, and `npm run build`. The full interface requires the HTTPS API.
3. Add a regression test. Update the relevant guide if your change affects how people use the monitor or how data flows through it.
4. Review the files you are about to publish locally with `git diff --cached --stat`, then inspect the changes with `git diff --cached`. List the platforms you tested and any known limitations in your pull request.

## Conventions

- The interface defaults to German and offers English as an option. Format dates in the selected language. Use `Europe/Berlin` for calendar boundaries in both languages. Treat missing values as unknown. Use only account readings for quota percentages.
- When adding a source, explicitly list the permitted fields in both the collector and the schema. Use synthetic test cases when working on data formats. Cover duplicates, inherited sessions, counter changes, and interrupted transfers.
- Add sequentially numbered database migrations under `migrations/`. Test migration and restoration on an empty test instance. Leave previously released migrations unchanged.
- Test UI changes with a keyboard and on mobile layouts. Publish images only with entirely fictional data. The two demo images in `docs/` were generated with an isolated mock API.

## Before pushing

The [ignore rules](.gitignore) apply to new files. Review tracked files and changes in the commit history separately. Scan the branch you intend to publish, for example with [Gitleaks](https://github.com/gitleaks/gitleaks) and fully redacted output.

```sh
git status --short
git diff --check
sh scripts/check-publication.sh
gitleaks git --redact=100 .
```

The local check script compares the Git index against the ignore rules and checks the example configuration. If it flags anything, first determine what is affected. See [Security and privacy](SECURITY.en.md) for details and guidance on handling credentials.
