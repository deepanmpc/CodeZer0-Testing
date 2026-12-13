# Environment Record

> Fill this form once, before the first test case, from the real machine. Keep every placeholder
> empty until then. Never paste tokens, credentials or personal data.

- Date: 2026-12-13
- Operating system (name, version, architecture): macOS 27.2.1 (build 26B131), arm64
- VS Code version: 1.145.0 (desktop app, macOS)
- Code0 version (and install source): 2.3.2 (extension `frigga.code0`, "CodeZero AI IDE", installed from the VS Code Marketplace)
- Python version: 3.14.3 (project `.venv`)
- Display / scaling (for UI evidence): built-in Liquid Retina, 2560 x 1664, Retina 2x scaling
- Locale: en_US

## Repositories under test

| Repository | URL | Pinned commit (full hash) | Release tag |
|---|---|---|---|
| Real test repo (`smolagents`) | https://github.com/huggingface/smolagents | cc4678498680a31d22755137c40b4d62e78c2ff1 | none (`git describe`: v1.0.0-970-gcc46784) |
| Oracle repo (`shoplite`) | https://github.com/deepanmpc/code0-oracle-repo | 68f093821e091a8d70eea4cec77abd73285fee40 | none |

## Clean-profile command

- Command: `code --user-data-dir "$HOME/.code0-qa/clean-profile" --extensions-dir "$HOME/.code0-qa/clean-extensions"`

## Log locations

- Code0 output channel:
- Extension host log:
- Developer Tools console:
- Other logs:

## Notes / deviations

- Both repos are published and pinned. The oracle fixture is the tip of `main` in
  `code0-oracle-repo`; it was published once, at the start, and is not changed during the
  assessment.
- The clean-profile command is recorded above. The log paths are filled by the author after the
  first real Code0 run, because they must match the real VS Code windows and log files.
