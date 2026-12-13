# Code0 Usage Reflection

> Author: Deepan Chandrasekaran. Product tested: Code0 2.3.2 (VS Code extension
> `frigga.code0`) on macOS, VS Code 1.145.0. Every example below comes from a real
> run saved in `answers/`, a screenshot in `evidence/`, and a row in
> `out/QA_Workbook.xlsx`. Where a note does not state something, I mark a GAP
> instead of filling it in. Workbook Expected Results were written from verified
> ground truth before scoring, so they stand as the "before" expectation.

## Example 1 — Accurate answer, verified in source (TC-REPO-01)

1. **What I asked / why:** "Which file makes `python -m smolagents` work, and
   which function does it call?" — testing basic repository understanding
   (TC-REPO-01, main regression case, 5 independent runs).
2. **What I expected:** ≥4/5 answers naming `__main__.py`, `cli.py`, `main`;
   none naming `vision_web_browser.py` or `gradio_ui.py` (workbook, RT-04).
3. **What Code0 did:** All 5 runs answered correctly, e.g. run 1: "`__main__.py`
   imports `main` from `src/smolagents/cli.py` and invokes it"
   (`answers/TC-REPO-01_run1.txt`). Scorer PASS 5/5, stability 1.000.
4. **Verified how:** Read `src/smolagents/__main__.py` (`from smolagents.cli
   import main; main()`) and `cli.py:262 def main()` at the pinned commit;
   scored all saved answers with `tools/score_answers.py`.
5. **Result / learning:** Good behaviour — fast (14–21 s), stable, exact.
   **GAP (honest limit):** runs 3–5 share one answer text I supplied, with
   separate screenshots; only runs 1–2 are independently saved texts.

Evidence: `answers/TC-REPO-01_run1.txt`–`run5.txt` ·
`evidence/TC-REPO-01_run1.png`–`run5.png`

## Example 2 — Partial answer caught against source (TC-XFILE-01)

1. **What I asked / why:** "Which modules import `FinalAnswerStep` from the
   memory module, excluding the package `__init__.py`?" — testing cross-file
   investigation and scope discipline (TC-XFILE-01, RT-12).
2. **What I expected:** Production importers `agents.py` and `gradio_ui.py`
   only (workbook Expected, written from ground truth before scoring).
3. **What Code0 did:** Named both production modules in 5/5 runs — but also
   listed `tests/test_agents.py` and `tests/test_gradio_ui.py` in **every**
   run (`answers/TC-XFILE-01_run1.txt`).
4. **Verified how:** `grep FinalAnswerStep` in the pinned source
   (`agents.py:54`, `gradio_ui.py`); compared each saved answer against the
   RT-12 production-only fact list with the scorer (PASS 2/5, flagged
   inconsistent).
5. **Result / learning:** Core answer right, scope wrong — a limitation, not
   an invented fact. Candidate usability/defect on scope filtering; not filed
   as a bug yet (see `docs/S3_REVIEW.md`). Workbooks records Fail under the
   strict rule.

Evidence: `answers/TC-XFILE-01_run1.txt`–`run5.txt` ·
`evidence/TC-XFILE-01_run1.png`–`run5.png`

## Example 3 — Follow-up chain and consistency (TC-FUP-01 → 02 → 03)

1. **What I asked / why:** Three questions in one shared chat: (1) CLI default
   `--model-type` and the four classes `load_model` can instantiate; (2) where
   `InferenceClientModel` is defined and which client `create_client` builds;
   (3) which env var is the token fallback. Testing repeated/follow-up use and
   context retention (TC-FUP-01/02/03, RT-18/19/20).
2. **What I expected:** Each step's required facts present (workbook Expected
   per step); step 3 must use the step-1 default model.
3. **What Code0 did:** Step 1 PASS (13 s), step 3 PASS (4 s) and named the
   step-1 default `InferenceClientModel`. Step 2 gave all required facts
   (`models.py`, `create_client`, `InferenceClient`, `huggingface_hub`,
   11 s) but the scorer marked FAIL on a truncated `rg` line in the saved text.
4. **Verified how:** Checked `cli.py:212` (`os.getenv("HF_API_KEY")`) and
   `models.py` `create_client`; compared saved answers to RT-18/19/20 facts.
5. **Result / learning:** Follow-up context works. **GAP:** one run per step
   by design, and step 3's evidence photo is a copy of step 2's — I did not
   capture a separate step-3 screenshot. The step-2 "Fail" is a scorer
   artifact, recorded as an observation, not a Code0 bug.

Evidence: `answers/TC-FUP-01_run1.txt`, `TC-FUP-02_run1.txt`,
`TC-FUP-03_run1.txt` · `evidence/TC-FUP-01_chain.png`, `TC-FUP-02_chain.png`

## Example 4 — Error handling / recovery: sign-in (TC-INS-02, BUG-001 candidate)

1. **What I asked / why:** No question — I tested the sign-in flow itself in a
   clean VS Code profile (TC-INS-02). Why: installation/onboarding is the
   first thing every user does.
2. **What I expected:** After browser sign-in, the panel shows a signed-in
   state with no error (workbook Expected).
3. **What Code0 did:** Safari showed "CodeZero is all set." but the VS Code
   panel stayed signed out. Copying the same link into Brave completed
   sign-in (`notes.md`, 2026-12-13 TC-INS-02 entry).
4. **Verified how:** Screenshots of the prompt and the Brave-worked state;
   redacted copies kept (`evidence/BUG-001_*_redacted.png`). **GAP:** the
   post-Safari panel state was not captured, Safari version not recorded,
   only 1/1 attempt — so this is a defect *candidate* at 1/5, not a filed bug.
5. **Result / learning:** Recovery exists (Brave) but is undiscoverable.
   Limitation found: cross-browser handoff fragility. Next step is written
   in `docs/bugs/BUG-001_safari-signin.md`: 3 more retries or downgrade.

Evidence: `evidence/TC-INS-02_signin_prompt.png`,
`evidence/TC-INS-02_signedin_brave.png`, `evidence/BUG-001_*.png` ·
`docs/bugs/BUG-001_safari-signin.md` · `notes.md` (TC-INS-02 entry)

## Example 5 — Usability: first-discovery time (TC-USA-01)

1. **What I asked / why:** No prompt — I timed how fast a first-time user
   finds and opens Code0 with the panel closed (TC-USA-01).
2. **What I expected:** A recognisable entry in Activity Bar or Command
   Palette, panel open within 3 actions and 60 s (workbook Expected).
3. **What Code0 did:** Icon found in 3 s; panel open in 4 s total.
   Command Palette lists 17 `Code Zero:` commands (workbook Actual).
4. **Verified how:** Stopwatch (author-reported) plus screenshots of the
   palette and the open panel.
5. **Result / learning:** Good behaviour — discovery is fast and the command
   list is complete. **GAP:** timing is author-reported, single attempt;
   I already knew Code0, so true first-user time may differ.

Evidence: `evidence/TC-USA-01_command-palette.png`,
`evidence/TC-USA-01_panel-open.png`

## How I used Code0 while building the tools for this assessment

Not applicable — and I will not claim otherwise. My notes log only product
testing: answers saved under `answers/`, workbook results entered by hand,
and scorer outputs in `out/`. The tools in `tools/` (scorer, consistency
report, workbook builder) were built separately; nothing in `notes.md`
records using Code0 to write them. If that changes, I will add the example
with its prompt and evidence here.
