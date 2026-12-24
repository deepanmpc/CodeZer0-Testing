# Code0 QA Assessment

**Software Test Engineer Intern, Frigga Cloud Labs** · Prepared by Deepan Chandrasekaran

The product under test is the **Code0 VS Code extension** (version 2.3.2).
The repositories opened in VS Code are test environments only.

## Submission requirements and where to find them

| Requirement | Where it is | Status |
|---|---|---|
| Environment and setup report | [submission/Environment_and_Setup_Report.md](submission/Environment_and_Setup_Report.md) | Done |
| Selected GitHub repository link | [huggingface/smolagents at cc46784](https://github.com/huggingface/smolagents/tree/cc4678498680a31d22755137c40b4d62e78c2ff1) (test environment) and [oracle-repo](oracle-repo/) (known answers) | Done |
| At least 25 meaningful test cases | [out/QA_Workbook.xlsx](out/QA_Workbook.xlsx) — 36 cases | Done |
| Scenario coverage matrix | [submission/Coverage_Matrix.md](submission/Coverage_Matrix.md) — scenarios S1 to S8 | Done for executed cases |
| Individual bug reports for confirmed defects | [submission/Bug_Reports_Index.md](submission/Bug_Reports_Index.md) — 0 bugs filed, 3 candidates under review | Open |
| Screenshots or recordings | [evidence/](evidence/) and [submission/Evidence_Index.md](submission/Evidence_Index.md) | Done for executed cases |
| Code0 usage reflection with 3–5 examples | [docs/code0-reflection.md](docs/code0-reflection.md) — 5 examples, summary below | Done |
| Excel or Google Sheets for cases and bugs, PDF or Google Docs for documents | Workbook: `out/QA_Workbook.xlsx`. Reports: [submission/Final_Report.md](submission/Final_Report.md) and Word copies in [submission/docx/](submission/docx/) | PDF files not made yet |

## Environment

| Item | Value |
|---|---|
| Code0 | 2.3.2 |
| VS Code | 1.145.0 |
| OS | macOS 27.2.1 (arm64) |
| Test repository | [huggingface/smolagents at cc46784](https://github.com/huggingface/smolagents/tree/cc4678498680a31d22755137c40b4d62e78c2ff1) |
| Controlled repository | [oracle-repo](oracle-repo/), a small project with known answers |

## Status

| Metric | Result |
|---|---|
| Test cases designed | 36 |
| Cases with a result | 24 (14 Pass, 10 Fail) |
| Cases with no result yet | 12 (5 installation, 4 error handling, 2 usability, 1 dependency) |
| Scored answer runs | 108 |
| Strict accuracy | 60.2% (65 of 108 runs fully correct) |
| Mean stability across repeated runs | 90.3% |

Strict accuracy counts only runs where every expected fact is present.
A partial answer does not count as correct.

## Code0 usage examples (summary of the reflection)

Each example records what I tested, what I expected and what I checked in the source code.

| # | Case | What I tested | Expected | What Code0 did | What I checked myself |
|---|---|---|---|---|---|
| 1 | TC-REPO-01 | Which file runs `python -m smolagents` and which function it calls | `__main__.py`, `cli.py`, `main` | Correct in 5 of 5 runs | Read `__main__.py` and `cli.py` at the pinned commit |
| 2 | TC-XFILE-01 | Which modules import `FinalAnswerStep`, production files only | `agents.py` and `gradio_ui.py` only | Right modules, but it also listed 2 test modules in 5 of 5 runs | Searched `FinalAnswerStep` in the pinned source |
| 3 | TC-FUP-01 to 03 | Three linked follow-up questions in one chat | Each step keeps the facts from the earlier step | Steps 1 and 3 correct; step 2 had all facts but the scorer marked the saved text as a fail | Read `cli.py` and `models.py` |
| 4 | TC-INS-02 | Sign-in flow in a clean profile | Panel shows signed in after browser sign-in | Safari said "all set" but the panel stayed signed out; Brave worked | Screenshots of the prompt and the Brave state |
| 5 | TC-USA-01 | Time to find and open Code0 | Under 3 actions and 60 s | Panel open in 4 s, 17 Code Zero commands listed | Stopwatch and screenshots |

Full text with evidence links: [docs/code0-reflection.md](docs/code0-reflection.md)

## Findings under review

These are candidates and have not been filed as defects.
None has reached the 3 of 5 rule in the Method section.

| ID | Finding | Reproduced |
|---|---|---|
| BUG-001 | Safari sign-in reports success, but the Code0 panel stays signed out. Signing in with Brave works. | 1 of 5 |
| TC-XFILE-01 | Answers include test modules although the question asks for production modules only. | 5 of 5 |
| TC-FILE-01 | The shared base class is correct, but its defining file is rarely cited. | Cited in 1 of 5 |

## Where to look

| Item | Location |
|---|---|
| Test cases workbook | [out/QA_Workbook.xlsx](out/QA_Workbook.xlsx) |
| Raw Code0 answers | [answers/](answers/) |
| Screenshots | [evidence/](evidence/) |
| Code0 usage reflection | [docs/code0-reflection.md](docs/code0-reflection.md) |
| Ground truth for the test repository | [real-truth/](real-truth/) |
| Scoring and verification scripts | [tools/](tools/) |

More detail: [submission/](submission/) (reports, coverage matrix, evidence index) ·
[docs/ANALYSIS.md](docs/ANALYSIS.md) (figures and analysis) · [docs/TOOLS.md](docs/TOOLS.md).

## Method

Each answer-based question was asked repeatedly and scored against expected facts checked in the source code.
A defect is filed only when it reproduces in at least 3 of 5 attempts, or deterministically, and contradicts evidence.
