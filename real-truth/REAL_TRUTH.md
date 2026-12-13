# REAL_TRUTH — huggingface/smolagents

Author-approved real-repository ground truth for Code0 QA cases. Approvals: the 20-question
proposal and proposed source citations were approved on 2026-12-12. Machine checks are in
`tools/verify_real_truth.py`; all paths are relative to `test-repo/`.

- Clone: `test-repo/`
- Observed HEAD: `cc4678498680a31d22755137c40b4d62e78c2ff1` (`v1.0.0-970-gcc46784`)
- `PINNED_COMMIT.txt` remains an author task; this truth is tied to the observed HEAD above.
- Questions: 20; categories: repo-overview 3, file-level 4, function-level 4, cross-file 4,
  dependency 3, follow-up-chain 2.

| ID | Category | Question | Must include | Evidence | Verified by |
|---|---|---|---|---|---|
| RT-01 | repo-overview | Where does the smolagents package source live, and what version does src/smolagents/__init__.py declare? | `src/smolagents`, `__version__`, `1.27.0.dev0` | `src/smolagents/__init__.py:17` | author-grep |
| RT-02 | repo-overview | How is the top-level smolagents API assembled in __init__.py, and which modules are re-exported by star imports? | `src/smolagents/__init__.py`, `star`, `cli`, `agents`, `__version__` | `src/smolagents/__init__.py:20` | ast |
| RT-03 | repo-overview | Which three files under src/smolagents are largest by line count, and how many lines does each have? | `models.py`, `2327`, `agents.py`, `1815`, `local_python_executor.py`, `1796` | `src/smolagents/models.py:469` | ast |
| RT-04 | file-level | Which file makes python -m smolagents work, and which function does it call? | `__main__.py`, `cli.py`, `main` | `src/smolagents/cli.py:262` | ast |
| RT-05 | file-level | Which file defines AgentMemory, and which classes directly inherit from MemoryStep? | `memory.py`, `AgentMemory`, `ActionStep`, `PlanningStep`, `TaskStep`, `SystemPromptStep`, `FinalAnswerStep` | `src/smolagents/memory.py:51` | ast |
| RT-06 | file-level | Which file defines Model and ApiModel, and which classes directly subclass ApiModel? | `models.py`, `Model`, `ApiModel`, `LiteLLMModel`, `InferenceClientModel`, `OpenAIModel`, `AmazonBedrockModel` | `src/smolagents/models.py:1293` | ast |
| RT-07 | file-level | Which module defines TOOL_MAPPING, and which three tool classes does it register? | `default_tools.py`, `TOOL_MAPPING`, `PythonInterpreterTool`, `DuckDuckGoSearchTool`, `VisitWebpageTool` | `src/smolagents/default_tools.py:678` | author-grep |
| RT-08 | function-level | What common base class do CodeAgent and ToolCallingAgent share, and is it abstract? | `agents.py`, `CodeAgent`, `ToolCallingAgent`, `MultiStepAgent`, `ABC` | `src/smolagents/agents.py:268` | ast |
| RT-09 | function-level | What is the signature of the base Model.generate, and what happens if a subclass does not implement it? | `models.py`, `generate`, `messages`, `stop_sequences`, `tools_to_call_from`, `NotImplementedError` | `src/smolagents/models.py:570` | ast |
| RT-10 | function-level | What is the inheritance relationship among BaseTool, Tool, and PipelineTool, and which file defines them? | `tools.py`, `BaseTool`, `Tool`, `PipelineTool`, `ABC` | `src/smolagents/tools.py:98` | ast |
| RT-11 | function-level | Which file defines RunResult, and what are its five stored fields? | `agents.py`, `RunResult`, `output`, `state`, `steps`, `token_usage`, `timing` | `src/smolagents/agents.py:211` | ast |
| RT-12 | cross-file | Which modules import FinalAnswerStep from the memory module, excluding the package __init__.py? | `agents.py`, `gradio_ui.py`, `FinalAnswerStep`, `memory` | `src/smolagents/gradio_ui.py:24` | ast |
| RT-13 | cross-file | Which production modules import the default_tools module directly, excluding the package __init__.py? | `agents.py`, `remote_executors.py`, `cli.py`, `default_tools` | `src/smolagents/agents.py:48` | ast |
| RT-14 | cross-file | Where is get_source defined, and which modules import it? | `utils.py`, `get_source`, `tools.py`, `tool_validation.py` | `src/smolagents/utils.py:376` | ast |
| RT-15 | cross-file | In run_smolagent, which agent classes are instantiated for the code and tool_calling action types, and which module defines them? | `cli.py`, `run_smolagent`, `CodeAgent`, `ToolCallingAgent`, `agents.py` | `src/smolagents/cli.py:248` | author-grep |
| RT-16 | dependency | Which six runtime dependencies are declared in [project].dependencies in pyproject.toml? | `huggingface-hub`, `requests`, `rich`, `jinja2`, `pillow`, `python-dotenv` | `pyproject.toml:15` | author-grep |
| RT-17 | dependency | Which module uses Jinja2, and which symbols does it use to render templates? | `agents.py`, `jinja2`, `Template`, `StrictUndefined`, `populate_template` | `src/smolagents/agents.py:103` | ast |
| RT-18 | dependency | In the CLI, what is the default --model-type, and which four model classes can load_model instantiate? (Chain Q1) | `InferenceClientModel`, `OpenAIModel`, `LiteLLMModel`, `TransformersModel`, `cli.py`, `load_model` | `src/smolagents/cli.py:57` | author-grep |
| RT-19 | follow-up-chain | Where is InferenceClientModel defined, and which client dependency does its create_client method instantiate? (Chain Q2) | `models.py`, `InferenceClientModel`, `create_client`, `InferenceClient`, `huggingface_hub` | `src/smolagents/models.py:1653` | ast |
| RT-20 | follow-up-chain | For the CLI's default model type, which environment variable does load_model read as the token fallback? (Chain Q3) | `HF_API_KEY`, `cli.py`, `load_model` | `src/smolagents/cli.py:212` | author-grep |

## Follow-up chain

RT-18 -> RT-19 -> RT-20: default CLI model type, then its class/client, then the CLI token
fallback for that same model. RT-19 and RT-20 presuppose RT-18's answer.

## Notes

- **RT-01**: The package is under src/smolagents; the version is declared directly in __init__.py and there is no version.py.
- **RT-02**: Fourteen modules are re-exported with star imports; cli is imported last and the preceding noqa notes the circular dependency.
- **RT-03**: Line counts use splitlines() at the approved clone; tools.py (1422) and remote_executors.py (1076) are next.
- **RT-04**: __main__.py imports main from smolagents.cli and calls it at module execution.
- **RT-05**: AgentMemory is defined in memory.py as a container; five classes directly subclass MemoryStep.
- **RT-06**: Only these four classes directly subclass ApiModel; other model classes subclass Model, LiteLLMModel or OpenAIModel.
- **RT-07**: TOOL_MAPPING registers exactly these three tools; WebSearchTool is defined but is not a mapping member.
- **RT-08**: Both agents inherit MultiStepAgent, whose direct base is ABC.
- **RT-09**: Model.generate declares the base interface and raises NotImplementedError; subclasses implement it.
- **RT-10**: BaseTool is abstract; Tool extends BaseTool; PipelineTool extends Tool; all are in tools.py.
- **RT-11**: messages is a deprecated property returning steps; it is not one of the stored dataclass fields.
- **RT-12**: Only agents.py (relative import) and gradio_ui.py (absolute import) import FinalAnswerStep outside __init__.py.
- **RT-13**: The three direct importers are agents.py, remote_executors.py and cli.py; __init__.py is excluded by the question.
- **RT-14**: get_source is defined in utils.py and imported by tools.py and tool_validation.py.
- **RT-15**: run_smolagent maps action_type code to CodeAgent and tool_calling to ToolCallingAgent; both classes are defined in agents.py.
- **RT-16**: These are the six core project dependencies; test and optional integrations are separate extras.
- **RT-17**: agents.py imports Template and StrictUndefined; populate_template renders with StrictUndefined.
- **RT-18**: The default model type is InferenceClientModel; load_model handles these four classes and rejects other values.
- **RT-19**: InferenceClientModel is defined in models.py; create_client locally imports InferenceClient from huggingface_hub.
- **RT-20**: load_model passes api_key or HF_API_KEY for InferenceClientModel; the class-level fallback is HF_TOKEN, not this CLI fallback.
