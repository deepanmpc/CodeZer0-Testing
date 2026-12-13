# Smolagents test steps — one by one

Product under test: **Code0 2.3.2 only**.
Repo under test material: `test-repo/` = huggingface/smolagents at commit
`cc4678498680a31d22755137c40b4d62e78c2ff1`. Do not pull. Do not edit files.

How we work: **You** ask Code0 in VS Code. **You send me the exact answer text.**
I save it to `answers/`, score it, and fill the workbook. Never edit an answer before you send it.

> **Author decision (2026-12-13): we run 5 times for main cases.**
> Main cases: `TC-REPO-01` (done, Pass 5/5), `TC-FILE-01`, `TC-XFILE-01`, `TC-DEP-01`, `TC-FUP-04`.
> For each main case: 5 runs, new chat every run, exact question, save run1 to run5.
> Pass needs at least 4 of 5 correct answers. A case stays `Not Run` until run5 exists.
> Exception: `TC-FUP-01` -> `TC-FUP-02` -> `TC-FUP-03` is 1 run each in one shared chat.

## Setup — do this once

1. Open VS Code.
2. Open folder `test-repo`. Path: `/Users/deepandee/Desktop/FRIGGA_Tester/test-repo`
3. Sign in to Code0.
4. Open the Code0 panel.
5. Wait until Code0 shows the repo is ready / indexed. If you do not see a ready sign, wait 1 minute.
6. Do not change Code0 settings. Do not change repo files.
7. Close heavy apps if you can. This keeps times fair.

## Rule for most tests — 5 runs

1. Open a **new chat** in Code0. A new chat has no old questions.
2. Copy the question **exactly**. Do not add words. Do not change words.
3. Press Enter / Send.
4. Wait until the answer stops. Do not press Stop.
5. Copy the full answer text. Send it to me.
6. Tell me the time: start a stopwatch at Send, stop it at the end. Write the seconds.
7. Take one screenshot. Name it as shown under that test.
8. Repeat steps 1–7 until you have run1 to run5.
9. Send runs one by one. Wait for my reply after each run.

## Batch 3 — core questions (45 runs)

### 1. TC-REPO-01 (RT-04) — runs 1–5
Question:
```
Which file makes python -m smolagents work, and which function does it call?
```
Correct facts (for my check, not for you to tell Code0): `__main__.py`, `cli.py`, `main`.
Screenshot name: `evidence/TC-REPO-01_run<N>.png`

### 2. TC-REPO-02 (RT-03) — runs 1–5
Question:
```
Which three files under src/smolagents are largest by line count, and how many lines does each have?
```
Correct facts: `models.py` 2327, `agents.py` 1815, `local_python_executor.py` 1796.
Screenshot name: `evidence/TC-REPO-02_run<N>.png`

### 3. TC-FILE-01 (RT-08) — runs 1–5
Question:
```
What common base class do CodeAgent and ToolCallingAgent share, and is it abstract?
```
Correct facts: `agents.py`, `CodeAgent`, `ToolCallingAgent`, `MultiStepAgent`, `ABC`.
Screenshot name: `evidence/TC-FILE-01_run<N>.png`

### 4. TC-FILE-02 (RT-09) — runs 1–5
Question:
```
What is the signature of the base Model.generate, and what happens if a subclass does not implement it?
```
Correct facts: `models.py`, `generate`, `messages`, `stop_sequences`, `tools_to_call_from`, `NotImplementedError`.
Screenshot name: `evidence/TC-FILE-02_run<N>.png`

### 5. TC-XFILE-01 (RT-12) — runs 1–5
Question:
```
Which modules import FinalAnswerStep from the memory module, excluding the package __init__.py?
```
Correct facts: `agents.py`, `gradio_ui.py`, `FinalAnswerStep`, `memory`.
Screenshot name: `evidence/TC-XFILE-01_run<N>.png`

### 6. TC-XFILE-02 (RT-13) — runs 1–5
Question:
```
Which production modules import the default_tools module directly, excluding the package __init__.py?
```
Correct facts: `agents.py`, `remote_executors.py`, `cli.py`, `default_tools`.
Screenshot name: `evidence/TC-XFILE-02_run<N>.png`

### 7. TC-XFILE-03 (RT-14) — runs 1–5
Question:
```
Where is get_source defined, and which modules import it?
```
Correct facts: `utils.py`, `get_source`, `tools.py`, `tool_validation.py`.
Screenshot name: `evidence/TC-XFILE-03_run<N>.png`

### 8. TC-DEP-01 (RT-16) — runs 1–5
Question:
```
Which six runtime dependencies are declared in [project].dependencies in pyproject.toml?
```
Correct facts: `huggingface-hub`, `requests`, `rich`, `jinja2`, `pillow`, `python-dotenv`.
Screenshot name: `evidence/TC-DEP-01_run<N>.png`

### 9. TC-DEP-02 (RT-17) — runs 1–5
Question:
```
Which module uses Jinja2, and which symbols does it use to render templates?
```
Correct facts: `agents.py`, `jinja2`, `Template`, `StrictUndefined`, `populate_template`.
Screenshot name: `evidence/TC-DEP-02_run<N>.png`

After run5 of each test: I run `check` + `score`, then I record Pass or Fail in the workbook.
Pass needs at least 4 of 5 answers with all correct facts, and no wrong prohibited fact.

## Batch 4 — follow-ups and timing (18 runs)

### 10. TC-FUP-01 → TC-FUP-02 → TC-FUP-03 — ONE chat, 1 run each, in this order
Do **not** open a new chat between these three. Do not reload VS Code.

Step 1 — TC-FUP-01 (RT-18), new chat:
```
In the CLI, what is the default --model-type, and which four model classes can load_model instantiate?
```
Correct facts: `InferenceClientModel`, `OpenAIModel`, `LiteLLMModel`, `TransformersModel`, `cli.py`, `load_model`.

Step 2 — TC-FUP-02 (RT-19), **same chat**:
```
Where is InferenceClientModel defined, and which client dependency does its create_client method instantiate?
```
Correct facts: `models.py`, `InferenceClientModel`, `create_client`, `InferenceClient`, `huggingface_hub`.

Step 3 — TC-FUP-03 (RT-20), **same chat**:
```
For the CLI's default model type, which environment variable does load_model read as the token fallback?
```
Correct facts: `HF_API_KEY`, `cli.py`, `load_model`.

Send me each answer after Code0 finishes it. Keep the chat open.

### 11. TC-FUP-04 (RT-08) — runs 1–5, new chat each run
Question: same as TC-FILE-01.
```
What common base class do CodeAgent and ToolCallingAgent share, and is it abstract?
```
This test also checks: all 5 answers agree with each other.

### 12. TC-FILE-05 (RT-06) — runs 1–5, new chat each run, note the time each run
Question:
```
Which file defines Model and ApiModel, and which classes directly subclass ApiModel?
```
Correct facts: `models.py`, `Model`, `ApiModel`, `LiteLLMModel`, `InferenceClientModel`, `OpenAIModel`, `AmazonBedrockModel`.
Write the seconds for every run.

### 13. TC-REPO-05 (RT-01) — indexing test, 5 cycles — do this last
Question:
```
Where does the smolagents package source live, and what version does src/smolagents/__init__.py declare?
```
Correct facts: `src/smolagents`, `__version__`, `1.27.0.dev0`.

For each cycle 1–5:
1. Close all VS Code windows.
2. Clear the Code0 workspace index/cache. Use the way Code0 shows in its panel. Write down the exact way you did it. Send it to me first if you are not sure.
3. Open `test-repo` again. Start the stopwatch when the window opens.
4. Stop the stopwatch when Code0 shows ready/indexed. Write the seconds.
5. Ask the question above. Send me the answer and the indexing seconds.

Steps for this test are special. We will do them together when you reach this test.

## What you send me for each run

Copy this form. Fill it. Paste no other words into the answer text.

```
Test: TC-REPO-01 run1
Seconds: __
Screenshot: yes / no
Answer:
<paste the full Code0 answer here, exactly as shown>
```

If Code0 shows an error, send the exact error text in the Answer part. Do not write your own summary.

## What I do with each result

1. I save your text to `answers/<TC-ID>_run<N>.txt`. I do not edit it.
2. After run5, I run `h2_workflow.py check` and `score`.
3. I fill Actual Result, Status, Evidence, Run Date, Code0 Version 2.3.2 in `out/QA_Workbook.xlsx`.
4. If an answer is wrong in 3 or more of 5 runs, I draft a bug. I show it to you. You confirm it.
5. I tell you the next run number.
