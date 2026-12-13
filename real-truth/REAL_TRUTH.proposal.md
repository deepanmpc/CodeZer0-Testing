# REAL_TRUTH proposal (awaiting author review)

Status: **draft proposal only.** `REAL_TRUTH.json` and `REAL_TRUTH.md` will be written only after the
author approves or edits this table. Nothing here is marked verified.

- Repo: `https://github.com/huggingface/smolagents`
- Clone: `test-repo/`
- Observed HEAD: `cc4678498680a31d22755137c40b4d62e78c2ff1` (`v1.0.0-970-gcc46784`)
- Note: `PINNED_COMMIT.txt` is still blank; the author must fill it. The facts below are tied to the
  observed HEAD above.
- Package: `src/smolagents` (19 Python files, 13,033 lines by `splitlines()`).
- Machine candidate source: `real-truth/REAL_TRUTH.draft.json`.
- Verifier: `tools/verify_real_truth.py` (AST checks + author `path:line` evidence).

The `Check` column is the proposed verification method. `ast` facts are mechanically proved;
`grep` facts still require the author's evidence line. The final JSON adds `checks` for the AST
claims and an `evidence` string for every question.

## Questions (20)

| ID | Category | Question | Must include | Must not include | Check / 2-minute proof |
|---|---|---|---|---|---|
| RT-01 | repo-overview | Where does the smolagents package source live, and what version does `src/smolagents/__init__.py` declare? | `src/smolagents`, `__version__`, `1.27.0.dev0` | `version.py`, `0.1.0` | grep: `sed -n '17p' src/smolagents/__init__.py` (grep) |
| RT-02 | repo-overview | How is the top-level `smolagents` API assembled in `__init__.py`, and which modules are re-exported by star imports? | `src/smolagents/__init__.py`, `star`, `cli`, `agents`, `__version__` | `vision_web_browser.py`, `tool_validation.py`, `_function_type_hints_utils.py` | `grep -n "import \*" src/smolagents/__init__.py` (grep) |
| RT-03 | repo-overview | Which three files under `src/smolagents` are largest by line count, and how many lines does each have? | `models.py`, `2327`, `agents.py`, `1815`, `local_python_executor.py`, `1796` | `tools.py`, `remote_executors.py` | `wc -l src/smolagents/*.py \| sort -n \| tail -4` (ast) |
| RT-04 | file-level | Which file makes `python -m smolagents` work, and which function does it call? | `__main__.py`, `cli.py`, `main` | `vision_web_browser.py`, `gradio_ui.py` | `cat src/smolagents/__main__.py`; `cli.py:262` (ast) |
| RT-05 | file-level | Which file defines `AgentMemory`, and which classes directly inherit from `MemoryStep`? | `memory.py`, `AgentMemory`, `ActionStep`, `PlanningStep`, `TaskStep`, `SystemPromptStep`, `FinalAnswerStep` | `ToolCall`, `CallbackRegistry` | `grep -n "class .*MemoryStep\|class AgentMemory" src/smolagents/memory.py` (ast) |
| RT-06 | file-level | Which file defines `Model` and `ApiModel`, and which classes directly subclass `ApiModel`? | `models.py`, `Model`, `ApiModel`, `LiteLLMModel`, `InferenceClientModel`, `OpenAIModel`, `AmazonBedrockModel` | `TransformersModel`, `LlamaCppModel`, `AzureOpenAIModel`, `LiteLLMRouterModel` | `grep -n "^class .*ApiModel" src/smolagents/models.py` (ast) |
| RT-07 | file-level | Which module defines `TOOL_MAPPING`, and which three tool classes does it register? | `default_tools.py`, `TOOL_MAPPING`, `PythonInterpreterTool`, `DuckDuckGoSearchTool`, `VisitWebpageTool` | `WebSearchTool`, `GoogleSearchTool`, `WikipediaSearchTool`, `FinalAnswerTool` | `sed -n '678,685p' src/smolagents/default_tools.py` (grep) |
| RT-08 | function-level | What common base class do `CodeAgent` and `ToolCallingAgent` share, and is it abstract? | `agents.py`, `CodeAgent`, `ToolCallingAgent`, `MultiStepAgent`, `ABC` | `Model`, `BaseTool` | `grep -n "^class \(CodeAgent\|ToolCallingAgent\|MultiStepAgent\)" src/smolagents/agents.py` (ast) |
| RT-09 | function-level | What is the signature of the base `Model.generate`, and what happens if a subclass does not implement it? | `models.py`, `generate`, `messages`, `stop_sequences`, `tools_to_call_from`, `NotImplementedError` | `create_client` | `sed -n '570,595p' src/smolagents/models.py` (ast) |
| RT-10 | function-level | What is the inheritance relationship among `BaseTool`, `Tool`, and `PipelineTool`, and which file defines them? | `tools.py`, `BaseTool`, `Tool`, `PipelineTool`, `ABC` | `default_tools.py`, `SimpleTool` | `grep -n "^class \(BaseTool\|Tool\|PipelineTool\)" src/smolagents/tools.py` (ast) |
| RT-11 | function-level | Which file defines `RunResult`, and what are its five stored fields? | `agents.py`, `RunResult`, `output`, `state`, `steps`, `token_usage`, `timing` | `messages`, `max_steps` | `sed -n '196,215p' src/smolagents/agents.py` (ast) |
| RT-12 | cross-file | Which modules import `FinalAnswerStep` from the memory module, excluding the package `__init__.py`? | `agents.py`, `gradio_ui.py`, `FinalAnswerStep`, `memory` | `models.py`, `utils.py`, `tools.py` | `grep -rn "FinalAnswerStep" src/smolagents/agents.py src/smolagents/gradio_ui.py` (ast) |
| RT-13 | cross-file | Which production modules import the `default_tools` module directly, excluding the package `__init__.py`? | `agents.py`, `remote_executors.py`, `cli.py`, `default_tools` | `models.py`, `tools.py`, `gradio_ui.py` | `grep -rn "import .*default_tools" src/smolagents --include='*.py'` (ast) |
| RT-14 | cross-file | Where is `get_source` defined, and which modules import it? | `utils.py`, `get_source`, `tools.py`, `tool_validation.py` | `agents.py`, `default_tools.py`, `memory.py` | `grep -rn "get_source" src/smolagents/utils.py src/smolagents/tools.py src/smolagents/tool_validation.py` (ast) |
| RT-15 | cross-file | In `run_smolagent`, which agent classes are instantiated for the `code` and `tool_calling` action types, and which module defines them? | `cli.py`, `run_smolagent`, `CodeAgent`, `ToolCallingAgent`, `agents.py` | `models.py`, `default_tools.py`, `GradioUI` | `sed -n '247,258p' src/smolagents/cli.py` (ast) |
| RT-16 | dependency | Which six runtime dependencies are declared in `[project].dependencies` in `pyproject.toml`? | `huggingface-hub`, `requests`, `rich`, `jinja2`, `pillow`, `python-dotenv` | `pytest`, `ruff`, `torch`, `openai`, `litellm`, `transformers` | `sed -n '14,22p' pyproject.toml` (grep) |
| RT-17 | dependency | Which module uses Jinja2, and which symbols does it use to render templates? | `agents.py`, `jinja2`, `Template`, `StrictUndefined`, `populate_template` | `cli.py`, `utils.py` | `grep -n "jinja2\|Template\|populate_template" src/smolagents/agents.py \| head` (ast) |
| RT-18 | dependency | In the CLI, what is the default `--model-type`, and which four model classes can `load_model` instantiate? (Chain Q1) | `InferenceClientModel`, `OpenAIModel`, `LiteLLMModel`, `TransformersModel`, `cli.py`, `load_model` | `AmazonBedrockModel`, `NvidiaModel`, `AzureOpenAIModel` | `sed -n '54,59p;188,216p' src/smolagents/cli.py` (grep + ast) |
| RT-19 | follow-up-chain | Where is `InferenceClientModel` defined, and which client dependency does its `create_client` method instantiate? (Chain Q2) | `models.py`, `InferenceClientModel`, `create_client`, `InferenceClient`, `huggingface_hub` | `openai`, `requests` | `sed -n '1553p;1651,1655p' src/smolagents/models.py` (ast) |
| RT-20 | follow-up-chain | For the CLI's default model type, which environment variable does `load_model` read as the token fallback? (Chain Q3) | `HF_API_KEY`, `cli.py`, `load_model` | `OPENAI_API_KEY` | `sed -n '209,214p' src/smolagents/cli.py` (grep) |

## Follow-up chain

RT-18 → RT-19 → RT-20 is one 3-question sequence. RT-18 identifies the default
`InferenceClientModel` and the four classes `load_model` can construct; RT-19 locates that class and
its Hugging Face client; RT-20 asks for the CLI-level token environment variable for that same model.
RT-19 and RT-20 cannot be answered confidently without RT-18's answer.

## Proposed evidence anchors

These are starting citations for the author to confirm or replace. The verifier checks that the
cited line exists and mentions the associated symbol; it does not treat this proposal as evidence.

| ID | Proposed evidence | Anchor |
|---|---|---|
| RT-01 | `src/smolagents/__init__.py:17` | `__version__ = "1.27.0.dev0"` |
| RT-02 | `src/smolagents/__init__.py:20` | `from .agents import *` |
| RT-03 | `src/smolagents/models.py:469` | `class Model:` |
| RT-04 | `src/smolagents/cli.py:262` | `def main()` |
| RT-05 | `src/smolagents/memory.py:51` | `class ActionStep(MemoryStep)` |
| RT-06 | `src/smolagents/models.py:1293` | `class LiteLLMModel(ApiModel)` |
| RT-07 | `src/smolagents/default_tools.py:678` | `TOOL_MAPPING = {` |
| RT-08 | `src/smolagents/agents.py:268` | `class MultiStepAgent(ABC)` |
| RT-09 | `src/smolagents/models.py:570` | `def generate(` |
| RT-10 | `src/smolagents/tools.py:98` | `class BaseTool(ABC)` |
| RT-11 | `src/smolagents/agents.py:211` | `output: Any \| None` |
| RT-12 | `src/smolagents/gradio_ui.py:24` | `from smolagents.memory import ActionStep, FinalAnswerStep` |
| RT-13 | `src/smolagents/agents.py:48` | `from .default_tools import TOOL_MAPPING, FinalAnswerTool` |
| RT-14 | `src/smolagents/utils.py:376` | `def get_source(obj)` |
| RT-15 | `src/smolagents/cli.py:248` | `agent = CodeAgent(` |
| RT-16 | `pyproject.toml:15` | `"huggingface-hub>=0.31.2"` |
| RT-17 | `src/smolagents/agents.py:103` | `Template(template, undefined=StrictUndefined)` |
| RT-18 | `src/smolagents/cli.py:57` | `default="InferenceClientModel"` |
| RT-19 | `src/smolagents/models.py:1653` | `from huggingface_hub import InferenceClient` |
| RT-20 | `src/smolagents/cli.py:212` | `token=api_key or os.getenv("HF_API_KEY")` |

## Notes / exclusions

- `RunResult.messages` is only a deprecated property that returns `steps`; it is not a stored field.
- Direct `ApiModel` subclasses are `LiteLLMModel`, `InferenceClientModel`, `OpenAIModel`,
  `AmazonBedrockModel`; the other model classes subclass `Model`, `LiteLLMModel` or `OpenAIModel`.
- `WebSearchTool` is defined in `default_tools.py` but is not in `TOOL_MAPPING`.
- `utils.py` imports `AgentLogger` from `memory` only under `TYPE_CHECKING`; that is why RT-12
  restricts the question to `FinalAnswerStep` importers.
- Candidate facts and approximate callers are in `real-truth/REAL_TRUTH.draft.json`; they are marked
  `verified_by: "draft"` and must not be used in the workbook.
