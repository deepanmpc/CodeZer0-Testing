# Bug Report Template - Code0 QA

Copy the template for each confirmed bug. Fill every field from real execution only. Standard
definitions live in `docs/severity-rubric.md`; reproduction rules live in `docs/test-protocol.md`.

> ## EXAMPLE - NOT A REAL FINDING
> The completed report at the bottom is a **formatting example with fictional data**. It must never
> be counted as a bug, test result or Code0 behaviour, and it must not be copied into the workbook.

## Field guidance

### Title

One line: `<area> - <what goes wrong> - <where/condition>`. Searchable and specific. Example shape:
"Cross-file - answer cites a file absent from the pinned repo - follow-up question on order totals".

### Classification

One of `Defect` | `Usability improvement` | `Feature request` | `Observation`. Only `Defect` gets
severity and priority. Use the decision tree before filing.

### Description

What is wrong and why it matters. Name the expected-behaviour source (ground-truth id, official docs
text, source file). No speculation about causes unless clearly marked as a hypothesis.

### Environment

OS and version, VS Code version, Code0 version, Python version, repo URL plus pinned commit, clean
profile or reused profile, relevant settings. Copy from `docs/environment.md`; do not retype from
memory.

### Steps to Reproduce

Numbered, atomic, starting from a known state; a stranger must be able to follow them. Include the
exact questions asked, the repo/commit, and the profile precondition. Note any deviation from the
test case.

### Expected

Objective and verifiable, grounded in evidence: name the ground-truth id and quote the documented or
source fact. No "should be better" statements.

### Actual

Exactly what happened, quoted where possible (Code0 wording, error dialog, console text, hang
duration). Distinguish the first occurrence from repeats. Save evidence before closing the window.

### Reproducibility (x/5)

Count of attempts where the defect occurred out of 5 total attempts (initial run plus retries).
`5/5` or "deterministic" for stable failures. A fail that recurs fewer than 3 times out of 5 is an
observation, not a filed defect - say so explicitly.

### Severity

`S1` | `S2` | `S3` | `S4` plus a one-sentence impact justification. Use `docs/severity-rubric.md`.
Severity is not a guess about the fix effort.

### Priority

`P1` | `P2` | `P3` plus a one-sentence justification tied to workflow blockage, frequency and
workaround availability. Severity and priority are independent axes.

### Evidence

File names using the naming convention in `docs/test-protocol.md`: screenshots, recordings, raw
answer files (`answers/<TC-ID>_run<N>.txt`), logs. Confirm each file exists and is readable.

### Linked TC

The test case ID(s), e.g. `TC-XFILE-03`. One bug may link several cases; name the primary one.

### Status

`Open` while active, `Retest` when a new Code0 build is available, `Closed` only after the author
confirms the retest passes. Never close based on intent or a release note.

### Retest result

Date, Code0 version, Pass/Fail, evidence file for the retest. "Not retested" is valid and honest.

### Additional requirements for AI-inaccuracy bugs

Section 8 requires every AI-inaccuracy bug to cite all of the following:

- the exact question asked;
- the ground-truth id and the expected fact(s) (`GT-nn` for the oracle repo, `RT-nn` for the real
  repo; RT facts must be author-verified);
- the exact wrong claim, quoted;
- the reproduction count (x/5);
- proof: file path and line(s) in the pinned repo that contradict the claim.

## Template (copy below this line)

```markdown
## BUG-NNN - <title>

- **Classification:**
- **Description:**
- **Environment:**
- **Steps to Reproduce:**
  1.
  2.
- **Expected:**
- **Actual:**
- **Reproducibility:** __/5
- **Severity:** S_ - <one-sentence justification>
- **Priority:** P_ - <one-sentence justification>
- **Evidence:**
- **Linked TC:**
- **Status:** Open
- **Retest result:**
```

## EXAMPLE - NOT A REAL FINDING

> Fictional formatting sample only. Every value, ID, evidence file and claim below is invented for
> illustration. It is not a test result and says nothing about real Code0 behaviour.

## BUG-000 - Example: answer cites a file that does not exist in the pinned repo

- **Classification:** Defect
- **Description:** On a follow-up question about order totals, Code0 stated that
  `example/shoplite/payments.py` implements the calculation. That file does not exist in the
  fictional example repo at the example commit, so the answer is contradicted by the source tree.
  Ground truth: GT-000 (fictional).
- **Environment:** ExampleOS 0.0, VS Code 0.0.0, Code0 0.0.0, Python 3.11, fictional
  `example/shoplite` at commit `0000000000000000000000000000000000000000`, clean profile.
- **Steps to Reproduce:**
  1. Open the fictional repo in a clean profile and index it.
  2. Ask: "Where is the order total calculated?"
  3. Ask the follow-up: "Which file defines that function?"
- **Expected:** Answer names `example/shoplite/services/orders.py` and
  `orders.calculate_total()`, and no file outside the source tree (GT-000, fictional).
- **Actual:** Answer replied: "It is defined in `example/shoplite/payments.py`." No such file or
  directory exists; the quoted path is the exact wrong claim. Repeated on 5 of 5 attempts.
- **Reproducibility:** 5/5
- **Severity:** S2 - the core investigation feature returned a fabricated location as fact, so the
  answer cannot be used without manual correction.
- **Priority:** P2 - the flow is common but a workaround exists (verify the path in the file explorer
  and ask again), and the issue is limited to follow-up answers in this example.
- **Evidence:** `evidence/BUG-000_fabricated-file.png`, `answers/TC-XFILE-00_run1.txt` (both
  fictional).
- **Linked TC:** TC-XFILE-00
- **Status:** Open
- **Retest result:** Not retested (example)

**AI-inaccuracy details (fictional):** question "Which file defines that function?"; ground truth
GT-000; exact wrong claim "defined in `example/shoplite/payments.py`"; reproduction 5/5; proof
`example/shoplite/services/orders.py:00` (fictional) contradicts the claimed path.
