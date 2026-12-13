# Code0 QA Assessment Toolkit

Supporting tooling and documents for a 72-hour Software Test Engineer intern assessment (Frigga Cloud).
The **product under test is the Code0 VS Code extension**, an AI assistant that explains and
investigates a code repository. The repositories cloned here are **test environments only**: every
finding is about Code0, never about the repository under test.

> **Honesty rule.** No agent can run Code0. Test results, bugs, screenshots, timings and Code0
> behaviour are entered only by the author after real execution. Generated files ship with
> Actual Result / Status / evidence fields empty or `Not Run`.

## Purpose

- Host the oracle repo (planted ground truth) and real-repo ground truth.
- Build and validate the test-case workbook, score Code0 answers, and assemble reports.
- Support, not replace, the manual execution protocol in `docs/test-protocol.md`.

## Requirements

- Python 3.11+
- VS Code plus the Code0 extension installed and authenticated **by the author** for manual testing

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Optional UI automation only, after the CDP spike succeeds:

```bash
playwright install chromium
```

## Lint and tests

```bash
ruff check .
pytest -q
```

Tests cover the oracle fixture, the real-truth verifier, the oracle verifier, answer
scoring, the consistency report, and the non-UI H2 harness. Code0 itself is never
run by tests.

## Documentation

- `QA_AGENTS.md` - single source of truth for this project
- `docs/severity-rubric.md` - S1-S4 / P1-P3 definitions, Code0 examples, Defect-vs-Observation decision tree
- `docs/bug-template.md` - per-bug markdown template with field guidance
- `docs/test-protocol.md` - manual execution checklist, 5-run procedure, evidence naming, repro-3x rule
- `docs/environment.md` - environment form (filled once by the author)
- `docs/code0-reflection.md` - 3-5 example reflection template
- `docs/automation-feasibility.md` - CDP spike decision record (pending)
- `notes.md` - running scratch file for odd observations

## How to run each tool

> Headings marked pending are not implemented yet; implemented tools include exact commands.

### tools/draft_real_truth.py

Scans `test-repo/src/smolagents` with `ast`/`pathlib` and writes candidate classes, public
functions, internal import edges, approximate callers and largest files to
`real-truth/REAL_TRUTH.draft.json`. Every candidate is marked `verified_by: "draft"`; nothing is
verified by this tool.

```bash
python tools/draft_real_truth.py
```

### tools/verify_real_truth.py

Proves AST-checkable `real-truth/REAL_TRUTH.json` facts and requires the author's `path:line`
evidence for every question. It fails until the final truth file exists with complete evidence.

```bash
python tools/verify_real_truth.py
```

### tools/generate_oracle.py

Documentation pending implementation.

### tools/verify_oracle.py

Proves every `"verified_by": "ast"` entry in `oracle-repo/GROUND_TRUTH.json` against the actual
`shoplite` source with AST analysis, validates the JSON metadata (counts, categories, unique ids,
`must_not_include` coverage), and lists manual facts for author review. It fails with exit code 1
on any mismatch.

```bash
python tools/verify_oracle.py
```

### tools/build_workbook.py

Documentation pending implementation.

### tools/validate_workbook.py

Documentation pending implementation.

### tools/score_answers.py

Scores saved answers against the verified truth file selected by the mapping's
`repo` column. It reports must-include hits/misses, must-not-include violations,
and hallucinated file/function/class references. Unknown references are checked
against the target repo with filesystem and AST indexes. A FAIL is a **candidate
finding**; the author confirms it before filing a bug.

Answer files are named `answers/<TC-ID>_run<N>.txt`. The mapping is
`answers/mapping.csv`:

```csv
TC-ID,GT-ID or RT-ID,repo
TC-REPO-01,GT-XF-05,oracle
TC-REPO-02,GT-XF-05,oracle
```

`repo` is `oracle` or `smolagents`; GT ids require `oracle`, RT ids require
`smolagents`. For a single-repo mapping, `--repo-path` overrides that repo root.
For mixed mappings, use `--oracle-repo-path` and `--real-repo-path` instead.

```bash
python tools/score_answers.py --answers answers
python tools/score_answers.py --repo-path oracle-repo --answers answers
```

Run the checked-in synthetic fixture (clearly not real Code0 output). If `answers/`
is still empty, the scorer also falls back to this fixture with a warning so the
CLI can be smoke-tested before the first real runs exist:

```bash
python tools/score_answers.py \
  --repo-path oracle-repo \
  --answers tests/fixtures/answers \
  --csv out/answer_scores.csv
```

Example fixture output is synthetic:

```text
TC-REPO-01  PASS   3 hits, 0 misses, 0 violations, 0 hallucinations
TC-REPO-02  FAIL   2 hits, 1 miss, 0 violations, 2 hallucinations
TC-XFILE-01 PARTIAL 2 hits, 1 miss, 0 violations, 0 hallucinations
```

The CSV is `out/answer_scores.csv` by default. `python tools/score_answers.py
--help` lists every override.

### tools/consistency_report.py

For each test case with repeated runs, reports pass-rate (`x/N`), facts that
appear in some runs but not others (flip-flops), and average Jaccard similarity
of the extracted fact sets. Pass rates from 20% through 80% are flagged
`inconsistent – investigate` as a candidate finding for author review.

```bash
python tools/consistency_report.py --answers answers
python tools/consistency_report.py \
  --repo-path oracle-repo \
  --answers tests/fixtures/answers \
  --csv out/consistency_report.csv
```

The CSV is `out/consistency_report.csv` by default.

### tools/h2_workflow.py

Automates the non-UI parts of the manual campaign: setup readiness, the answer-run
plan, answer-file completeness, scoring, consistency, and candidate-finding
artifacts. It **never runs Code0 and never records a test result**; all Code0
execution, evidence, status decisions, and bug confirmations remain author tasks.

```bash
python tools/h2_workflow.py status
python tools/h2_workflow.py status --json
python tools/h2_workflow.py plan
python tools/h2_workflow.py check
python tools/h2_workflow.py check --strict
python tools/h2_workflow.py score
```

`status` checks the pin/environment records, `test-repo` pin, workbook counts, and
answer progress. It reports setup blockers first; it does not fill anything in.

`plan` writes two author-facing artifacts:

- `out/h2_answer_plan.csv` - 108 rows covering the 24 answer-scored cases, their
  batch, question, truth ID, required run number, and expected answer path.
- `out/h2_manual_plan.csv` - the 12 repo-independent manual cases in execution
  order.

`check` verifies the expected `answers/<TC-ID>_run<N>.txt` files, reporting
missing, empty, duplicate, and unexpected runs. `--strict` exits 1 when the answer
set is incomplete.

`score` scores whatever answer files exist and writes
`out/answer_scores.oracle.csv`, `out/answer_scores.smolagents.csv`, the matching
`out/consistency_report.*.csv` files, and `out/h2_candidate_findings.md`.
Candidate findings are not confirmed bugs. When no answer files exist, `score`
reports that nothing was scored and does not use the synthetic fixture fallback.

All subcommands accept `--workbook`, `--answers`, `--mapping` (repeatable),
`--out-dir`, `--pin`, `--environment`, `--test-repo`, `--oracle-repo`, and
`--evidence` overrides. Run `python tools/h2_workflow.py <command> --help` for
details.

### tools/build_bug_reports.py

Documentation pending implementation.

### tools/build_final_report.py

Documentation pending implementation.

## Manual workflow in one line

Record the environment once, execute a case from its stated preconditions, capture evidence, run
AI-answer cases five times (new chat per run) and save each answer, fill Actual/Status, and on a
failure reproduce three more times before filing a bug.

## Repository layout

```text
.
├─ QA_AGENTS.md  README.md  notes.md  PINNED_COMMIT.txt
├─ requirements.txt  pyproject.toml  .gitignore
├─ docs/
├─ oracle-repo/          # published at https://github.com/deepanmpc/code0-oracle-repo
├─ test-repo/            # GITIGNORED clone of the real test repo
├─ real-truth/
├─ tools/
├─ tests/fixtures/        # synthetic, non-Code0 answer fixtures
├─ answers/              # contents gitignored; folder kept
├─ evidence/
├─ automation/
├─ pipelines/
└─ out/                  # generated artifacts
```
