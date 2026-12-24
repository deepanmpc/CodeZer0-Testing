# Code0 QA Assessment

**Software Test Engineer Intern, Frigga Cloud Labs** · Prepared by Deepan Chandrasekaran

The product under test is the **Code0 VS Code extension**. The repositories opened in VS Code are test environments only.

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
| Answer-based cases executed | 24 (14 Pass, 10 Fail) |
| Manual cases not yet executed | 12 (5 installation, 4 error handling, 2 usability, 1 dependency) |
| Scored answer runs | 108 |
| Strict accuracy | 60.2% |
| Mean stability across repeated runs | 90.3% |

## Findings under review

These are candidates and have not been filed as defects.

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
[docs/ANALYSIS.md](docs/ANALYSIS.md) (figures and analysis) ·
[docs/code0-reflection.md](docs/code0-reflection.md) · [docs/TOOLS.md](docs/TOOLS.md).

## Method

Each answer-based question was asked repeatedly and scored against expected facts checked in the source code. A defect is filed only when it reproduces in at least 3 of 5 attempts, or deterministically, and contradicts evidence.
