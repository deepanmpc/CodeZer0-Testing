# Email Traceability — Frigga Code0 QA Assessment

Audit date: 2026-12-13. Source: the Frigga Cloud assessment email (Arushi Sharma).
This file maps **every** email bullet to the file, sheet or row that satisfies it.
Status: ✅ satisfied · ⚠ partial · ❌ missing.
Machine check: `python tools/check_submission.py` (exit 1 = FAIL present).

Facts used below (read from the workbook on 2026-12-13):
36 cases · Pass 14 · Fail 10 · Not Run 12 · Blocked 0 · Bugs sheet 0 rows ·
Retest sheet 0 rows · Coverage Matrix numbers blank · evidence PNGs 112 in `evidence/`.

## 1. Setup and exploration (email §1 — 7 items)

| Email requirement | Where it is satisfied | Evidence present? | Status | What the author must do |
|---|---|---|---|---|
| 1. Install Visual Studio Code | `docs/environment.md`; workbook `Environment` sheet (VS Code 1.145.0) | Yes — marketplace screenshot `evidence/TC-INS-01_marketplace.png` | ⚠ | Record the install date/method if the reviewer asks; version is recorded |
| 2. Install Code0 extension from the given link | `docs/environment.md` (2.3.2, `frigga.code0`); `answers/` + `evidence/` runs used it | Yes — extension panel in evidence photos | ✅ | None |
| 3. Complete onboarding and authentication | Partially: signed-in state proven; BUG-001 draft describes the Safari handoff | Yes — `evidence/TC-INS-02_*` | ⚠ | Run TC-INS-02 fully (step titles, signed-in indicator) or mark Blocked with reason |
| 4. Select a public GitHub repo | `docs/environment.md`; `README.md`; `PINNED_COMMIT.txt` (smolagents + oracle shoplite) | Yes | ✅ | None |
| 5. Open the selected repo in VS Code | Run records in `answers/`, `evidence/`, workbook `Notes` per case | Yes — photos show the repos in VS Code | ✅ | None |
| 6. Use Code0 to explore structure, files, modules, relationships | TC-REPO-*, TC-FILE-*, TC-XFILE-*, TC-DEP-* cases; 108 saved answers | Yes — `answers/*.txt`, `evidence/*.png` | ✅ | None |
| 7. Record environment: OS, VS Code version, Code0 version (+ repo, commit) | `docs/environment.md`; workbook `Environment` sheet (20 keys) | Yes | ⚠ | The 4 log-location keys are empty (see §7 below) |

## 2. Functional scenarios (email §2 — 8 scenarios, expected/actual/result each)

| Email requirement | Where it is satisfied | Evidence present? | Status | What the author must do |
|---|---|---|---|---|
| S1 Installation and onboarding | TC-INS-01..05, TC-USA-01..03 (8 cases) | Partial — only TC-USA-01 has a Pass + evidence | ❌ | 7 of 8 are `Not Run`. Run them or mark Blocked with reasons |
| S2 Repository understanding | TC-REPO-01..05 (5 cases) | Yes — answers + photos | ✅ | Author decisions remain on TC-REPO-04/05 scorer strictness (§6) |
| S3 File and function investigation | TC-FILE-01..05 (5 cases) | Yes | ✅ | None |
| S4 Cross-file and module investigation | TC-XFILE-01..05 (5 cases; TC-XFILE-03 sits under S7) | Yes | ✅ | None |
| S5 Dependency and relationship investigation | TC-DEP-01..04 (4 cases) | Partial — TC-DEP-02 not recorded | ⚠ | Record TC-DEP-02 after the RT-17 author decision |
| S6 Repeated and follow-up questions | TC-FUP-01..03 (3 cases) | Yes | ✅ | TC-FUP-02 Fail is a scorer text-extraction artifact (see Notes) — author to confirm wording |
| S7 Consistency and accuracy vs source | TC-FUP-04, TC-FUP-05, TC-XFILE-03 (3 cases) + scorer/consistency CSVs in `out/` | Yes | ⚠ | Author decisions on TC-REPO-04, TC-FUP-05, TC-REPO-05 exact-string scoring |
| S8 Error handling and recovery | TC-ERR-01..04 (4 cases) | **No — all 4 `Not Run`, no evidence** | ❌ | Run all 4 ERR cases. This scenario is completely untested |

Each addressed case carries Expected Result, Actual Result and Status in the
`Test Cases` sheet. The 12 `Not Run` cases have empty Actual Result — the checker FAILs them.

## 3. Test cases: minimum, categories, fields (email §3)

| Email requirement | Where it is satisfied | Evidence present? | Status | What the author must do |
|---|---|---|---|---|
| ≥ 25 meaningful cases | Workbook `Test Cases`: **36 cases** | Yes | ✅ | None |
| Category: installation and configuration | TC-INS-* (Area INS, Type Workflow) | Partial — cases exist, not run | ⚠ | Run TC-INS-* |
| Category: core functionality | Type = Functional (15 cases) | Yes | ✅ | None |
| Category: usability | TC-USA-* (Type Usability, 3 cases) | Partial — TC-USA-01 Pass only | ⚠ | Run TC-USA-02 (empty-input step) and TC-USA-03 (keyboard/themes evidence) |
| Category: reliability | Type = Reliability (5 cases) | Yes | ✅ | None |
| Category: error handling | TC-ERR-* + TC-INS-03 (Type Error, 5 cases) | **No — none run** | ❌ | Run the ERR set |
| Category: different user workflows | Type = Workflow (8 cases) | Partial | ⚠ | Run the INS/USA workflow cases |
| Per-case field 1: Test Case ID | `Test Cases` col A (TC-<AREA>-<NN>) | Yes | ✅ | None |
| Per-case field 2: Test Scenario | `Scenario` + `Scenario Key` columns | Yes | ✅ | None |
| Per-case field 3: Preconditions | `Preconditions` column, filled on all 36 | Yes | ✅ | None |
| Per-case field 4: Test Steps | `Test Steps` column, filled on all 36 | Yes | ✅ | None |
| Per-case field 5: Expected Result | `Expected Result` column, filled on all 36 | Yes | ✅ | None |
| Per-case field 6: Actual Result | Filled on 24 Pass/Fail cases; empty on 12 Not Run | Partial | ❌ | Fill by running the 12 cases (or Blocked + reason) |
| Per-case field 7: Status (Pass/Fail/Blocked) | `Status` column; values now Pass/Fail/Not Run | Partial | ❌ | No `Not Run` may remain; use Blocked only with a written reason |

## 4. Bugs (email §4 — 9 fields + classification distinction)

| Email requirement | Where it is satisfied | Evidence present? | Status | What the author must do |
|---|---|---|---|---|
| Bug ID and title | `docs/bugs/BUG-001_safari-signin.md` (draft); workbook `Bugs` sheet is **empty** | Draft only | ❌ | Confirm at 3/5 repro, then file into the Bugs sheet |
| Description | BUG-001 draft §Description | Yes (draft) | ⚠ | Finalise after repro retries |
| Environment details | BUG-001 draft §Environment; `docs/environment.md` | Yes (draft) | ⚠ | Record Safari version (missing) |
| Steps to reproduce | BUG-001 draft steps 1–6 | Yes (draft) | ⚠ | Re-run 3 more times from signed-out state |
| Expected Result | BUG-001 draft §Expected | Yes (draft) | ⚠ | None beyond filing |
| Actual Result | BUG-001 draft §Actual (VS Code state not captured) | Partial | ⚠ | Capture the post-Safari VS Code screenshot + logs |
| Severity **and** Priority | Draft says "Not assigned — candidate only" | No | ❌ | Assign after confirmation (draft suggests S2/P2; author decides) |
| Screenshots/recordings as evidence | `evidence/TC-INS-02_*`, `evidence/BUG-001_*` (redacted) | Yes | ✅ | Keep redacted copies only |
| Reproducibility (attempt count) | Draft: 1/5 — below the 3/5 filing rule in QA_AGENTS.md §2 | Partial | ❌ | 3 more attempts + 1 confirmation before any filing |
| Distinguish defect / usability improvement / feature request | Template in `docs/bug-template.md`; QA_AGENTS.md §2 classification list | Yes (method) | ⚠ | Apply per finding; AI-wording issues stay Observations, not defects |
| Individual report per confirmed defect | Only 1 draft exists; 0 filed | No | ❌ | File BUG-001 if confirmed; for each of the 10 Fail cases decide bug vs observation in writing |

## 5. Retesting and regression (email §5)

| Email requirement | Where it is satisfied | Evidence present? | Status | What the author must do |
|---|---|---|---|---|
| Repeat original reproduction steps | Workbook `Retest & Regression` sheet — **0 rows** | No | ❌ | Log each retest with date + Code0 version |
| Verify whether the issue is resolved | — | No | ❌ | Same |
| Relevant regression checks | Regression set defined in QA_AGENTS.md §6 (8 REG cases) | No records | ❌ | Re-run REG set after any env/Code0 change |
| Update test results accordingly | — | No | ❌ | Update Status/Actual after each retest |

## 6. Cross-cutting email statements

| Email requirement | Where it is satisfied | Evidence present? | Status | What the author must do |
|---|---|---|---|---|
| "Repo is only a test environment; test Code0, not the repo" | `README.md` purpose text; QA_AGENTS.md §1/§5A | Yes | ✅ | None |
| "Do not report every unexpected AI response as a bug" | QA_AGENTS.md §2 rule 3; classification in `docs/severity-rubric.md` | Yes (method) | ✅ | Apply it to the 4 undecided scorer cases (TC-DEP-02, TC-REPO-04, TC-FUP-05, TC-REPO-05) |
| Code0 usage reflection: 3–5 examples (tested / expected / independently verified) | `docs/code0-reflection.md` — template exists, **all 5 examples blank** | No | ❌ | Write 3–5 real examples from your runs (author-only task) |
| 72-hour deadline from email receipt | Workbook/evidence dates: 2026-12-13 | Receipt date not recorded in repo | ⚠ | Confirm your submission date is within 72 h of the email; state it in the final report |

## 7. Submission items (email "Submission Requirements" — 7 items)

| Email requirement | Where it is satisfied | Evidence present? | Status | What the author must do |
|---|---|---|---|---|
| 1. Environment and setup report | `docs/environment.md` + workbook `Environment` sheet | Yes | ⚠ | Fill the 4 empty log-location keys; export to PDF (see formats) |
| 2. GitHub repository link selected | `https://github.com/huggingface/smolagents` (+ oracle repo) in environment docs and `PINNED_COMMIT.txt` | Yes | ✅ | None |
| 3. ≥ 25 test cases | Workbook `Test Cases` (36) | Yes | ⚠ | Finish or Blocked-explain the 12 Not Run cases |
| 4. Scenario coverage matrix | Workbook `Coverage Matrix` sheet — rows exist, **all numbers blank** | No | ❌ | Fill/recompute counts (expected now: S1 8 cases/1 Pass/7 Not Run; S2 5/2/3; S3 5/3/2; S4 4/2/2; S5 4/3/0 +1 Not Run; S6 3/2/1; S7 3/1/2; S8 4/0/4) |
| 5. Individual bug reports for confirmed defects | 1 draft (BUG-001, unconfirmed); Bugs sheet empty | No | ❌ | Confirm or downgrade BUG-001; write bug-vs-observation reason for each Fail |
| 6. Screenshots or recordings | `evidence/` 112 PNGs + 108 answer files; no videos (email allows screenshots) | Yes | ✅ | None. Note: several evidence photos show the author's email in the Code0 profile panel — check `docs/` originals stay out of the submission |
| 7. Code0 usage reflection (3–5 examples) | `docs/code0-reflection.md` blank template | No | ❌ | Write it (see §6) |

## 8. Formats, deadline, grading weights

| Email requirement | Where it is satisfied | Evidence present? | Status | What the author must do |
|---|---|---|---|---|
| Excel/Google Sheets for cases + bugs | `out/QA_Workbook.xlsx` (7 sheets) | Yes | ✅ | Copy the final version to `submission/` (task S1, pending approval) |
| PDF/Google Docs supporting docs | No PDFs in the repo; `python-docx` available, `reportlab`/pandoc not installed | No | ❌ | Generate Environment report, bug reports, reflection and final report as PDF |
| 72-hour deadline | Evidence dated 2026-12-13 | Partial | ⚠ | As §6 |
| Grading: bug identification 25% | 0 filed bugs | No | ❌ | Biggest loss. See Top 10 |
| Grading: test case quality/coverage 20% | 36 designed, 24 executed | Partial | ⚠ | Execute the remaining 12 |
| Grading: reproduction + evidence 15% | Strong screenshots/answers; repro 1/5 on the only bug | Partial | ⚠ | Reach 3/5 on BUG-001; capture missing VS Code state |
| Grading: analytical skills 15% | Scorer + consistency reports exist; 4 author decisions open | Partial | ⚠ | Decide RT-17 scope and the 3 exact-string scorer cases; write reasons |
| Grading: workflow coverage 15% | 6 of 8 scenarios executed; S1 1/8, S8 0/4 | Partial | ❌ | Run INS and ERR sets |
| Grading: documentation quality 10% | README/QA_AGENTS.md strong; reflection + final report missing | Partial | ⚠ | Write reflection; build `submission/` (S1) |

## Top 10 gaps, ranked by grading weight

1. **0 confirmed bugs filed (25%).** Bugs sheet is empty; BUG-001 is a 1/5 draft.
   Fix: 3 more Safari retries → file at S2/P2 or downgrade to Observation. Also write a
   bug-vs-observation reason for each of the 10 Fail cases.
2. **Error handling scenario untested (15% workflow + 20% cases).** TC-ERR-01..04 all Not Run.
3. **Installation scenario 1 of 8 run (15% + 20%).** TC-INS-01..05 and TC-USA-02/03 Not Run.
4. **Retest & Regression sheet empty (email §5).** No repeat/verify/regression/update rows.
5. **Reflection blank (required submission item 7).** 3–5 examples must come from your real runs.
6. **Coverage Matrix numbers blank.** Recomputed counts are listed in §7 item 4 above.
7. **No PDFs.** Environment report, bug reports, reflection, final report must be exported.
8. **TC-DEP-02 undecided.** Scorer FAIL 5/5; RT-17 word choice is an author decision.
9. **Three exact-string scorer cases undecided** (TC-REPO-04, TC-FUP-05, TC-REPO-05):
   answers look right in meaning; scorer wants exact strings. Author decides, then update.
10. **Environment log paths empty** (4 keys) and **72 h receipt date not recorded**.
    Small, but the email asks for both.
