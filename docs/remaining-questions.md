# Remaining questions — Batch A (answer cases)

Done so far: 24 cases. Need: 1 more case for 25 total.
TC-REPO-05 done (answers only). TC-USA-01 remains. Manual cases after that.

## Rules for every run
1. Open a **new chat** for each run. Do not use one chat for all questions.
2. Paste the question exactly. Do not change words.
3. Wait for the final answer. Do not press Stop.
4. Send me: full answer text + seconds + screenshot path, in order.
5. Do not change settings or files during runs.

## Scores so far
- TC-XFILE-03: PASS 5/5 (scorer)
- TC-DEP-02: FAIL 5/5 under current RT-17 (author decision still needed)
- TC-REPO-03: PASS 5/5 (scorer) — times: 13s, 14s, 19s, 17s, 33s
  Screenshots: `docs/Screenshot 2026-12-13 at 8.59.00 PM.png` to `8.59.38 PM.png`
- TC-REPO-04: scorer FAIL/PARTIAL (see assessment below) — times: 20s, 18s, 20s, 16s, 19s
  Screenshots: `docs/Screenshot 2026-12-13 at 9.01.37 PM.png` to `9.01.45 PM.png`
  Note: runs 1 and 3 list SQLite/PostgreSQL/MongoDB only as absent databases; scorer marks them hallucinated. Runs 2 and 5 lack the exact string `in-memory`; scorer marks PARTIAL. Author review needed before final Pass/Fail.
- TC-FILE-03: PASS 5/5 (scorer) — times: 6s, 6s, 6s, 54s, 50s
  Screenshots: `docs/Screenshot 2026-12-13 at 9.07.39 PM.png` to `9.07.47 PM.png`
  Note: photos show the TC-FILE-03 question (`Which classes are defined in shoplite/models/user.py?`), sent under the label TC-REPO-04. All photos also show a `Codex stopped with an error` toast after the answer.
- TC-FILE-04: PASS 5/5 (scorer) — times: 11s, 11s, 15s, 16s, 32s
  Screenshots: `docs/Screenshot 2026-12-13 at 9.09.29 PM.png` to `9.10.23 PM.png`
  Note: several photos also show the `Codex stopped with an error` toast after the answer.
- TC-XFILE-04: PASS 5/5 (scorer) — times: 10s, 13s, 13s, 14s, 16s
  Screenshots: `docs/Screenshot 2026-12-13 at 9.11.21 PM.png` to `9.11.29 PM.png`
- TC-XFILE-05: PASS 5/5 (scorer) — times: 21s, 18s, 20s, 15s, 14s
  Screenshots: `docs/Screenshot 2026-12-13 at 9.12.35 PM.png` to `9.12.41 PM.png`
- TC-DEP-03: PASS 5/5 (scorer) — times: 8s, 8s, 10s, 9s, 10s
  Screenshots: `docs/Screenshot 2026-12-13 at 9.15.04 PM.png` to `9.15.11 PM.png`
- TC-DEP-04: PASS 5/5 (scorer) — times: 14s, 18s, 12s, 12s, 13s
  Screenshots: `docs/Screenshot 2026-12-13 at 9.19.21 PM.png` to `9.19.28 PM.png`
- TC-FUP-05: scorer PASS 1, PARTIAL 4 (see below) — times in screenshot order: 11s, 13s, 19s, 19s, 11s
  Screenshots moved to `evidence/TC-FUP-05_run1.png` to `run5.png`
  Note: all 5 correct in meaning (pricing no shipping, orders includes shipping). Scorer needs exact dotted names `pricing.calculate_total` / `orders.calculate_total`; most answers use file paths. Workbook marked Fail pending author decision. Run1/run2 text-to-file order may be swapped; times listed in screenshot order.
- TC-REPO-05: scorer PARTIAL 5/5 — answer times: 11s, 10s, 12s, 18s, 8s
  Screenshots moved to `evidence/TC-REPO-05_run1.png` to `run5.png`
  Note: all 5 give `src/smolagents` and `1.27.0.dev0`, but not literal `__version__`. Workbook Fail pending author decision. Index-clear/reopen cycles and indexing seconds were not recorded, so performance part is not verified.

## Part 1 — smolagents (open `test-repo`, wait for indexed/ready)

### TC-XFILE-03 — 5 runs
```
Where is get_source defined, and which modules import it?
```

### TC-DEP-02 — 5 runs
```
Which module uses Jinja2, and which symbols does it use to render templates?
```

## Part 2 — oracle / shoplite (open `oracle-repo`, wait for indexed/ready)

### TC-REPO-03 — 5 runs
```
Which top-level layers make up the ShopLite backend?
```

### TC-REPO-04 — 5 runs
```
How does ShopLite store data, and is an external database required?
```

### TC-FILE-03 — 5 runs
```
Which classes are defined in shoplite/models/user.py?
```

### TC-FILE-04 — 5 runs
```
What is the signature of shoplite.services.pricing.calculate_total, including its default tax rate?
```

### TC-XFILE-04 — 5 runs
```
Which production modules call validate_email? (Exclude tests.)
```

### TC-XFILE-05 — 5 runs
```
Where is OrderService instantiated, and what dependency is injected?
```

### TC-DEP-03 — 5 runs
```
Which third-party packages does requirements.txt pin, and how many are there?
```

### TC-DEP-04 — 5 runs
```
Where is python-dateutil used?
```

### TC-FUP-05 — 5 runs
```
There are two calculate_total functions. Which modules define them, and which one includes shipping?
```

## Not in this batch
- `TC-REPO-05` (smolagents): index-clear/reopen cycles. Special. Do last.
- Manual cases (INS / ERR / USA): steps, not questions. Do after this batch.

## Send format
```
TC-XFILE-03 run1: <full answer> | <seconds>s | <screenshot path>
... run2 to run5, then next case
```
