# Severity and Priority Rubric - Code0 QA

> The examples below are **illustrative, Code0-specific scenarios - not findings from this
> assessment**. Only the author records real findings, after real runs, with evidence.

## 1. How to use this rubric

1. Classify the item first: `Defect` | `Usability improvement` | `Feature request` | `Observation`
   (decision tree in section 4).
2. Only a **Defect** receives S1-S4 severity and P1-P3 priority.
3. Every severity and priority needs a one-sentence justification in the bug report.

Reminder (AGENTS.md section 2): a bug is only a bug if it is **reproducible** (at least 3 of 5
attempts, or deterministic) **and contradicts evidence** - source code, documented behaviour, a UI
error, a crash or a hang. Odd or imperfect AI wording alone is an *observation*, not a defect.

## 2. Severity - impact if the defect occurs

| Severity | Definition | Illustrative examples (not real findings) |
|---|---|---|
| **S1 Critical** | Crash, data loss, extension unusable, or security/privacy leak; no reasonable workaround. | 1. Opening Code0 on a large Python file terminates the VS Code extension host and closes the window. 2. Code0 exposes credentials or workspace paths it should not reveal, in an answer or a shared log. 3. Code0 sends repository source to an undisclosed third-party endpoint. |
| **S2 Major** | Core feature gives a wrong or unusable result, or a workflow is blocked with no workaround. | 1. Code0 answers about a file that does not exist in the pinned repo and presents it as fact. 2. Code0 says a function returns a tuple when the source returns a dict, contradicting the ground truth. 3. Code0 cannot answer any question after indexing; every query errors out. |
| **S3 Minor** | Feature works but with a notable flaw; a workaround exists. | 1. A follow-up loses the earlier context after the third message, so the author must restate it in a new chat. 2. Cited line numbers are off by a few lines, though the file and function are correct. 3. Non-ASCII characters in the answer render garbled, but the claim stays readable. |
| **S4 Trivial** | Cosmetic or wording issue; no functional impact. | 1. Typo in the welcome text ("Welcom to Code0"). 2. Product name is inconsistently capitalised ("Code0" / "code0"). 3. Sidebar icon is misaligned by a few pixels. |

Severity describes **impact**, not how easy the bug is to fix. An S2 in a rarely used flow remains
an S2; priority handles frequency.

## 3. Priority - when to fix

| Priority | Definition | Illustrative examples (not real findings) |
|---|---|---|
| **P1 Fix now** | Blocks the assessment-critical workflow, risks trust or security, or affects every user on the tested version. | 1. The extension crashes on the first question in a clean profile. 2. Answers confidently fabricate files in the real test repo, making every investigation unreliable. 3. Authentication state leaks or is shared between profiles. |
| **P2 Next release** | Important but has a workaround; affects a common flow but not every run. | 1. Follow-up context is lost after the third message; starting a new chat is the workaround. 2. The error message for an unindexed repo is generic, but retrying after indexing works. 3. Indexing a large repo is slow and lacks progress detail, but completes. |
| **P3 Backlog** | Cosmetic, rare, or low-value polish. | 1. Typo in the welcome text. 2. Inconsistent capitalisation in a tooltip. 3. Minor alignment issue in the sidebar. |

Severity and priority are independent: an S1 is normally P1; a cosmetic S4 is P3; a rare S2 in a
niche flow may be P2. Justify both in the bug report.

## 4. Decision tree: Defect vs Usability improvement vs Feature request vs Observation

Start here for every odd thing. Do not file first and classify later.

```text
Is the behaviour reproducible (>= 3 of 5 attempts, or deterministic)?
├─ No ─────────────────────────────────────────────────► Observation
│    One-off oddity, odd AI wording, unexplained event.
│    Log it in notes.md and look for more evidence; never file it as a defect.
└─ Yes
   Does it contradict evidence?
   (source code / ground truth GT-nn or RT-nn, Code0 docs or marketplace text,
    a UI error message, a crash, a hang, or a security expectation)
   ├─ No
   │  ├─ Works, but awkward / slow / confusing? ────────► Usability improvement
   │  └─ Capability is missing entirely? ──────────────► Feature request
   └─ Yes ──────────────────────────────────────────────► Defect
        File with S1-S4 + P1-P3, using docs/bug-template.md.
```

Tie-breakers:

- AI wording that is odd but factually correct: **Observation**, never a defect.
- A correct answer reached through unnecessary steps or hard to read: **Usability improvement**.
- "It should also do X", where X does not exist at all: **Feature request**.
- A documented capability that Code0 fails to deliver: **Defect**, not a feature request.
- Not reproducible after 5 attempts and no evidence: **Observation** with a note; do not file.

Reclassify an observation only when new evidence arrives; record the reclassification in `notes.md`.
