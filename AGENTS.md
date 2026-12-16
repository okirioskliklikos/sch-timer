# School Timer — development rules

- Product name: **School Timer**; repository: `sch-timer`.
- `main` contains stable releases; `dev` contains approved development changes.
- Start each new PR from the current `dev` unless the maintainer explicitly requests a different base. Use one separate branch per PR: `gpt-dev<N>` for ChatGPT work (e.g. PR #15 uses `gpt-dev15`). Check the available PR number before choosing the branch; verify the assigned PR number after creation.
- Target `dev` for development PRs. Keep unrelated work out of the PR. Never merge without the maintainer's explicit approval; use squash and merge for approved changes.
- Describe changes, tests actually run, known limitations and remaining manual verification in each PR. Do not claim Windows tests were run when they were not.
- Preserve the maintainer's public alias `O kirios Kliklikos` where attribution is needed; do not insert personal names into PRs or project files.
- Keep functional requirements in `docs/specification.md`; update relevant documentation when requirements change. Do not change agreed behavior without consultation.
- Prefer small, independent PRs, automated regression tests and cross-platform separation. Windows is mandatory; Linux compatibility is a secondary target.
