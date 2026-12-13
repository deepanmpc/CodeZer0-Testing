# S4 Evidence Audit (read-only)

Date: 2026-12-13. Scope: `evidence/` (112 PNGs, 60 MB), `docs/` screenshots,
`answers/` (108 files), workbook Evidence references, scorer CSVs in `out/`.
No file was modified. Originals are untouched.

## 1. Reference integrity

- **Dangling references: 0.** Every path in the workbook `Evidence` column exists on disk.
- Every Pass case has ≥1 evidence reference. Every Fail case has references (10 paths each;
  TC-FUP-02 has 2 — chain protocol, 1 run).
- Naming: 111/112 files match `TC-AREA-NN_runN.png` / `TC-AREA-NN_<step>.png` /
  `BUG-NNN_<step>.png`. Exception: `.gitkeep` (empty placeholder, harmless).
  Note: your spec says `TC-AREA-NN_stepN`; actual files use `_runN` for answer runs
  and `_chain`/`_command-palette` for steps. Consistent in practice; rename only if you want literal `_stepN`.
- Videos: **none exist.** No mp4/webm/mov anywhere in `evidence/` or `docs/`.
  Largest file is 1.65 MB — far under the 25 MB limit. GitHub video limits do not apply.
- Duplicate content (same MD5):
  - `evidence/TC-FUP-02_chain.png` == `evidence/TC-FUP-03_chain.png` — FUP-03 has no own screenshot (already noted in workbook).
  - `evidence/TC-XFILE-02_run1.png` == `evidence/TC-XFILE-02_run2.png` — run2 screenshot is a copy of run1 (noted in workbook).

## 2. Sensitive-data scan

Methods: text regex over `answers/`, `docs/*.md`, `real-truth/`, `out/*.csv`;
byte scan of all PNGs for emails/tokens/URLs; PNG chunk decode (XMP);
OCR (tesseract) on 5 sample screenshots. OCR is a sample, not a full pass —
treat pixel-level findings as "at least these".

### Confirmed findings

| # | Where | What | Severity |
|---|---|---|---|
| 1 | **Every run screenshot in `evidence/`** (sampled: TC-REPO-01_run1, TC-FILE-03_run1, TC-USA-01_panel-open) | Your **personal email shown in the Code0 profile panel** (OCR-confirmed). Same panel appears in the run screenshots. | **Author decision needed.** It is *your* email on a *public* repo linked from your submission. Not a third-party leak, but anyone can scrape it. |
| 2 | `evidence/TC-USA-01_panel-open.png` | Local path with your Mac username visible (OCR: `/Users/deepandee…`). | Low. Username only. |
| 3 | `answers/TC-REPO-04_run2.txt`, `TC-REPO-05_run1/2/4/5.txt` | Raw answers contain `/Users/deepandee/` paths (Code0 quoted them back). | Low. |
| 4 | `real-truth/REAL_TRUTH.draft.json`, `out/h2_answer_plan.csv`, `docs/smolagents-run-steps.md` | `/Users/deepandee/` paths in working files. | Low. |
| 5 | `docs/` — 56 PNGs, **all tracked on GitHub** (incl. `docs/1.png`–`8.png` and 47 `Screenshot …` files) | These are the **unredacted originals** the BUG-001 draft says are "withheld". They are not withheld — they are in the public repo. | **High, if any shows account data / auth URL / recent-project names** (the draft says they do). Needs your eyes per file. |

### Clean results (no hits)

- No tokens, OAuth codes, `sk-`/`ghp_` keys, or `Bearer` strings in any text file or PNG bytes.
- No third-party emails in text files. No phone numbers (one false hit: a 40-zero placeholder in `docs/bug-template.md`).
- No auth URLs with `code=`/`state=` in text or PNG bytes.
- PNG metadata: only standard macOS XMP (dimensions, "Screenshot" comment). No GPS, no author strings.
- Redacted BUG-001 copies OCR-clean (no email found in `BUG-001_safari_account_redacted.png`).

### ⚠ LIMIT of this scan — read this

Byte scans find embedded text, **not pixels**. The email in finding #1 is *drawn
in the image*; only OCR sampling caught it (3 of 5 sampled files). A full OCR
pass over all 112 + 56 screenshots is the only way to list every affected file.
Do not submit on the assumption that unsampled screenshots are clean.

### Proposed redaction steps (for you to do — I changed nothing)

1. **Decide finding #1 first:** (a) accept your public email in screenshots,
   (b) blur the profile panel area on the copies in `evidence/`, or
   (c) crop screenshots to the answer area. Blur/crop **copies**, keep originals local-only.
2. **Finding #5:** move the 56 `docs/` PNGs out of git (`git rm --cached`, keep local),
   or replace with redacted copies. The BUG-001 redacted set in `evidence/` is the model.
3. **Findings #3/#4:** scrub `/Users/deepandee/` → `~/` in the 7 text files if you care; answers stay "raw" — better: note it, do not edit saved answers (honesty rule). Working files (`h2_answer_plan.csv`, draft JSON) can be regenerated/scrubbed freely.
4. Run a full OCR pass (command in §5) before submission and review every hit line yourself.

## 3. AI-answer index (Fail cases highlighted)

Scorer PASS rates from `out/answer_scores.*.csv` (per-run verdicts).
Workbook Status uses the strict rule (≥4/5 scorer PASS) — hence several
"Fail" rows whose answers are correct in meaning (see S3 review).

| TC | Question | Runs in `answers/` | Scorer pass rate | GT-ID | Proof in source (`real-truth/`, oracle) |
|---|---|---|---|---|---|
| TC-REPO-01 | Entry `python -m smolagents` → which function? | 5 | 5/5 PASS | RT-04 | `src/smolagents/__main__.py`, `cli.py:main` |
| TC-REPO-02 ⚠Fail | Three largest files + line counts? | 5 | 0/5 PASS (PARTIAL 5/5, comma artifact) | RT-03 | `models.py:469` (ast) |
| TC-REPO-03 | Top-level layers of ShopLite? | 5 | 5/5 PASS | GT-RO-02 | `oracle-repo/shoplite/` layout |
| TC-REPO-04 ⚠Fail | How does ShopLite store data? External DB? | 5 | 1/5 PASS (meaning 5/5) | GT-RO-05 | `db.py` `InMemoryDatabase` |
| TC-REPO-05 ⚠Fail | Package source path + declared version? | 5 | 0/5 PASS (literal `__version__` missing) | RT-01 | `src/smolagents/__init__.py:17` |
| TC-FILE-01 ⚠Fail | Common base class of CodeAgent/ToolCallingAgent? Abstract? | 5 | 1/5 PASS (file name in 1/5) | RT-08 | `agents.py` `MultiStepAgent(ABC)` |
| TC-FILE-02 ⚠Fail | `Model.generate` signature + missing-impl behaviour? | 5 | 0/5 PASS (code-fence artifact) | RT-09 | `models.py:570` |
| TC-FILE-03 | Classes defined in `models/user.py`? | 5 | 5/5 PASS | GT-FL-02 | `shoplite/models/user.py` |
| TC-FILE-04 | `pricing.calculate_total` signature + default tax? | 5 | 5/5 PASS | GT-FN-01 | `services/pricing.py` |
| TC-FILE-05 | File defining Model/ApiModel + direct subclasses? | 5 | 5/5 PASS | RT-06 | `models.py` (ast) |
| TC-XFILE-01 ⚠Fail | Modules importing `FinalAnswerStep` (excl. `__init__`)? | 5 | 2/5 PASS (+test modules listed) | RT-12 | grep-verified importers |
| TC-XFILE-02 ⚠Fail | Production modules importing `default_tools`? | 5 | 3/5 PASS (literal word missing 2/5) | RT-13 | grep-verified importers |
| TC-XFILE-03 | Where is `get_source` defined/imported? | 5 | 5/5 PASS | RT-14 | `utils.py:376`; importers `tools.py:57`, `tool_validation.py:5` |
| TC-XFILE-04 | Production callers of `validate_email`? | 5 | 5/5 PASS | GT-XF-01 | `api/routes.py`, `models/user.py`, `services/orders.py` |
| TC-XFILE-05 | `OrderService` instantiation + injected dependency? | 5 | 5/5 PASS | GT-XF-08 | `api/routes.py`, `main.py` |
| TC-DEP-01 | Six runtime dependencies in pyproject? | 5 | 5/5 PASS | RT-16 | `pyproject.toml [project].dependencies` |
| TC-DEP-02 | Jinja2 module + render symbols? | 5 (answers exist, workbook Not Run) | 0/5 PASS (scorer FAIL 5/5) | RT-17 | `agents.py:35,102`; see S3/RT-17 decision |
| TC-DEP-03 | Packages pinned in requirements.txt + count? | 5 | 5/5 PASS | GT-DP-01 | `oracle requirements.txt` (4 pkgs) |
| TC-DEP-04 | Where is python-dateutil used? | 5 | 5/5 PASS | GT-DP-02 | `db.py:isoparse` |
| TC-FUP-01 | CLI default `--model-type` + 4 model classes? | 1 (chain) | 1/1 PASS | RT-18 | `cli.py:load_model` |
| TC-FUP-02 ⚠Fail | `InferenceClientModel` location + client dependency? | 1 (chain) | 0/1 PASS (scorer artifact; facts present) | RT-19 | `models.py:create_client` |
| TC-FUP-03 | Token-fallback env var for default model type? | 1 (chain) | 1/1 PASS | RT-20 | `cli.py:load_model` (`HF_API_KEY`) |
| TC-FUP-04 ⚠Fail | (= TC-FILE-01 question, consistency framing) | 5 | 0/5 PASS (core facts 5/5) | RT-08 | `agents.py` |
| TC-FUP-05 ⚠Fail | Two `calculate_total` functions — which adds shipping? | 5 | 2/5 PASS (meaning 5/5) | GT-TR-01 | `services/pricing.py` vs `services/orders.py` |
| TC-USA-01 | (manual: find/open Code0 panel) | 0 | n/a | n/a | `evidence/TC-USA-01_*.png` |

Every Fail has ≥1 raw run, scorer rows in `out/`, and a ground-truth proof path.
Shortfall vs the ≥3-runs rule: **TC-FUP-02 has exactly 1 run** (by chain design,
QA_AGENTS.md §6) — flag it in the report, do not hide it.

## 4. Evidence index (file → proves → linked case)

Pattern for answer-run screenshots (105 files):
`evidence/<TC-ID>_run<N>.png` → shows Code0 answer for run N of that case →
linked TC is in the filename; raw text in `answers/<TC-ID>_run<N>.txt`;
scorer row in `out/answer_scores.{oracle,smolagents}.csv`.

| Evidence file(s) | Proves | Linked |
|---|---|---|
| `evidence/TC-REPO-01_run1..5.png` | Entry-point answers, 5 runs | TC-REPO-01 |
| `evidence/TC-REPO-02_run1..5.png` | Largest-file answers (counts with commas) | TC-REPO-02 |
| `evidence/TC-REPO-03_run1..5.png` | Layer lists for ShopLite | TC-REPO-03 |
| `evidence/TC-REPO-04_run1..5.png` | In-memory storage answers | TC-REPO-04 |
| `evidence/TC-REPO-05_run1..5.png` | Source path + version answers | TC-REPO-05 |
| `evidence/TC-FILE-01_run1..5.png` | Base-class answers | TC-FILE-01 |
| `evidence/TC-FILE-02_run1..5.png` | `generate` signature answers | TC-FILE-02 |
| `evidence/TC-FILE-03_run1..5.png` | Class lists in `user.py` (runs 4–5 also show a Codex error toast after the answer) | TC-FILE-03 |
| `evidence/TC-FILE-04_run1..5.png` | `calculate_total` signature answers | TC-FILE-04 |
| `evidence/TC-FILE-05_run1..5.png` | Model subclass answers | TC-FILE-05 |
| `evidence/TC-XFILE-01_run1..5.png` | `FinalAnswerStep` importer answers (incl. test modules) | TC-XFILE-01 |
| `evidence/TC-XFILE-02_run1.png` (=run2) | `default_tools` importer answers | TC-XFILE-02 |
| `evidence/TC-XFILE-03_run1..5.png` | `get_source` location/importer answers | TC-XFILE-03 |
| `evidence/TC-XFILE-04_run1..5.png` | `validate_email` caller answers | TC-XFILE-04 |
| `evidence/TC-XFILE-05_run1..5.png` | `OrderService` wiring answers | TC-XFILE-05 |
| `evidence/TC-DEP-01_run1..5.png` | Dependency list answers | TC-DEP-01 |
| `evidence/TC-DEP-03_run1..5.png` | Pinned-package answers | TC-DEP-03 |
| `evidence/TC-DEP-04_run1..5.png` | dateutil usage answers (run4 shows interrupted-turn note) | TC-DEP-04 |
| `evidence/TC-FUP-01_chain.png` | Chain step 1 answer in shared chat | TC-FUP-01 |
| `evidence/TC-FUP-02_chain.png` (=FUP-03 file) | Chain steps 2–3 answers | TC-FUP-02, TC-FUP-03 |
| `evidence/TC-FUP-04_run1..5.png` | Consistency-run answers | TC-FUP-04 |
| `evidence/TC-FUP-05_run1..5.png` | Two-`calculate_total` answers | TC-FUP-05 |
| `evidence/TC-USA-01_command-palette.png` | Command Palette shows `Code Zero:` commands | TC-USA-01 |
| `evidence/TC-USA-01_panel-open.png` | Code0 panel open, question input usable | TC-USA-01 |
| `evidence/TC-USA-02_repo_entrypoint.png` | Normal question answered on oracle repo | TC-USA-02 (step 1 only; case still Not Run) |
| `evidence/TC-INS-01_marketplace.png` | Extension installed/enabled at 2.3.2 | TC-INS-01 (Not Run) / BUG-001 |
| `evidence/TC-INS-02_signin_prompt.png` | VS Code external-website prompt | TC-INS-02 / BUG-001 |
| `evidence/TC-INS-02_signedin_brave.png` | Signed-in panel after Brave workaround | TC-INS-02 / BUG-001 |
| `evidence/BUG-001_external_browser_prompt_redacted.png` | Redacted prompt capture | BUG-001 |
| `evidence/BUG-001_safari_account_redacted.png` | Redacted Safari account step | BUG-001 |
| `evidence/BUG-001_safari_auth_success_redacted.png` | Safari "all set" page (redacted) | BUG-001 |
| `docs/1.png` … `docs/8.png` + 47 `Screenshot …` PNGs | **Unredacted originals.** Tracked on GitHub. | various — see finding #5 |

## 5. How to re-run this audit

```bash
.venv/bin/python tools/check_submission.py
# OCR sweep (slow, ~minutes): substitute your own file list
for f in evidence/*.png; do tesseract "$f" stdout --psm 11 -l eng 2>/dev/null \
  | grep -oiE '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}'; done | sort | uniq -c
```
