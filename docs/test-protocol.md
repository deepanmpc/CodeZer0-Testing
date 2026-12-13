# Manual Test Execution Protocol - One-Page Checklist

Copy this checklist for every test case. Source: AGENTS.md section 6. Order matters.

## Once before the first case

- [ ] Fill `docs/environment.md` (OS, VS Code, Code0 version, Python, repo URLs, pinned commit,
      log locations, clean-profile command, date).
- [ ] Run `python tools/h2_workflow.py status` and resolve every setup blocker.
- [ ] Run `python tools/h2_workflow.py plan`; use `out/h2_answer_plan.csv` and
      `out/h2_manual_plan.csv` as the execution checklist.
- [ ] Mirror the same values in the workbook **Environment** sheet.
- [ ] Confirm the case's repo and pinned commit match `PINNED_COMMIT.txt`.
- [ ] Prepare a clean profile when the case states it:
      `code --user-data-dir <new dir> --extensions-dir <new dir>`
- [ ] Start the recording method the case needs: screen recording for timing/flow cases, otherwise
      a screenshot per step.

## Per test case

- [ ] **1. Preconditions** - set up exactly as written in the case.
- [ ] **2. Execute** - follow the steps exactly; write down every deviation.
- [ ] **3. AI-answer cases** - ask the question **5 times**, one new chat per run (unless the case
      is a follow-up case), save each answer, then run the scorer (when implemented).
- [ ] **4. Evidence** - save files using the naming convention below.
- [ ] **5. Record** - enter Actual Result, Status (`Not Run` / `Pass` / `Fail` / `Blocked`),
      evidence file names, run timestamp, Code0 version, repo and pinned commit.
- [ ] **6. Failure path** - apply the reproduction rule and check the logs (below).
- [ ] **7. Confirmed failure** - create `BUG-NNN` from `docs/bug-template.md` and link the TC.
- [ ] **8. Non-defects** - log usability notes / observations in `notes.md` instead of the bug list.

## 5-run procedure for AI answers

1. Use the exact wording of the test data/question; do not paraphrase between runs.
2. Start a **new chat for every run**, except follow-up cases where the chain itself is under test.
3. Save the raw answer unedited to `answers/<TC-ID>_run<N>.txt` (`N` = 1..5).
4. Run `python tools/h2_workflow.py check` after the planned runs, then
   `python tools/h2_workflow.py score`. Record the verdict (Right / Wrong / Partial)
   and which required facts were missing or hallucinated. The scorer output is
   candidate evidence only; confirm it against the source and Code0 logs.
5. Keep the five files as evidence; never overwrite them with a later Code0 version.

## Evidence naming convention

| Evidence | Pattern |
|---|---|
| Raw answers | `answers/<TC-ID>_run<N>.txt` |
| Screenshot | `evidence/TC-<AREA>-<NN>_<short-slug>.png` |
| Recording | `evidence/TC-<AREA>-<NN>_<short-slug>.mp4` |
| Bug screenshot/recording | `evidence/BUG-<NNN>_<short-slug>.png` / `.mp4` |
| Log excerpt | `evidence/TC-<AREA>-<NN>_code0-log.txt` |

Use lowercase slugs without spaces. Recordings (`*.mp4`) are gitignored; screenshots are committed.
Never include tokens, credentials or personal data in any evidence file.

## Reproduction rule (repro-3x)

- **Deterministic** failures count as reproducible from the first observation.
- Otherwise, retry a failure **3 more times** (5 attempts total).
- The defect is reproducible when it occurs in **at least 3 of 5** attempts.
- If it occurs fewer than 3 times, downgrade it to an observation, log it in `notes.md`, and say so
  in the retest notes.
- Every attempt keeps its own evidence; note attempt number and timestamp.

## Logs to check on failure

- Output panel - channel **Code0**.
- Help -> **Toggle Developer Tools** -> Console.
- Command Palette -> **Developer: Show Logs...** (Extension Host).
- Extension host log path is recorded in `docs/environment.md`.

## After any change

A new Code0 version, settings change or environment change triggers:

- [ ] Re-run the failed case.
- [ ] Re-run the regression set (8 core cases tagged `REG`).
- [ ] Update statuses and log the run in the workbook **Retest** sheet.
- [ ] Record the new Code0 version in every touched row.
