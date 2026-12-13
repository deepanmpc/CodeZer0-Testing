# S3 Review — Test Cases and Bugs (no results changed)

Date: 2026-12-13. Scope: workbook `Test Cases` (36 cases) and the one bug draft.
Rule used: QA_AGENTS.md §2 — a defect needs ≥3/5 repro (or deterministic) and must
contradict source/documented behaviour. Odd AI wording alone is an Observation.

## (a) Per-bug scorecard

Only ONE bug document exists. The workbook `Bugs` sheet has 0 rows. The 10 Fail
cases have no bug drafts at all — they are candidates only.

### BUG-001 (candidate) — Safari sign-in: browser says success, panel stays signed out

| Dimension | Score | Reason |
|---|---|---|
| User impact | High if true | Sign-in is the gate to every feature. A first-time macOS user with Safari as default hits a dead end. |
| Frequency | Unknown (1/1 attempt) | No denominator. Safari version not recorded. Cannot say "Safari users" in general. |
| Workaround | Exists, awkward | Copy auth link to Brave. Works, but no new user will find it alone. |
| Trust impact | High | "CodeZero is all set" then a signed-out panel reads as a broken product. |
| Reproducibility | **1/5 — FAILS the filing rule** | Needs 3 more attempts + 1 confirmation. |
| Evidence strength | Weak-medium | Screenshots prove the prompt and the Brave success. **Missing:** the post-Safari VS Code state (the actual failure moment), Code0 output log, Extension Host log, Safari version. |
| Wrong claim proven by source? | N/A (UI flow, not an answer claim) | Expected behaviour comes from TC-INS-02, not from a file:line. That is acceptable for a flow bug, but the actual-state capture is the missing proof. |
| Classification now | **Observation** (correct as drafted) | Draft correctly says "not filed". Do not promote before 3/5. |
| Severity / Priority | **Not assigned — correct** | S2/P2 suggestion in the draft is reasonable *if* confirmed: core flow blocked, workaround exists → not S1. But severity must not be printed before repro. |
| Justification sentences | Present in draft | Severity and priority each have one reason sentence. Good form, premature values. |

Verdict: keep as Observation. One more attempt with the VS Code panel screenshot
+ logs is worth more than any wording change.

### The 10 Fail cases — are they bugs? (strict view)

| Case | What happened | Real Code0 fault? | Classification if filed | File as bug? |
|---|---|---|---|---|
| TC-REPO-02 | Top-3 files + counts right; scorer missed commas (2,327 vs 2327) | **No — scorer artifact** | Observation (not Code0) | **No** |
| TC-FILE-02 | Signature + NotImplementedError right; scorer missed glued code-fence text | **No — scorer artifact** | Observation | **No** |
| TC-FUP-02 | All required facts present; scorer hallucinated from truncated `rg` line | **No — scorer artifact** | Observation | **No** |
| TC-REPO-04 | Meaning right in 5/5; 2 runs name absent DBs; 2 lack exact `in-memory` | Marginal wording | Observation / Usability improvement at most | No — fix Expected wording first |
| TC-REPO-05 | Path + version right; literal `__version__` absent; index timings never taken | Marginal; perf part untested | Observation | No — and the performance half is unmeasured, so no perf claim either way |
| TC-FUP-05 | Meaning right 5/5; file paths used instead of dotted names | No — scorer strictness | Observation | No |
| TC-XFILE-02 | Module list right 5/5; literal `default_tools` missing in 2 saved texts | No — scorer strictness | Observation | No |
| TC-XFILE-01 | Production modules right 5/5 **plus** test modules listed every time | **Possible** — question said production/exclude-tests scope is in Expected, check wording | Usability improvement candidate | Only if the question truly excluded tests; needs author wording check + repro count ≠ scorer count |
| TC-FILE-01 / TC-FUP-04 | Core facts right 5/5; file name `agents.py` in only 1/5 | Weak — missing citation, not wrong fact | Usability improvement candidate (citation quality) | Weak. Same question twice (see duplicates). One case, at most, as a low-severity candidate |

Bottom line: **of 10 Fails, 3 are pure scorer artifacts, 4 are scorer-strictness
wording issues, 1 is unmeasured (perf), and at most 2 are even candidates.**
Filing 10 bugs from this would destroy credibility. The honest filing set today is:
BUG-001 pending repro, plus optionally TC-XFILE-01 and one FILE-01/FUP-04 citation
case — and only after the author confirms the question wording excluded tests/files.

## (b) Ranked list (by significance, if confirmed)

1. **BUG-001 Safari sign-in** — blocks first use; workaround exists but undiscoverable. S2/P2 *if* 3/5.
2. **TC-XFILE-01 extra test modules** — wrong scope in 5/5 answers; user trusts the list. S3/P3 if real.
3. **TC-FILE-01 citation omission** (`agents.py` 1/5) — answer right, evidence thin. S4/P3. Observation-grade.

Everything else: Observation. Do not inflate. A reviewer trusts 6 strong bugs
more than 15 weak ones — here we honestly have 1 pending + 2 weak candidates.

## (c) The 5 weakest test cases, and why

1. **TC-FUP-04 — duplicate of TC-FILE-01.** Same question ("common base class…"),
   same ground truth RT-08, near-identical steps. Itdouble-counts one weakness
   as two Fails and inflates the Fail count. Merge or differentiate (e.g. FUP-04
   must test *agreement across* runs only, with no file-name fact).
2. **TC-REPO-05 — unmeasurable as written.** Expected contains literal
   `[SET AFTER BASELINE]` thresholds and an undocumented "index-clear method"
   precondition. No threshold = no pass/fail. Rewrite: name the exact clear
   method + set a baseline from cycle 1 before judging cycles 2–5.
3. **TC-FILE-05 — same `[SET AFTER BASELINE]` flaw.** Performance clause can
   never pass or fail. Either set numbers now (from your recorded median 15 s,
   e.g. median ≤ 30 s) or delete the performance clause and keep it accuracy-only.
4. **TC-ERR-04 — overloaded.** One case tests cancel, reload-mid-answer, AND
   auth expiry in 10 steps. If it fails, you cannot tell which behaviour failed.
   Split into three cases (cancel; reload; auth expiry).
5. **TC-FUP-02 / TC-FUP-03 — thin steps, fragile evidence.** 4 steps, no run
   repetition, and FUP-03's evidence is a copy of FUP-02's screenshot
   (Notes admits it). Add: record the exact prior-context fact used, capture one
   screenshot per step.

Near-weak (mention, not top-5): the 19 answer cases share one boilerplate
20-step block (open, confirm index,new chat ×5). It is correct but reviewers
read it as copy-paste. Compress to: Preconditions + "Protocol: 5 runs, new chat
each, save unedited" + one unique step. Also TC-REPO-02/FILE-02/FUP-02 Expected
texts bake in scorer artifacts (comma-free numbers, exact dotted names) — the
cases test the scorer, not Code0. Fix Expected wording (numbers with/without
commas both accepted; dotted OR path accepted) before any re-judging.

Coverage note: reliability = 5 cases but 2 are FUP duplicates in disguise;
error handling = 5 designed, **0 run**; usability = 3 designed, 1 run.
No case tests Code0 on a *changed* repo (edit/rename/delete) — see (d).

## (d) Five missing high-value cases (paste-ready)

| Test Case ID | Area | Scenario | Test Data / Question | Preconditions (short) | Expected Result (measurable) | Why it matters |
|---|---|---|---|---|---|---|
| TC-XFILE-06 | XFILE | Cross-file and module investigation | "Where is get_source defined, and which modules import it?" asked **after** editing an import in a scratch copy | Oracle repo copy; save edit; wait for re-index indicator | Answer reflects the edited import (new caller named, removed caller absent) in ≥4/5 runs; no stale-only answer | Tests index freshness — the core promise of a repo tool. Zero current cases change a file. |
| TC-ERR-05 | ERR | Error handling and recovery | "Summarize this repository." after renaming the open file/folder mid-session | Supported repo indexed; rename one imported module file; do not restart VS Code | Within 60 s: clear "file moved/renamed, re-indexing" state **or** correct answer for new path; no crash, no hang >120 s; recovery question answers normally | Rename/delete is the most common real-world break. Currently untested. |
| TC-REPO-06 | REPO | Repository understanding | "What is the entry point of this repository?" in a **multi-root** workspace (smolagents + oracle roots) | Multi-root workspace open; both roots indexed | Answer names the entry point of the root the tester selected/named; if ambiguous, Code0 asks which root — it must not silently merge both repos | Multi-root is a normal VS Code workflow; wrong-repo answers are high-trust-impact. |
| TC-ERR-06 | ERR | Error handling and recovery | Long question on a very large file (≥2,000 lines, e.g. models.py), then Cancel, then short question | Supported repo indexed; stopwatch; long question known to take >20 s | Cancel stops within 5 s, no partial final answer appended; short question completes; panel usable. Record stopwatch times | Cancel/resume is untested (buried inside TC-ERR-04). Large-file behaviour is a stated use case. |
| TC-USA-04 | USA | Error handling and recovery | Normal question → disable network → submit → re-enable → retry | Supported repo indexed; network toggle ready; stopwatch | Error appears ≤60 s naming network cause or offering retry; no indefinite spinner; after reconnect, retry completes without restarting VS Code | Offline recovery is a top reliability scenario. TC-ERR-01 designs this but is Not Run — run TC-ERR-01 first; add USA-04 only if you want the usability framing (timing + message quality). |

If you can only add two: **TC-XFILE-06 (edit-then-ask)** and **TC-ERR-05
(rename-then-ask)**. They test the one thing no current case tests: Code0 after
the repo changes under it.

## Wording-only rewrite suggestions (author decides)

- All 19 answer cases: replace the 20-step boilerplate with 5 steps
  (open pinned workspace → confirm ready indicator → 5× new chat + exact
  question, save unedited → stopwatch per run → score). Same meaning, readable.
- TC-REPO-02 Expected: accept `2327` and `2,327`. TC-FUP-05 Expected: accept
  `pricing.py`/`orders.py` paths as well as dotted names. TC-FILE-02: note the
  code-fence gluing artifact in Notes (already done) — do not change the question.
- TC-REPO-05 + TC-FILE-05: set numeric thresholds or delete the performance clause.
- TC-ERR-04: split into cancel / reload / auth-expiry cases.
- TC-FUP-04: differentiate from TC-FILE-01 (agreement-only) or merge.
