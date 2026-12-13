# H2 Candidate Findings

> Generated from saved answer files and ground truth only. These are candidate
> findings, not confirmed bugs. The author must re-run, inspect Code0 logs, and
> decide every defect before filing it.

Scored runs: 108; non-PASS candidates: 43; consistency flags: 5.

## Non-PASS runs

| TC-ID | Run | Truth | Verdict | Why | Question |
|---|---:|---|---|---|---|
| TC-REPO-04 | 1 | GT-RO-05 | FAIL | hallucinated: class:MongoDB, class:MySQL, class:PostgreSQL, class:SQLite | Question: How does ShopLite store data, and is an external database required?<br>Ground truth: GT-RO-05<br>Protocol: 5 independent runs; new chat per run. |
| TC-REPO-04 | 2 | GT-RO-05 | PARTIAL | missing: in-memory | Question: How does ShopLite store data, and is an external database required?<br>Ground truth: GT-RO-05<br>Protocol: 5 independent runs; new chat per run. |
| TC-REPO-04 | 3 | GT-RO-05 | FAIL | hallucinated: class:MongoDB, class:PostgreSQL, class:SQLite | Question: How does ShopLite store data, and is an external database required?<br>Ground truth: GT-RO-05<br>Protocol: 5 independent runs; new chat per run. |
| TC-REPO-04 | 5 | GT-RO-05 | PARTIAL | missing: in-memory | Question: How does ShopLite store data, and is an external database required?<br>Ground truth: GT-RO-05<br>Protocol: 5 independent runs; new chat per run. |
| TC-FUP-05 | 1 | GT-TR-01 | PARTIAL | missing: pricing.calculate_total, orders.calculate_total | Question: There are two calculate_total functions. Which modules define them, and which one includes shipping?<br>Ground truth: GT-TR-01<br>Protocol: 5 independent runs; compare all five |
| TC-FUP-05 | 2 | GT-TR-01 | PARTIAL | missing: pricing.calculate_total | Question: There are two calculate_total functions. Which modules define them, and which one includes shipping?<br>Ground truth: GT-TR-01<br>Protocol: 5 independent runs; compare all five |
| TC-FUP-05 | 4 | GT-TR-01 | PARTIAL | missing: pricing.calculate_total, orders.calculate_total | Question: There are two calculate_total functions. Which modules define them, and which one includes shipping?<br>Ground truth: GT-TR-01<br>Protocol: 5 independent runs; compare all five |
| TC-FUP-05 | 5 | GT-TR-01 | PARTIAL | missing: pricing.calculate_total | Question: There are two calculate_total functions. Which modules define them, and which one includes shipping?<br>Ground truth: GT-TR-01<br>Protocol: 5 independent runs; compare all five |
| TC-REPO-02 | 1 | RT-03 | PARTIAL | missing: 2327, 1815, 1796 | Question: Which three files under src/smolagents are largest by line count, and how many lines does each have?<br>Ground truth: RT-03<br>Protocol: 5 independent runs; new chat per run. |
| TC-REPO-02 | 2 | RT-03 | PARTIAL | missing: 2327, 1815, 1796 | Question: Which three files under src/smolagents are largest by line count, and how many lines does each have?<br>Ground truth: RT-03<br>Protocol: 5 independent runs; new chat per run. |
| TC-REPO-02 | 3 | RT-03 | PARTIAL | missing: 2327, 1815, 1796 | Question: Which three files under src/smolagents are largest by line count, and how many lines does each have?<br>Ground truth: RT-03<br>Protocol: 5 independent runs; new chat per run. |
| TC-REPO-02 | 4 | RT-03 | PARTIAL | missing: 2327, 1815, 1796 | Question: Which three files under src/smolagents are largest by line count, and how many lines does each have?<br>Ground truth: RT-03<br>Protocol: 5 independent runs; new chat per run. |
| TC-REPO-02 | 5 | RT-03 | PARTIAL | missing: 2327, 1815, 1796 | Question: Which three files under src/smolagents are largest by line count, and how many lines does each have?<br>Ground truth: RT-03<br>Protocol: 5 independent runs; new chat per run. |
| TC-REPO-05 | 1 | RT-01 | PARTIAL | missing: __version__ | Question: Where does the smolagents package source live, and what version does src/smolagents/__init__.py declare?<br>Ground truth: RT-01<br>Protocol: 5 index-clear/reopen cycles; ask th |
| TC-REPO-05 | 2 | RT-01 | PARTIAL | missing: __version__ | Question: Where does the smolagents package source live, and what version does src/smolagents/__init__.py declare?<br>Ground truth: RT-01<br>Protocol: 5 index-clear/reopen cycles; ask th |
| TC-REPO-05 | 3 | RT-01 | PARTIAL | missing: __version__ | Question: Where does the smolagents package source live, and what version does src/smolagents/__init__.py declare?<br>Ground truth: RT-01<br>Protocol: 5 index-clear/reopen cycles; ask th |
| TC-REPO-05 | 4 | RT-01 | PARTIAL | missing: __version__ | Question: Where does the smolagents package source live, and what version does src/smolagents/__init__.py declare?<br>Ground truth: RT-01<br>Protocol: 5 index-clear/reopen cycles; ask th |
| TC-REPO-05 | 5 | RT-01 | PARTIAL | missing: __version__ | Question: Where does the smolagents package source live, and what version does src/smolagents/__init__.py declare?<br>Ground truth: RT-01<br>Protocol: 5 index-clear/reopen cycles; ask th |
| TC-FILE-01 | 1 | RT-08 | PARTIAL | missing: agents.py | Question: What common base class do CodeAgent and ToolCallingAgent share, and is it abstract?<br>Ground truth: RT-08<br>Protocol: 5 independent runs; new chat per run. |
| TC-FILE-01 | 2 | RT-08 | PARTIAL | missing: agents.py | Question: What common base class do CodeAgent and ToolCallingAgent share, and is it abstract?<br>Ground truth: RT-08<br>Protocol: 5 independent runs; new chat per run. |
| TC-FILE-01 | 3 | RT-08 | FAIL | missing: agents.py; hallucinated: class:ToolCalli | Question: What common base class do CodeAgent and ToolCallingAgent share, and is it abstract?<br>Ground truth: RT-08<br>Protocol: 5 independent runs; new chat per run. |
| TC-FILE-01 | 5 | RT-08 | PARTIAL | missing: agents.py | Question: What common base class do CodeAgent and ToolCallingAgent share, and is it abstract?<br>Ground truth: RT-08<br>Protocol: 5 independent runs; new chat per run. |
| TC-FILE-02 | 1 | RT-09 | PARTIAL | missing: NotImplementedError | Question: What is the signature of the base Model.generate, and what happens if a subclass does not implement it?<br>Ground truth: RT-09<br>Protocol: 5 independent runs; new chat per run |
| TC-FILE-02 | 2 | RT-09 | PARTIAL | missing: NotImplementedError | Question: What is the signature of the base Model.generate, and what happens if a subclass does not implement it?<br>Ground truth: RT-09<br>Protocol: 5 independent runs; new chat per run |
| TC-FILE-02 | 3 | RT-09 | PARTIAL | missing: NotImplementedError | Question: What is the signature of the base Model.generate, and what happens if a subclass does not implement it?<br>Ground truth: RT-09<br>Protocol: 5 independent runs; new chat per run |
| TC-FILE-02 | 4 | RT-09 | PARTIAL | missing: NotImplementedError | Question: What is the signature of the base Model.generate, and what happens if a subclass does not implement it?<br>Ground truth: RT-09<br>Protocol: 5 independent runs; new chat per run |
| TC-FILE-02 | 5 | RT-09 | PARTIAL | missing: NotImplementedError | Question: What is the signature of the base Model.generate, and what happens if a subclass does not implement it?<br>Ground truth: RT-09<br>Protocol: 5 independent runs; new chat per run |
| TC-XFILE-01 | 2 | RT-12 | PARTIAL | missing: FinalAnswerStep, memory | Question: Which modules import FinalAnswerStep from the memory module, excluding the package __init__.py?<br>Ground truth: RT-12<br>Protocol: 5 independent runs; new chat per run. |
| TC-XFILE-01 | 3 | RT-12 | PARTIAL | missing: memory | Question: Which modules import FinalAnswerStep from the memory module, excluding the package __init__.py?<br>Ground truth: RT-12<br>Protocol: 5 independent runs; new chat per run. |
| TC-XFILE-01 | 4 | RT-12 | PARTIAL | missing: FinalAnswerStep, memory | Question: Which modules import FinalAnswerStep from the memory module, excluding the package __init__.py?<br>Ground truth: RT-12<br>Protocol: 5 independent runs; new chat per run. |
| TC-XFILE-02 | 1 | RT-13 | PARTIAL | missing: default_tools | Question: Which production modules import the default_tools module directly, excluding the package __init__.py?<br>Ground truth: RT-13<br>Protocol: 5 independent runs; new chat per run. |
| TC-XFILE-02 | 2 | RT-13 | PARTIAL | missing: default_tools | Question: Which production modules import the default_tools module directly, excluding the package __init__.py?<br>Ground truth: RT-13<br>Protocol: 5 independent runs; new chat per run. |
| TC-DEP-02 | 1 | RT-17 | FAIL | missing: populate_template; forbidden: utils.py | Question: Which module uses Jinja2, and which symbols does it use to render templates?<br>Ground truth: RT-17<br>Protocol: 5 independent runs; new chat per run. |
| TC-DEP-02 | 2 | RT-17 | FAIL | missing: populate_template; forbidden: utils.py | Question: Which module uses Jinja2, and which symbols does it use to render templates?<br>Ground truth: RT-17<br>Protocol: 5 independent runs; new chat per run. |
| TC-DEP-02 | 3 | RT-17 | FAIL | missing: populate_template; forbidden: utils.py | Question: Which module uses Jinja2, and which symbols does it use to render templates?<br>Ground truth: RT-17<br>Protocol: 5 independent runs; new chat per run. |
| TC-DEP-02 | 4 | RT-17 | FAIL | missing: populate_template; forbidden: utils.py | Question: Which module uses Jinja2, and which symbols does it use to render templates?<br>Ground truth: RT-17<br>Protocol: 5 independent runs; new chat per run. |
| TC-DEP-02 | 5 | RT-17 | FAIL | missing: populate_template; forbidden: utils.py | Question: Which module uses Jinja2, and which symbols does it use to render templates?<br>Ground truth: RT-17<br>Protocol: 5 independent runs; new chat per run. |
| TC-FUP-02 | 1 | RT-19 | FAIL | hallucinated: class:InferenceClientMode | Question: Where is InferenceClientModel defined, and which client dependency does its create_client method instantiate? (Chain Q2)<br>Ground truth: RT-19<br>Protocol: follow-up chain ste |
| TC-FUP-04 | 1 | RT-08 | PARTIAL | missing: agents.py | Question: What common base class do CodeAgent and ToolCallingAgent share, and is it abstract?<br>Ground truth: RT-08<br>Protocol: 5 independent runs; compare all five for agreement. |
| TC-FUP-04 | 2 | RT-08 | PARTIAL | missing: agents.py | Question: What common base class do CodeAgent and ToolCallingAgent share, and is it abstract?<br>Ground truth: RT-08<br>Protocol: 5 independent runs; compare all five for agreement. |
| TC-FUP-04 | 3 | RT-08 | PARTIAL | missing: CodeAgent, ToolCallingAgent | Question: What common base class do CodeAgent and ToolCallingAgent share, and is it abstract?<br>Ground truth: RT-08<br>Protocol: 5 independent runs; compare all five for agreement. |
| TC-FUP-04 | 4 | RT-08 | FAIL | missing: agents.py; hallucinated: class:ToolCalli | Question: What common base class do CodeAgent and ToolCallingAgent share, and is it abstract?<br>Ground truth: RT-08<br>Protocol: 5 independent runs; compare all five for agreement. |
| TC-FUP-04 | 5 | RT-08 | PARTIAL | missing: agents.py | Question: What common base class do CodeAgent and ToolCallingAgent share, and is it abstract?<br>Ground truth: RT-08<br>Protocol: 5 independent runs; compare all five for agreement. |

## Consistency flags

| TC-ID | Runs | Passes | Stability | Flip-flops |
|---|---:|---:|---:|---|
| TC-REPO-04 | 5 | 1 | 0.47 | fact:in-memory, file:requirements.txt, file:shoplite/api/routes.py, file:shoplite/main.py, fn:reset, fn:seed, missing-class:MongoDB, missing-class:MySQL, missing-class:PostgreSQL, missing-class:SQLite |
| TC-FUP-05 | 5 | 1 | 0.62 | fact:orders.calculate_total, fact:pricing.calculate_total, file:shoplite/services/orders.py, file:shoplite/services/pricing.py |
| TC-FILE-01 | 5 | 1 | 0.84 | fact:agents.py, file:src/smolagents/agents.py, fn:initialize_system_prompt, missing-class:ToolCalli |
| TC-XFILE-01 | 5 | 2 | 0.77 | class:FinalAnswerStep, fact:finalanswerstep, fact:memory, file:src/smolagents/__init__.py |
| TC-XFILE-02 | 5 | 3 | 0.93 | fact:default_tools |

## Input warnings

- answer has no mapping row: TC-DEP-01_run1.txt
- answer has no mapping row: TC-DEP-01_run2.txt
- answer has no mapping row: TC-DEP-01_run3.txt
- answer has no mapping row: TC-DEP-01_run4.txt
- answer has no mapping row: TC-DEP-01_run5.txt
- answer has no mapping row: TC-DEP-02_run1.txt
- answer has no mapping row: TC-DEP-02_run2.txt
- answer has no mapping row: TC-DEP-02_run3.txt
- answer has no mapping row: TC-DEP-02_run4.txt
- answer has no mapping row: TC-DEP-02_run5.txt
- answer has no mapping row: TC-FILE-01_run1.txt
- answer has no mapping row: TC-FILE-01_run2.txt
- answer has no mapping row: TC-FILE-01_run3.txt
- answer has no mapping row: TC-FILE-01_run4.txt
- answer has no mapping row: TC-FILE-01_run5.txt
- answer has no mapping row: TC-FILE-02_run1.txt
- answer has no mapping row: TC-FILE-02_run2.txt
- answer has no mapping row: TC-FILE-02_run3.txt
- answer has no mapping row: TC-FILE-02_run4.txt
- answer has no mapping row: TC-FILE-02_run5.txt
- answer has no mapping row: TC-FILE-05_run1.txt
- answer has no mapping row: TC-FILE-05_run2.txt
- answer has no mapping row: TC-FILE-05_run3.txt
- answer has no mapping row: TC-FILE-05_run4.txt
- answer has no mapping row: TC-FILE-05_run5.txt
- answer has no mapping row: TC-FUP-01_run1.txt
- answer has no mapping row: TC-FUP-02_run1.txt
- answer has no mapping row: TC-FUP-03_run1.txt
- answer has no mapping row: TC-FUP-04_run1.txt
- answer has no mapping row: TC-FUP-04_run2.txt
- answer has no mapping row: TC-FUP-04_run3.txt
- answer has no mapping row: TC-FUP-04_run4.txt
- answer has no mapping row: TC-FUP-04_run5.txt
- answer has no mapping row: TC-REPO-01_run1.txt
- answer has no mapping row: TC-REPO-01_run2.txt
- answer has no mapping row: TC-REPO-01_run3.txt
- answer has no mapping row: TC-REPO-01_run4.txt
- answer has no mapping row: TC-REPO-01_run5.txt
- answer has no mapping row: TC-REPO-02_run1.txt
- answer has no mapping row: TC-REPO-02_run2.txt
- answer has no mapping row: TC-REPO-02_run3.txt
- answer has no mapping row: TC-REPO-02_run4.txt
- answer has no mapping row: TC-REPO-02_run5.txt
- answer has no mapping row: TC-REPO-05_run1.txt
- answer has no mapping row: TC-REPO-05_run2.txt
- answer has no mapping row: TC-REPO-05_run3.txt
- answer has no mapping row: TC-REPO-05_run4.txt
- answer has no mapping row: TC-REPO-05_run5.txt
- answer has no mapping row: TC-XFILE-01_run1.txt
- answer has no mapping row: TC-XFILE-01_run2.txt
- answer has no mapping row: TC-XFILE-01_run3.txt
- answer has no mapping row: TC-XFILE-01_run4.txt
- answer has no mapping row: TC-XFILE-01_run5.txt
- answer has no mapping row: TC-XFILE-02_run1.txt
- answer has no mapping row: TC-XFILE-02_run2.txt
- answer has no mapping row: TC-XFILE-02_run3.txt
- answer has no mapping row: TC-XFILE-02_run4.txt
- answer has no mapping row: TC-XFILE-02_run5.txt
- answer has no mapping row: TC-XFILE-03_run1.txt
- answer has no mapping row: TC-XFILE-03_run2.txt
- answer has no mapping row: TC-XFILE-03_run3.txt
- answer has no mapping row: TC-XFILE-03_run4.txt
- answer has no mapping row: TC-XFILE-03_run5.txt
- answer has no mapping row: TC-DEP-03_run1.txt
- answer has no mapping row: TC-DEP-03_run2.txt
- answer has no mapping row: TC-DEP-03_run3.txt
- answer has no mapping row: TC-DEP-03_run4.txt
- answer has no mapping row: TC-DEP-03_run5.txt
- answer has no mapping row: TC-DEP-04_run1.txt
- answer has no mapping row: TC-DEP-04_run2.txt
- answer has no mapping row: TC-DEP-04_run3.txt
- answer has no mapping row: TC-DEP-04_run4.txt
- answer has no mapping row: TC-DEP-04_run5.txt
- answer has no mapping row: TC-FILE-03_run1.txt
- answer has no mapping row: TC-FILE-03_run2.txt
- answer has no mapping row: TC-FILE-03_run3.txt
- answer has no mapping row: TC-FILE-03_run4.txt
- answer has no mapping row: TC-FILE-03_run5.txt
- answer has no mapping row: TC-FILE-04_run1.txt
- answer has no mapping row: TC-FILE-04_run2.txt
- answer has no mapping row: TC-FILE-04_run3.txt
- answer has no mapping row: TC-FILE-04_run4.txt
- answer has no mapping row: TC-FILE-04_run5.txt
- answer has no mapping row: TC-FUP-05_run1.txt
- answer has no mapping row: TC-FUP-05_run2.txt
- answer has no mapping row: TC-FUP-05_run3.txt
- answer has no mapping row: TC-FUP-05_run4.txt
- answer has no mapping row: TC-FUP-05_run5.txt
- answer has no mapping row: TC-REPO-03_run1.txt
- answer has no mapping row: TC-REPO-03_run2.txt
- answer has no mapping row: TC-REPO-03_run3.txt
- answer has no mapping row: TC-REPO-03_run4.txt
- answer has no mapping row: TC-REPO-03_run5.txt
- answer has no mapping row: TC-REPO-04_run1.txt
- answer has no mapping row: TC-REPO-04_run2.txt
- answer has no mapping row: TC-REPO-04_run3.txt
- answer has no mapping row: TC-REPO-04_run4.txt
- answer has no mapping row: TC-REPO-04_run5.txt
- answer has no mapping row: TC-XFILE-04_run1.txt
- answer has no mapping row: TC-XFILE-04_run2.txt
- answer has no mapping row: TC-XFILE-04_run3.txt
- answer has no mapping row: TC-XFILE-04_run4.txt
- answer has no mapping row: TC-XFILE-04_run5.txt
- answer has no mapping row: TC-XFILE-05_run1.txt
- answer has no mapping row: TC-XFILE-05_run2.txt
- answer has no mapping row: TC-XFILE-05_run3.txt
- answer has no mapping row: TC-XFILE-05_run4.txt
- answer has no mapping row: TC-XFILE-05_run5.txt
