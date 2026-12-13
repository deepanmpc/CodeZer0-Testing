# Tool Reference

All tools run from the repository root with the project `.venv` active.
No tool runs Code0 or records a test result. Code0 execution, evidence
capture, status decisions and bug confirmation are author tasks.

## verify_oracle.py

Proves every `"verified_by": "ast"` entry in `oracle-repo/GROUND_TRUTH.json`
against the `shoplite` source. Exit 1 on any mismatch.

```bash
python tools/verify_oracle.py
```

## verify_real_truth.py

Proves AST-checkable facts in `real-truth/REAL_TRUTH.json` and requires
author `path:line` evidence for every question.

```bash
python tools/verify_real_truth.py
```

## build_workbook.py

Builds `out/QA_Workbook.xlsx` from the case definitions and ground truth.

```bash
python tools/build_workbook.py
```

## validate_workbook.py

Checks the workbook structure and required fields before scoring.

```bash
python tools/validate_workbook.py
```

## score_answers.py

Scores saved answers (`answers/<TC-ID>_run<N>.txt`) against the verified
truth file selected by `answers/mapping.csv`. A FAIL is a candidate
finding, not a confirmed bug.

```bash
python tools/score_answers.py --answers answers
```

## consistency_report.py

Per-case pass rate, flip-flop facts and stability across repeated runs.
Pass rates from 20% to 80% are flagged `inconsistent – investigate`.

```bash
python tools/consistency_report.py --answers answers
```

## analysis.py

Recomputes every headline number in the README and the final report from
the workbook and scorer CSVs. Writes `docs/charts/figures.json`.

```bash
python tools/analysis.py --charts --json docs/charts/figures.json
```

## check_submission.py

Checks the workbook against the email requirements. Exit 1 while any
check fails (currently: 12 Not Run cases).

```bash
python tools/check_submission.py
```

## check_links.py

Checks that every relative link in `README.md` and `submission/*.md`
resolves to an existing file and heading.

```bash
python tools/check_links.py
```

## h2_workflow.py

Non-UI harness: setup readiness, answer-run plan, completeness, scoring
and candidate findings. It never runs Code0.

```bash
python tools/h2_workflow.py status
python tools/h2_workflow.py plan
python tools/h2_workflow.py check
python tools/h2_workflow.py score
```

## build_submission_docs.py

Builds the `.docx` submission reports in `submission/docx/` from the
markdown sources. Convert each `.docx` to PDF in Word or Google Docs.

```bash
python tools/build_submission_docs.py
```

## draft_real_truth.py

Scans `test-repo/src/smolagents` and writes draft candidates to
`real-truth/REAL_TRUTH.draft.json`. Every candidate is `verified_by: "draft"`.

```bash
python tools/draft_real_truth.py
```
