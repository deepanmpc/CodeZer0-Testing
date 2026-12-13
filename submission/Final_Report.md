# Code0 QA Analysis

> Every number in this document is computed by `../tools/analysis.py` from
> `QA_Workbook.xlsx` (this folder; source `../out/QA_Workbook.xlsx`), `out/answer_scores.*.csv`, `out/consistency_report.*.csv`
> and the `answers/` folder. Raw figures: `../docs/charts/figures.json`.
> Regenerate: `.venv/bin/python ../tools/analysis.py --charts --json docs/charts/figures.json`
> Accuracy below is **strict scorer accuracy** (scorer PASS runs ÷ scored runs).
> It is a lower bound: manual review found several answers correct in meaning
> but marked PARTIAL by the scorer (see §7). The workbook Status column is the
> author-recorded result under the strict rule (≥4/5 scorer PASS).

## 1. Executive summary

Code0 2.3.2 (VS Code extension `frigga.code0`) was tested manually in VS Code
1.145.0 on macOS (arm64) against two pinned Python repositories used only as
test environments: the real repo `huggingface/smolagents` and a planted-facts
oracle repo (`shoplite`). 36 test cases were designed; 24 were executed
(14 Pass, 10 Fail) and 12 remain Not Run — all 4 error-handling cases and all
5 installation cases among them. 108 raw answers were saved (5 runs per
answer case) and scored automatically against verified ground truth:
strict accuracy 60.2% of scored runs, with 4.6% of runs flagged for
hallucinated references — most of those flags are scorer artifacts, detailed
in §3 and §7. **Zero bugs are filed** in the Bugs sheet: one defect candidate
(BUG-001, Safari sign-in) is at 1/5 reproduction, so by severity there are
0×S1, 0×S2, 0×S3, 0×S4 and by classification 0 Defect, 0 Usability
improvement, 0 Feature request filed so far. The honest headline: Code0's
answers were correct *in meaning* on nearly every executed answer case; the
measured failures are dominated by citation completeness, scope discipline
(TC-XFILE-01) and formatting strictness — not by invented facts. The largest
real risks found are outside answer quality: an unconfirmed sign-in failure
on the default macOS browser, and completely untested error paths.

## 2. Accuracy and consistency metrics

### 2.1 Overall and by category (strict scorer PASS)

| Category | Scored runs | PASS | PARTIAL | FAIL | Strict accuracy |
|---|---|---|---|---|---|
| repo overview | 25 | 11 | 12 | 2 | 44.0% |
| file / function | 25 | 16 | 8 | 1 | 64.0% |
| cross-file | 25 | 20 | 5 | 0 | 80.0% |
| dependency | 20 | 15 | 0 | 5 | 75.0% |
| follow-up / consistency | 13 | 3 | 8 | 2 | 23.1% |
| **Total** | **108** | **65** | **33** | **10** | **60.2%** |

![Accuracy by category](../docs/charts/accuracy_by_category.png)

### 2.2 By repository

| Repo | Scored runs | PASS | PARTIAL | FAIL | Strict accuracy |
|---|---|---|---|---|---|
| oracle (`shoplite`, planted facts) | 45 | 37 | 6 | 2 | 82.2% |
| real (`smolagents`, pinned commit) | 63 | 28 | 27 | 8 | 44.4% |

The gap is real but confounded: oracle questions are smaller and their
Expected texts use exact short strings, while several real-repo PARTIALs are
scorer artifacts (commas in numbers — TC-REPO-02; glued code-fence words —
TC-FILE-02). Treat 82.2% vs 44.4% as *scorer-measured*, not pure product truth.

### 2.3 Consistency across repeated runs

- 24 cases appear in the consistency reports (23 with 5 runs; the 3 chain
  cases with 1 run each).
- 5 cases are flagged **inconsistent** (pass rate 20–80%): TC-FILE-01 (20%),
  TC-XFILE-01 (40%), TC-XFILE-02 (60%), TC-REPO-04 (20%), TC-FUP-05 (20%).
- 11 cases show at least one fact flip-flop between runs.
- Mean stability (Jaccard similarity of extracted fact sets): **0.903**.
- 13 cases are at 100% pass rate; 6 cases sit at 0% pass rate under the
  strict rule despite correct-in-meaning answers (TC-REPO-02, TC-REPO-05,
  TC-FILE-02, TC-DEP-02, TC-FUP-02, TC-FUP-04).

![Consistency per case](../docs/charts/consistency_per_case.png)

### 2.4 Hallucination rate

- Scorer flagged hallucinated references in **5 of 108 runs (4.6%)**,
  10 mentions in total: TC-REPO-04 (2 runs), TC-FILE-01 (1), TC-FUP-02 (1),
  TC-FUP-04 (1).
- On manual review, at least the TC-FILE-01 / TC-FUP-02 / TC-FUP-04 flags are
  **scorer artifacts** (truncated command text in saved answers parsed as a
  class name), and TC-REPO-04's flags are databases named *as absent*.
  **Confirmed invented facts: none proven in this sample.** That is a strong
  result — but it rests on author manual review, not on the automated flag.

## 3. Pattern analysis (HYPOTHESIS unless stated)

1. **Follow-up / consistency scores lowest (23.1%).** PARTIAL dominates.
   *Hypothesis:* consistency questions demand every fact in *every* run, so
   one omitted citation (e.g. file name in TC-FUP-04, dotted name in
   TC-FUP-05) fails the run. *Confirm by:* re-scoring with meaning-based
   fact acceptance (paths ≡ dotted names; commas ignored) and seeing whether
   the category rises to cross-file levels. If yes, the pattern is scorer
   strictness, not Code0.
2. **Real repo scores far below oracle (44.4% vs 82.2%).** *Hypothesis:* two
   effects mixed — larger files/longer answers on the real repo, plus
   stricter Expected strings. *Confirm by:* grading a blind sample of
   real-repo answers by meaning (author already did for the 10 Fails:
   core facts correct in 10/10). The meaning-correct rate is the number the
   team should care about; strict accuracy measures citation discipline.
3. **Citation omission is the most common partial failure** (TC-FILE-01:
   `agents.py` in 1/5 runs; TC-FUP-04: 1/5). Answers state the right class
   but often not the defining file. *Hypothesis:* Code0 answers from memory
   of the index without always citing the file. *Confirm by:* asking the
   same question with "name the file and line" added — if citations appear,
   it is a prompting/format default, not an indexing gap.
4. **Scope discipline (TC-XFILE-01):** production importers correct 5/5, but
   test modules listed every time. *Hypothesis:* Code0 does not apply the
   "production only" scope filter. *Confirm by:* re-asking with explicit
   scope in the question text. If tests still appear, it is a real defect
   candidate (S3).
5. **Similarly named functions (TC-FUP-05)** were disambiguated correctly in
   meaning 5/5. No evidence of confusion here — the planted trap worked as a
   *pass* on meaning. Strict failure is formatting only.
6. **Long files:** the largest-file question (TC-REPO-02) was answered
   correctly 5/5 in meaning. No failure pattern attributable to file length
   was observed in executed cases. Indexing-time behaviour (TC-REPO-05
   performance half) was **not measured**, so no claim is made.

## 4. Risk assessment (developer relying on Code0)

| Risk | Likelihood (evidence) | Severity if it happens | Cases |
|---|---|---|---|
| Trusting a citation-free answer and editing the wrong file | Medium — citation omission seen in TC-FILE-01/TC-FUP-04 | Medium: wasted time, possible wrong edit | TC-FILE-01, TC-FUP-04 |
| Accepting an over-broad module list (tests counted as production) | Medium — 5/5 runs on TC-XFILE-01 | Low–Medium: wrong impact analysis, noisy refactors | TC-XFILE-01 |
| Sign-in silently failing on the default browser | Unknown — 1/1 attempts failed; needs 3/5 repro | High: new user locked out; workaround undiscoverable | BUG-001 (candidate), TC-INS-02 |
| Long/hung answer with no cancel path | Untested — TC-ERR-04 not run | Medium: lost time, forced reload | TC-ERR-04 |
| Offline failure with opaque spinner | Untested — TC-ERR-01 not run | Medium: user cannot tell network vs product fault | TC-ERR-01 |
| Hallucinated path/function leading to a bad edit | Low in this sample — no proven invented fact | High if it occurs | §2.4 |

Overall: the *answer-meaning* risk measured here is low; the *first-run and
failure-mode* risks are simply unmeasured. Do not read "0 filed bugs" as
"0 risk" — §5 explains why.

## 5. Limitations and threats to validity

- **Not Run = 12 of 36 (33%).** All error-handling (4/4) and nearly all
  installation/onboarding cases are unexecuted. Every INS/ERR/USA conclusion
  above is a gap statement, not a result.
- **One version:** Code0 2.3.2 only. Findings may already differ in newer builds.
- **One OS, one machine:** macOS 27.2.1 arm64, VS Code 1.145.0. The Safari
  candidate (BUG-001) may be browser-, OS- or profile-specific.
- **Two repos, one language:** Python only; one large real repo, one small
  planted fixture. No other languages, no monorepos, no multi-root workspace.
- **Non-determinism:** 5 runs per case sample variance; pass-rate confidence
  is coarse (one run = 20 points). Chain cases have 1 run by design.
- **Scorer strictness:** strict accuracy undercounts correct-in-meaning
  answers (commas, dotted-vs-path names, code-fence gluing, truncated `rg`
  text). Manual meaning review covered the 10 Fail cases only.
- **Author-reported timings:** answer times were read from screenshots or
  reported by the author; indexing-time performance (TC-REPO-05) was not
  measured at all.
- **Internet conditions:** home/workshop network, unmeasured; offline
  behaviour untested.
- **Ground truth scope:** RT-12/RT-13 production-only scope and RT-17
  (TC-DEP-02) reflect author decisions still open at writing.

## 6. Recommendations to the Code0 team

### Defects / defect candidates (fix or confirm)
1. **Confirm and fix the Safari sign-in handoff** — BUG-001, TC-INS-02.
   Success page in browser must produce a signed-in panel state, or an
   actionable error. (Pending author repro at 3/5.)
2. **Apply explicit scope filters** — TC-XFILE-01: when the question scopes
   to production modules, exclude tests, or label them separately.
3. **Always cite the defining file** — TC-FILE-01, TC-FUP-04: include the
   file path (ideally file:line) for every named class/function.

### Quick wins (usability, not defects)
4. **Name scope in answers** — TC-XFILE-01/02: state "production modules
   (tests excluded)" so users can judge completeness.
5. **Consistent naming format** — TC-FUP-05: use one form (path or dotted
   name) consistently; mixed forms break downstream tooling and trust.
6. **Progress/cancel for long answers** — TC-ERR-04, TC-USA-02: visible
   stage + working cancel; currently untested, so verify first.

### Feature requests (separate from defects)
7. **Index-freshness indicator after edits** — no case here tested
   edit-then-ask; users will. Show "index updated HH:MM:SS" after file changes.
8. **Offline detection with retry** — TC-ERR-01: name the network cause and
   offer one-click retry on reconnect.

## 7. What was deliberately NOT reported as bugs — and why

- **TC-REPO-02, TC-FILE-02, TC-FUP-02 (Fail):** answers correct; failures are
  scorer artifacts (number commas, code-fence word gluing, truncated command
  text). Reporting them as Code0 bugs would be false. They are recorded as
  observations with the artifact named in the workbook Notes.
- **TC-FUP-05, TC-XFILE-02, TC-REPO-04 (Fail):** correct in meaning; strict
  string rules (dotted names, literal `in-memory`) not met. Recorded as
  Fail under the current workbook rule, but **not** filed as defects; the
  author decision on Expected wording is documented instead.
- **TC-REPO-05 (Fail):** source path and version correct; literal
  `__version__` absent and indexing performance unmeasured. No bug filed —
  there is no proven wrong claim and no timing evidence.
- **TC-DEP-02 (Not Run, scorer FAIL 5/5):** held pending the author's RT-17
  scope decision (whether `utils.py` template-building counts). Filing
  before that decision would bake in a possibly wrong ground truth.
- **BUG-001:** **not filed yet** — 1/5 reproduction. It is carried as a
  draft candidate with a concrete repro plan. If retries reach 3/5 it
  becomes a filed S2/P2 defect; if not, it stays an observation.
- **Slow answers (e.g. TC-FILE-03 runs at 54s/50s):** no case sets a
  finish-time threshold except the unmeasured TC-REPO-05, so slowness alone
  was not filed. The post-answer "Codex stopped with an error" toast seen
  in TC-FILE-03 screenshots is noted as an observation for follow-up.

Judgement rule applied throughout (QA_AGENTS.md §2): a defect needs ≥3/5
reproduction *and* a claim contradicted by source or documented behaviour.
Imperfect wording alone is an observation.
