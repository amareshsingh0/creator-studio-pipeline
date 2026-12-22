# Contributing

## Branches and review

1. Fetch the latest `development` and create a short-lived `<type>/<topic>` branch from it. Outline the change, likely regressions and test plan before editing.
2. Run `python .github/checks/check_changes.py` from the root and the project checks below. Inspect the diff, Git author, committer and push account. Use the owner's configured identity for owner work. Leave tool credits and co-author trailers out of delivery metadata.
3. Push the task branch. Open a pull request into `development`. Fix failures on that branch and verify the latest push and pull request checks. A skipped, blocked or outdated run cannot clear a change.
4. After integration, test the affected flows and regression cases on `development`. Record which revision, environment and scenarios were tested and what remains unverified.
5. Only the owner can approve a release. Open the release pull request from this repository's `development` to `main`. After manual verification and explicit approval, the owner records `Manually verified <full development commit SHA>` on its own line in the description. A changed revision needs fresh review. Never automate this confirmation or merge to `main` automatically.

### Code review checklist

- Keep each new or modified source or test file at 300 physical lines or fewer, including comments and blank lines. Split by responsibility. Use `--all` for a separate audit of older files.
- Give each module one job. Keep state and the operations that protect it together. Prefer small interfaces and composition. Use a function when there is no state to manage.
- Use domain names and short comments that explain decisions. Cover boundaries, errors and regressions. Avoid duplicated logic, unnecessary wrappers and compressed code.

### Local push protection

Install `.github/checks/pre-push` as the executable `pre-push` hook in the Git hooks directory. Preserve any existing hook and check `core.hooksPath` first. It blocks pushes to either shared branch, including explicit refspecs. It applies only to that clone. A workflow reports failures after a push. Required checks and pull requests must also be configured in repository settings where available.

### Project checks

Run `python .github/checks/check_site.py` from the repository root. Check all four pages and navigation in a browser before release.
