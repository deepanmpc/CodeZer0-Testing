# AGENTS.md — Code0 QA Assessment Toolkit

> READ COMPLETELY BEFORE DOING ANYTHING. Single source of truth for this repo.

## 1. Mission

The author is completing a 72-hour **Software Test Engineer Intern** assessment for Frigga Cloud. The product under test is the
**Code0 VS Code extension** (an AI assistant that explains/investigates a code repository). A public GitHub repo is only the *test environment*.
The author must **test Code0, not the chosen repo**.

This repository holds the **tooling and documents** that support the assessment: a test-case workbook, a planted-facts "oracle" repo
(known ground truth), an answer scorer, optional Playwright automation, an optional CI pipeline, and report builders.

### What is graded (design everything around this)
| Weight | Area |
|---|---|
| 25% | Bug identification and significance |
| 20% | Test case quality and coverage (>= 25 cases: installation/config, core functionality, usability, reliability, error handling, different user workflows) |
| 15% | Reproduction steps and evidence |
| 15% | Analytical skills |
| 15% | Code0 workflow coverage (installation/onboarding, repo understanding, file/function investigation, cross-file/module, dependency/relationship, repeated/follow-up questions, consistency vs source, error handling/recovery) |
| 10% | Documentation quality |

Required submission: environment and setup report · repo link · >= 25 test cases · scenario coverage matrix · individual bug reports ·
screenshots/recordings · Code0 usage reflection (3–5 examples). Format: Excel/Google Sheets + PDF/Google Docs.

## 2. THE HONESTY RULES (highest priority)

1. **Never fabricate** test results, bugs, screenshots, versions, timings or Code0 behaviour. You cannot run Code0. Only the author can.
   Every "Actual Result", "Status" and bug is entered by the author after real execution. Generated files must ship with those fields **empty / "Not Run"**.
2. Expected results you write must be derivable from **ground truth** (the oracle repo, official Code0 docs/marketplace text the author provides) — not guessed Code0 behaviour.
3. A bug is only a bug if it is **reproducible (>= 3 of 5 attempts or deterministic)** and **contradicts evidence** (source code, documented behaviour, UI error, crash, hang).
   Odd or imperfect AI wording alone is an *observation*, not a defect. Classify each finding: `Defect` | `Usability improvement` | `Feature request` | `Observation`.
4. Do not use any employer (RealPage) systems, repos, Azure DevOps org, secrets or data. Personal accounts only.
5. No credentials, tokens or personal data in the repo, screenshots or logs. `.env` and auth state files are gitignored.
6. If unsure whether something is allowed or true, stop and ask the author.

## 3. Stack and tooling (Python-first, the author is strong in Python)
| Need | Tool |
|---|---|
| Workbook | `openpyxl` (data validation dropdowns, conditional formatting, formulas) |
| Oracle repo verification | stdlib `ast`, `pathlib`, `json` |
| Answer scoring | stdlib + `rapidfuzz` (optional) |
| UI automation (optional) | `pytest`, `pytest-playwright`/`playwright` for Python, attach to VS Code over CDP (`--remote-debugging-port`) |
| Reports | `python-docx` (author exports to PDF or uploads to Google Docs) |
| CI (optional) | Azure DevOps YAML (personal org) **or** GitHub Actions |
| Quality | `ruff`, `pytest` |
Python 3.11+, virtualenv, `requirements.txt` pinned.

Note: Python Playwright has **no Electron launcher**. VS Code is Electron/Chromium, so automate by launching VS Code with
`--remote-debugging-port=9222` and using `playwright.chromium.connect_over_cdp("http://127.0.0.1:9222")`. Code0's UI may live in a **webview iframe** —
use frame locators and verify with a spike before building anything else. Fallbacks: VS Code web (`code serve-web`) with chromium, or document that UI automation is not feasible (a legitimate finding).

## 4. Repository layout
```
code0-qa/
├─ AGENTS.md  README.md  requirements.txt  pyproject.toml(ruff)  .gitignore
├─ docs/
│  ├─ environment.md           # to be filled by author: OS, VS Code, Code0 versions, extension host log path
│  ├─ severity-rubric.md       # Severity (S1-S4) + Priority (P1-P3) definitions with examples
│  ├─ bug-template.md          # per-bug markdown template
│  ├─ test-protocol.md         # manual execution protocol (section 6)
│  ├─ automation-feasibility.md
│  └─ code0-reflection.md      # 3-5 example template (empty)
├─ oracle-repo/                # planted-facts Python project (to be published as its own public repo)
│  ├─ shoplite/...  tests/...  requirements.txt  README.md
│  ├─ GROUND_TRUTH.json        # questions + expected facts (machine readable)
│  └─ GROUND_TRUTH.md          # human readable version
├─ test-repo/                  # GITIGNORED clone of the REAL test repo (huggingface/smolagents) at the pinned commit
├─ PINNED_COMMIT.txt           # repo URL + tag + full commit hash of test-repo/ (also copied to the Environment sheet)
├─ real-truth/                 # ground truth for the REAL repo, author-verified
│  ├─ REAL_TRUTH.json  REAL_TRUTH.md  REAL_TRUTH.draft.json
├─ tools/
│  ├─ draft_real_truth.py      verify_real_truth.py
│  ├─ generate_oracle.py       verify_oracle.py
│  ├─ build_workbook.py        validate_workbook.py
│  ├─ score_answers.py         consistency_report.py
│  ├─ build_bug_reports.py     build_final_report.py
├─ answers/                    # raw Code0 answers saved by the author: <TC-ID>_run<N>.txt  (gitignored if large)
├─ evidence/                   # TC-xxx_*.png/.mp4, BUG-xxx_*.png/.mp4, logs
├─ automation/                 # optional
│  ├─ conftest.py  pytest.ini  spike_cdp.py
│  └─ tests/ test_smoke.py test_consistency.py test_errors.py
├─ pipelines/ azure-pipelines.yml  (and/or .github/workflows/qa.yml)
└─ out/                        # generated: QA_Workbook.xlsx, reports/*.docx
```

## 5. Oracle repo ("shoplite") — controlled ground truth
Small fictional Python e-commerce backend, ~14 modules, about 900 lines, published as its own public repo. It exists so that Code0's answers can be judged **Right / Wrong with proof**.

Required structure and planted traps (each trap maps to >= 1 ground-truth question):
- Layers: `config.py`, `db.py`, `models/{base,user,order}.py`, `services/{pricing,orders,notifications}.py`, `api/routes.py`, `utils/{validators,logging_utils}.py`, `legacy/discounts.py`, `main.py`.
- **Same-name functions:** `pricing.calculate_total()` and `orders.calculate_total()` (different behaviour) — tests disambiguation.
- **Misleading docstring:** a function whose docstring says "returns a tuple" but returns a dict — tests code-vs-comment.
- **Dead code:** `legacy/discounts.py::apply_legacy_discount` is never called anywhere.
- **Inheritance chain:** `BaseModel -> User -> AdminUser`; `AdminUser` overrides one method.
- **Call graph with known fan-in:** `validators.validate_email` is called from exactly 3 places (list them in ground truth).
- **Config override:** `TAX_RATE` defined in `config.py` and overridden only in `services/pricing.py` via a function argument default.
- **Decorator:** `@log_call` in `logging_utils.py` wraps 4 functions.
- **Dependencies:** `requirements.txt` with exactly 4 packages (versions pinned); only 3 are actually imported (1 unused — a trap).
- **Edge files:** an empty `__init__.py`, a 400+ line file (`services/orders.py`), a file with non-ASCII comments/identifiers in strings, a file with a deliberate syntax-valid but unusual construct (nested closures).
- **Nothing real:** no secrets, no network calls, no external services.
`GROUND_TRUTH.json` schema (list of objects):
```json
{ "id": "GT-012", "category": "cross-file", "question": "Which modules call validate_email?",
  "must_include": ["api/routes.py", "services/orders.py", "models/user.py"],
  "must_not_include": ["legacy/discounts.py"], "notes": "fan-in is exactly 3", "verified_by": "ast" }
```
`tools/verify_oracle.py` must **prove** every verifiable fact using `ast`/filesystem (function exists, callers set, unused imports, inheritance, dependency usage) and fail if the JSON disagrees with the code.

## 5A. Real test repository — `huggingface/smolagents`

**Chosen repo:** https://github.com/huggingface/smolagents (public, Python, an AI-agent library — the author's own domain).
**Why:** an uncommon choice compared with `requests`/`flask`; its README describes the agent logic as concentrated in `agents.py` (about 1,000 lines), so answers can be checked against a small core;
it has real cross-file relationships (agent classes such as `CodeAgent` and `ToolCallingAgent`, tools, and model classes such as `InferenceClientModel`, `LiteLLMModel`, `OpenAIModel`); and it is actively maintained, so Code0 is tested on a living codebase.

Rules:
1. **It is only the environment.** Never review, grade or report on smolagents' quality. Findings are about Code0.
2. **Pin it.** The repo changes often. Clone into `test-repo/` and check out ONE release tag or commit; record URL, tag and full hash in `PINNED_COMMIT.txt` and in the workbook Environment sheet.
   Do not update the clone during the assessment, except for a deliberate, logged "repo changed" regression test.
3. **Never assume its structure.** The README summary above may be outdated. Agents must read the actual clone at the pinned commit. If the clone is not visible to the agent, ask the author for `tree -L 3` and `git rev-parse HEAD`. Do not invent file or class names.
4. **Real ground truth** lives in `real-truth/REAL_TRUTH.json`, IDs `RT-nn`, same schema as the oracle (section 5). 15–20 questions covering: repo overview, file level, function/class level, cross-file, dependency/relationship, follow-up chains.
   Every fact needs `verified_by`: `ast` (proved by `tools/verify_real_truth.py`) or `author-grep` with an `evidence` field `path:line` written by the author. Unverified facts must not appear in the workbook.
5. **Division of labour:** `tools/draft_real_truth.py` only *proposes* candidates (classes, base classes, import graph, approximate callers) as `REAL_TRUTH.draft.json`; the author reviews, edits and deletes. Agents never mark a real-repo fact "verified".
6. **Two repos, two purposes:** the oracle repo gives *provable traps*; the real repo gives *realism* — scale, indexing time, performance, robustness, and natural questions.
7. **Fallback:** if smolagents is too large or slow for Code0, or lacks enough cross-file structure, switch to `modelcontextprotocol/python-sdk` (verify its layout first). Log the reason and the switch time in `docs/environment.md`, and re-pin.

## 6. Manual test execution protocol (the core of the assessment)
For every test case the author:
1. Records environment first (once) in `docs/environment.md` and in the workbook "Environment" sheet.
2. Starts from the **preconditions** stated in the case (clean profile when stated: `code --user-data-dir <new dir> --extensions-dir <new dir>`).
3. Starts a screen recording for scenarios with timing/flow, otherwise screenshots per step.
4. Executes steps exactly as written; deviations are written down.
5. For AI-answer cases: asks the question **5 times** (new chat each time unless the case is a follow-up case), saves each answer to `answers/<TC-ID>_run<N>.txt`, then runs `tools/score_answers.py`.
6. Fills Actual Result, Status (Pass / Fail / Blocked), evidence file names, run timestamp, Code0 version.
7. On Fail: tries to reproduce (3 more attempts), checks the Code0 output/log (Output panel -> Code0, Help -> Toggle Developer Tools console, "Developer: Show Logs..."),
   then opens a bug using `docs/bug-template.md`. Classification rule from section 2.
8. After any change (new Code0 version, settings change, environment change): re-run the failed case + the **regression set** (8 core cases tagged `REG`), update statuses and log in "Retest" sheet.

## 7. Test-case conventions
- ID format: `TC-<AREA>-<NN>` with AREA in `INS` (installation/config/onboarding), `REPO`, `FILE`, `XFILE`, `DEP`, `FUP` (follow-up/repeat/consistency), `ERR`, `USA`, `REL` (reliability), `WF` (workflows).
- Columns (workbook sheet "Test Cases"): Test Case ID, Area, Scenario, Preconditions, Test Steps, Test Data/Question, Expected Result, Actual Result, Status, Priority, Type (Functional/Usability/Reliability/Error/Workflow), Regression? (Y/N), Evidence, Run Date, Code0 Version, Linked Bug, Notes.
- Status values: `Not Run` (default), `Pass`, `Fail`, `Blocked`.
- Steps are numbered, atomic, and reproducible by a stranger. Expected results are objective and measurable (e.g. "answer names `services/pricing.py` and `calculate_total` and does not mention `legacy/`").
- Ground-truth ids: oracle-repo cases cite `GT-nn`; real-repo (smolagents) cases cite `RT-nn`. At least 12 of the 36 cases run against the real repo; the rest use the oracle repo or are repo-independent (installation, usability, error handling). Every case states which repo and which pinned commit it ran on.
- Target: >= 36 cases; every area in section 4 of the assessment covered; every one of the 8 workflow scenarios covered by >= 3 cases.

## 8. Bug conventions
- ID `BUG-NNN`. Fields: Title, Classification, Description, Environment, Steps to Reproduce, Expected, Actual, Reproducibility (x/5), Severity, Priority, Evidence, Linked TC, Status, Retest result.
- Severity: S1 Critical (crash/data loss/extension unusable/security leak), S2 Major (core feature wrong or unusable with no workaround), S3 Minor (feature works with notable flaw), S4 Trivial (cosmetic/wording).
- Priority: P1 fix now, P2 next release, P3 backlog. Severity and priority are justified in one sentence each.
- AI inaccuracy bugs must cite: question, expected facts (ground truth id), the exact wrong claim, repro count, and proof (file/line).

## 9. Conventions for agents
- Small, typed, documented Python. CLI tools use `argparse`, print clear errors, exit non-zero on failure.
- Idempotent generators (re-running must not clobber author-entered results: `build_workbook.py` must **never overwrite** a workbook that already has Actual/Status data unless `--force`; offer `--merge`).
- Every tool has a `--help` and a short docstring on why it exists.
- Tests with `pytest` for scoring/verification logic. Lint with `ruff`.
- End every task with: Files changed · How to verify (exact commands) · Assumptions · What the author must do manually · 5-line plain explanation.

## 10. Human-only tasks (agents must not claim these are done)
Installing/authenticating Code0, cloning and pinning the real repo, verifying real-repo ground truth, executing test cases, recording evidence, judging severity, deciding bug vs observation, writing the Code0 reflection from real use,
submitting the deliverable. Agents prepare, structure, verify and format.

## 11. Timeline (72h budget)
0–6h setup, environment, spike, oracle repo, clone + pin the real repo (smolagents), draft real-repo ground truth · 6–24h test case authoring + first manual pass · 24–44h exploratory + bug hunting + 3x repro ·
44–56h optional automation/pipeline · 56–66h retest/regression/matrix · 66–72h final docs and buffer. Submit with >= 4h spare.
