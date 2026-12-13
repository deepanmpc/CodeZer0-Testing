# Code0 QA Assessment: Software Test Engineer Intern (Frigga Cloud Labs)

Prepared by **Deepan Chandrasekaran** · [github.com/deepanmpc](https://github.com/deepanmpc) · [LinkedIn](https://www.linkedin.com/in/deepanmpc) · 2300032731cse3@gmail.com
Date submitted: 2026-12-13 · Tested: **Code0 VS Code extension v2.3.2** on macOS 27.2.1 arm64, VS Code 1.145.0

This repository is my submission for the Practical QA Assessment. **The product under test is Code0.** The repositories I opened in VS Code are test environments only; every finding below is about Code0, not about those repositories.

## Where to find everything

| Required item | Location |
|---|---|
| Environment and setup report | [submission/Environment_and_Setup_Report.md](submission/Environment_and_Setup_Report.md) · Word source: [submission/docx/01_Environment_and_Setup_Report.docx](submission/docx/01_Environment_and_Setup_Report.docx) — convert to PDF in Word or Google Docs |
| Test cases workbook (Excel) and Google Sheet | [submission/QA_Workbook.xlsx](submission/QA_Workbook.xlsx) · Google Sheet: upload this file to Google Sheets, set "Anyone with the link: Viewer", and paste the link here — no shared Sheet link exists yet |
| Scenario coverage matrix | [submission/Coverage_Matrix.md](submission/Coverage_Matrix.md) · sheet "Coverage Matrix" in the workbook (blank at audit date; the markdown file is the recomputed count) · also in the final report |
| Individual bug reports | [submission/Bug_Reports_Index.md](submission/Bug_Reports_Index.md) · detail: [docs/bugs/BUG-001_safari-signin.md](docs/bugs/BUG-001_safari-signin.md) |
| Screenshots and recordings | [evidence/](evidence/) · index: [submission/Evidence_Index.md](submission/Evidence_Index.md) |
| Code0 usage reflection (examples) | [submission/Code0_Usage_Reflection.md](submission/Code0_Usage_Reflection.md) · Word source: [submission/docx/06_Code0_Usage_Reflection.docx](submission/docx/06_Code0_Usage_Reflection.docx) |
| Final QA report with analysis | [submission/Final_Report.md](submission/Final_Report.md) · Word source: [submission/docx/07_Final_QA_Report.docx](submission/docx/07_Final_QA_Report.docx) |
| GitHub repository used as test environment | [huggingface/smolagents @ cc4678498680a31d22755137c40b4d62e78c2ff1](https://github.com/huggingface/smolagents/tree/cc4678498680a31d22755137c40b4d62e78c2ff1) (pinned commit; see PINNED_COMMIT.txt) |

Audit trail: [email traceability](docs/EMAIL_TRACEABILITY.md) · [evidence audit](docs/S4_EVIDENCE_AUDIT.md) · [test-case and bug review](docs/S3_REVIEW.md) · [analysis](docs/ANALYSIS.md) · [charts](docs/charts/accuracy_by_category.png)

## Results at a glance

All numbers are produced by `tools/` from the workbook and answer files. Nothing here is typed by hand.

| Metric | Value |
|---|---|
| Test cases | 36 (Pass 14 · Fail 10 · Blocked 0 · Not Run 12) |
| Scenarios covered | 8 of 8 (S1 8 · S2 5 · S3 5 · S4 4 · S5 4 · S6 3 · S7 3 · S8 4 cases; see Coverage Matrix) |
| Confirmed defects | 0 (S1 0 · S2 0 · S3 0 · S4 0) |
| Usability improvements / feature requests / observations | 0 / 0 / 0 filed — BUG-001 is an observation and defect candidate, not filed (1/5 reproduction) |
| AI-answer accuracy against ground truth (5 runs per question) | 60.2% strict scorer PASS (108 runs: oracle repo 82.2%, real repo 44.4%) |
| Answer consistency across runs | 90.3% mean stability (5 cases flagged inconsistent) |
| Hallucinated file/function references | 5 of 108 runs (4.6%, 10 mentions; TC-REPO-04 2, TC-FILE-01 1, TC-FUP-02 1, TC-FUP-04 1) |

### Top findings
1. **BUG-001 (candidate, not filed)**: Safari sign-in shows success ("CodeZero is all set.") but the Code0 panel stays signed out; copying the link into Brave works. Reproduces 1/5 so far; severity not assigned (draft: S2/P2 if confirmed at 3/5). → [report detail](docs/bugs/BUG-001_safari-signin.md)
2. **TC-XFILE-01**: cross-file answers name the right production modules but also list `tests/test_agents.py` and `tests/test_gradio_ui.py` in 5/5 runs although the scope was production modules only. → [review](docs/S3_REVIEW.md)
3. **TC-FILE-01**: correct shared base class (`MultiStepAgent`, abstract via `ABC`) in 5/5 runs, but the defining file `agents.py` is cited in only 1/5 runs. → [review](docs/S3_REVIEW.md)

The other 7 Fail cases are documented scorer artefacts or strict-string
wording issues, not Code0 defects — see [docs/ANALYSIS.md §7](docs/ANALYSIS.md).

## What was tested

The eight scenarios from the brief: installation and onboarding, repository understanding, file and function investigation, cross-file and module investigation, dependency and relationship investigation, repeated and follow-up questions, response consistency and accuracy against the source, and error handling and recovery. Each has at least 3 test cases (S1 8, S6/S7 3 each) with expected result, actual result and status. Retesting and regression results are in the "Retest & Regression" sheet.

## Method

- **Manual execution** of every case from stated preconditions, with screenshots or recordings. Answer-based cases were asked **5 times** (new chat each time) and saved in `answers/`.
- **Ground truth.** A small planted-facts project (`oracle-repo`, also published at [code0-oracle-repo](https://github.com/deepanmpc/code0-oracle-repo)) with provable answers, plus author-verified facts for the real repository (`real-truth/`). Answers are scored by `tools/score_answers.py`; a failing score is only a candidate finding until I confirm it against the source.
- **Bug rule.** A defect is reported only if it reproduces (at least 3 of 5 attempts, or deterministically) and contradicts evidence. Other oddities are logged as observations, usability improvements or feature requests.
- **Automation.** UI automation was assessed in [docs/automation-feasibility.md](docs/automation-feasibility.md) and not used: the CDP spike was not run, so no claim is made that Code0's UI is automatable. What did run: the non-UI harness (`tools/h2_workflow.py`), the scorer, the consistency report, and the analysis and check scripts.
- **AI-assisted tooling.** An AI coding assistant (Freebuff/Codebuff agents) helped build and document the supporting scripts in `tools/` and check the submission; it cannot run Code0, and I did not use Code0 to build these tools. All test execution, evidence and bug decisions were done by me.

## Reproduce the analysis

```
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python tools/check_submission.py      # completeness check of the workbook
python tools/analysis.py              # recomputes every number above
```

Tool reference and per-tool commands: [docs/TOOLS.md](docs/TOOLS.md).

## Repository map

```
submission/   reviewer-facing deliverables (workbook, reports, bug reports)
evidence/     screenshots and recordings, named TC-AREA-NN_stepN / BUG-NNN_reproN
answers/      raw Code0 answers per run (<TC-ID>_run<N>.txt)
docs/         environment, protocol, severity rubric, analysis, reflection
tools/        scoring, verification and reporting scripts
oracle-repo/  planted-facts test project (ground truth)
real-truth/   author-verified facts for the real test repository
```

The cloned repository under test is **not** stored here; clone it with the commands in `PINNED_COMMIT.txt`.

## Known gaps (stated plainly)

- 12 cases are still Not Run, including all 4 error-handling cases and all 5 installation cases. Run them, or mark them Blocked with a written reason.
- 0 bugs are filed. BUG-001 needs 3 more reproduction attempts before filing; if it does not reach 3/5, close it as an observation.
- The workbook "Coverage Matrix" sheet and "Retest & Regression" sheet are blank; recomputed counts are in `submission/Coverage_Matrix.md`. No fix was applied to retest against.
- No PDFs and no shared Google Sheet link yet. The `.xlsx` and `.docx` sources above are the reviewer copies; convert and upload before sending.
- Screenshots in `evidence/` show my email in the Code0 profile panel; redaction decision is open (see `docs/S4_EVIDENCE_AUDIT.md`).
- `test-repo/` is currently tracked in git (135 files). Removing it from tracking is proposed and waiting for the author's decision. Until then, re-clone it with the commands in `PINNED_COMMIT.txt`.
