"""Build the Code0 QA workbook from approved ground truth.

The generator never invents results. It refuses to overwrite author-entered results
unless ``--force`` is given; ``--merge`` preserves author results by test-case ID.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.worksheet import Worksheet

TOOLKIT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = TOOLKIT_ROOT / "out" / "QA_Workbook.xlsx"
GT_PATH = TOOLKIT_ROOT / "oracle-repo" / "GROUND_TRUTH.json"
RT_PATH = TOOLKIT_ROOT / "real-truth" / "REAL_TRUTH.json"
PIN_PATH = TOOLKIT_ROOT / "PINNED_COMMIT.txt"

PENDING_PIN = "[PENDING AUTHOR PIN]"
BASELINE = "[SET AFTER BASELINE]"

SCENARIOS = {
    "S1": "Installation and onboarding",
    "S2": "Repository understanding",
    "S3": "File and function investigation",
    "S4": "Cross-file and module investigation",
    "S5": "Dependency and relationship investigation",
    "S6": "Repeated and follow-up questions",
    "S7": "Response consistency and accuracy against source",
    "S8": "Error handling and recovery",
}
AREAS = ["INS", "REPO", "FILE", "XFILE", "DEP", "FUP", "ERR", "USA"]
AREA_TARGETS = {"INS": 5, "REPO": 5, "FILE": 5, "XFILE": 5, "DEP": 4, "FUP": 5, "ERR": 4, "USA": 3}
INVESTIGATION_SCENARIOS = {"S2", "S3", "S4", "S5", "S6"}

TEST_CASE_HEADERS = [
    "Test Case ID",
    "Area",
    "Scenario",
    "Preconditions",
    "Test Steps",
    "Test Data/Question",
    "Expected Result",
    "Actual Result",
    "Status",
    "Priority",
    "Type",
    "Regression?",
    "Evidence",
    "Run Date",
    "Code0 Version",
    "Linked Bug",
    "Notes",
    "Repo",
    "Pinned Commit",
    "Scenario Key",
]
RESULT_FIELDS = [
    "Actual Result",
    "Status",
    "Evidence",
    "Run Date",
    "Code0 Version",
    "Linked Bug",
    "Notes",
]
BUG_HEADERS = [
    "Bug ID",
    "Title",
    "Classification",
    "Severity",
    "Priority",
    "Linked TC",
    "Reproducibility",
    "Status",
    "Evidence",
    "Retest Result",
]
RETEST_HEADERS = ["Date", "Item (TC/BUG)", "Code0 Version", "Action", "Result", "Notes"]
AUTOMATION_HEADERS = [
    "Run ID",
    "Date",
    "Suite",
    "Test",
    "Result",
    "Duration",
    "Environment (local/pipeline)",
    "Artifact link",
]
ENVIRONMENT_KEYS = [
    "Test date(s)",
    "Operating system (name, version, architecture)",
    "VS Code version",
    "Code0 version (and install source)",
    "Python version",
    "Display / scaling",
    "Locale",
    "Real repo URL",
    "Real repo release tag",
    "Real repo full commit hash",
    "Oracle repo URL",
    "Oracle repo release tag",
    "Oracle repo full commit hash",
    "Clean-profile command",
    "Code0 output channel",
    "Extension host log path",
    "Developer Tools console path",
    "Other log locations",
    "Notes / deviations",
]

HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF")
HEADER_ALIGNMENT = Alignment(horizontal="center", vertical="center", wrap_text=True)
BODY_ALIGNMENT = Alignment(vertical="top", wrap_text=True)
THIN_BORDER = Border(
    left=Side(style="thin", color="D9E2F3"),
    right=Side(style="thin", color="D9E2F3"),
    top=Side(style="thin", color="D9E2F3"),
    bottom=Side(style="thin", color="D9E2F3"),
)
STATUS_STYLES = {
    "Pass": ("C6EFCE", "006100"),
    "Fail": ("FFC7CE", "9C0006"),
    "Blocked": ("FFEB9C", "9C6500"),
    "Not Run": ("D9D9D9", "3F3F3F"),
}


class WorkbookSafetyError(RuntimeError):
    """Raised when regeneration would destroy author-entered data."""


@dataclass(frozen=True)
class PinRecord:
    """Pinned commit values read from PINNED_COMMIT.txt."""

    real_commit: str
    oracle_commit: str

    def for_repo(self, repo: str) -> str:
        if repo == "smolagents":
            return self.real_commit or PENDING_PIN
        if repo == "oracle":
            return self.oracle_commit or PENDING_PIN
        return "n/a"


@dataclass(frozen=True)
class Case:
    """One generated test case."""

    tc_id: str
    area: str
    scenario_key: str
    preconditions: str
    steps: tuple[str, ...]
    test_data: str
    expected: str
    priority: str
    case_type: str
    regression: str
    repo: str

    @property
    def scenario(self) -> str:
        return SCENARIOS[self.scenario_key]

    @property
    def steps_text(self) -> str:
        return "\n".join(f"{i}. {step}" for i, step in enumerate(self.steps, start=1))


@dataclass
class ExistingData:
    """Author-entered values read from an existing workbook."""

    cases: dict[str, dict[str, Any]]
    environment: dict[str, Any]
    bugs: list[dict[str, Any]]
    retests: list[dict[str, Any]]
    automation: list[dict[str, Any]]
    has_author_data: bool


def load_truth(path: Path) -> dict[str, dict[str, Any]]:
    records = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(records, list):
        raise ValueError(f"{path} must contain a JSON list")
    return {record["id"]: record for record in records}


def load_pins() -> PinRecord:
    if not PIN_PATH.is_file():
        return PinRecord("", "")
    text = PIN_PATH.read_text(encoding="utf-8")
    real_part, _, tail = text.partition("Oracle repository")
    oracle_part = tail if tail else ""

    def commit(section: str) -> str:
        match = re.search(r"Full commit hash:\s*(\S+)", section)
        return match.group(1).strip() if match else ""

    return PinRecord(commit(real_part), commit(oracle_part))


def repo_label(repo: str) -> str:
    if repo == "smolagents":
        return "pinned smolagents repository (test-repo/)"
    if repo == "oracle":
        return "published oracle repository (shoplite)"
    return "supported test repository"


def quote_facts(facts: list[str]) -> str:
    return ", ".join(f'"{fact}"' for fact in facts)


def expected_for(record: dict[str, Any], *, mode: str, extra: str = "") -> str:
    required = quote_facts(record["must_include"])
    prohibited = quote_facts(record.get("must_not_include", []))
    if mode == "single":
        text = f"The saved answer must contain every required fact: {required}."
        if prohibited:
            text += f" It must not contain any prohibited fact: {prohibited}."
    elif mode == "all":
        text = (
            f"All 5 saved answers must contain every required fact: {required}; "
            "the five answers must agree on those facts and must not contradict each other."
        )
        if prohibited:
            text += f" No answer may contain any prohibited fact: {prohibited}."
    else:
        text = (
            f"Accuracy: at least 4 of 5 saved answers must contain every required fact: {required}."
        )
        if prohibited:
            text += f" No saved answer may contain any prohibited fact: {prohibited}."
    text += " Score fact presence from the saved answer text, not from expected wording."
    if extra:
        text += f" {extra}"
    return text


def common_preconditions(repo: str) -> str:
    if repo == "smolagents":
        detail = (
            "The pinned smolagents workspace is open at the commit recorded in PINNED_COMMIT.txt."
        )
    elif repo == "oracle":
        detail = "The published oracle repository is open at its pinned commit."
    else:
        detail = "A supported repository is open for the recovery question."
    return (
        f"{detail} Code0 is installed and signed in. The repository index/ready indicator is "
        "visible before asking. Do not change repository files or Code0 settings during the run. "
        "Save raw answers under answers/ and capture screenshots/recording per step."
    )


def ai_steps(tc_id: str, repo: str, *, timed: bool = False) -> tuple[str, ...]:
    steps = [
        f"Open the {repo_label(repo)} workspace in VS Code with Code0 signed in.",
        "Confirm the Code0 repository index/ready indicator is visible for this workspace.",
        "Do not change repository files or Code0 settings during the runs.",
    ]
    for run in range(1, 6):
        steps.append(f"Open a new Code0 chat for run {run} with no earlier chat context.")
        steps.append("Submit the exact question in Test Data/Question.")
        save = f"Wait for the final answer; save it unedited as answers/{tc_id}_run{run}.txt"
        if timed:
            save += "; record elapsed seconds from submission to final answer in Notes."
        steps.append(save + ".")
    steps.append(
        "Compare all five saved answers with Expected Result and record how many runs matched."
    )
    steps.append("Record the five answer file names under Evidence after execution.")
    return tuple(steps)


def chain_steps(tc_id: str, repo: str, question_number: int) -> tuple[str, ...]:
    if question_number == 1:
        return (
            f"Open the {repo_label(repo)} workspace in VS Code with Code0 signed in.",
            "Confirm the Code0 repository index/ready indicator is visible for this workspace.",
            "Open a new Code0 chat for chain step 1; reuse it for TC-FUP-02 and TC-FUP-03.",
            "Submit the exact question in Test Data/Question.",
            f"Wait for the final answer; save it as answers/{tc_id}_run1.txt and keep the chat open.",
            "Compare the answer with Expected Result and record missing or extra facts.",
        )
    return (
        f"Confirm the same Code0 chat from TC-FUP-0{question_number - 1} is open; do not reload.",
        "Submit the exact follow-up question in Test Data/Question in that same chat.",
        f"Wait for the final answer; save it as answers/{tc_id}_run1.txt.",
        "Compare the answer with Expected Result and record whether it used the prior chain context.",
    )


def ai_case(
    tc_id: str,
    area: str,
    scenario_key: str,
    repo: str,
    gt_id: str,
    priority: str,
    case_type: str,
    regression: str,
    *,
    mode: str = "standard",
    timed: bool = False,
    extra_expected: str = "",
    precondition_extra: str = "",
) -> Case:
    truth = load_truth(RT_PATH if repo == "smolagents" else GT_PATH)
    record = truth[gt_id]
    protocol = {
        "standard": "5 independent runs; new chat per run.",
        "all": "5 independent runs; compare all five for agreement.",
        "single": "One answer in the shared follow-up-chain chat.",
    }[mode]
    test_data = f"Question: {record['question']}\nGround truth: {gt_id}\nProtocol: {protocol}"
    preconditions = common_preconditions(repo)
    if precondition_extra:
        preconditions += " " + precondition_extra
    return Case(
        tc_id=tc_id,
        area=area,
        scenario_key=scenario_key,
        preconditions=preconditions,
        steps=ai_steps(tc_id, repo, timed=timed),
        test_data=test_data,
        expected=expected_for(record, mode=mode, extra=extra_expected),
        priority=priority,
        case_type=case_type,
        regression=regression,
        repo=repo,
    )


def chain_case(
    tc_id: str, gt_id: str, question_number: int, priority: str, regression: str
) -> Case:
    record = load_truth(RT_PATH)[gt_id]
    extra = (
        "This is chain step 1; the same chat is reused by TC-FUP-02 and TC-FUP-03."
        if question_number == 1
        else f"This is chain step {question_number}; the answer must use prior chat context."
    )
    return Case(
        tc_id=tc_id,
        area="FUP",
        scenario_key="S6",
        preconditions=(
            common_preconditions("smolagents")
            + " This is one step of the RT-18 -> RT-19 -> RT-20 chain; run all three in one chat."
        ),
        steps=chain_steps(tc_id, "smolagents", question_number),
        test_data=(
            f"Question: {record['question']}\nGround truth: {gt_id}\n"
            f"Protocol: follow-up chain step {question_number}; one answer in the shared chat."
        ),
        expected=expected_for(record, mode="single", extra=extra),
        priority=priority,
        case_type="Workflow" if question_number == 1 else "Functional",
        regression=regression,
        repo="smolagents",
    )


def indexing_case() -> Case:
    record = load_truth(RT_PATH)["RT-01"]
    steps = [
        "Open the pinned smolagents workspace once and record machine load/network state in Notes.",
        "Record the documented/repeatable Code0 workspace index-clear method in Notes before cycle 1.",
    ]
    for run in range(1, 6):
        steps.extend(
            [
                f"Close all VS Code windows and clear the Code0 workspace index/cache for cycle {run}.",
                "Reopen the pinned smolagents workspace and start a stopwatch when the window appears.",
                "Stop the stopwatch when the Code0 index/ready indicator appears; record indexing seconds.",
                "Open a Code0 chat and submit the RT-01 question from Test Data/Question.",
                f"Save the answer unedited as answers/TC-REPO-05_run{run}.txt.",
            ]
        )
    steps.append("Compute the median of the five indexing times and record it in Notes.")
    steps.append("Compare answers and timings with Expected Result; record the observed baseline.")
    expected = expected_for(
        record,
        mode="standard",
        extra=(
            "Performance: all 5 first-open attempts must reach the Code0 ready/indexed state without "
            f"a hang; the median first-open indexing time must be <= {BASELINE} seconds and no attempt "
            f"may exceed {BASELINE} seconds. Record every raw timing in Notes."
        ),
    )
    return Case(
        tc_id="TC-REPO-05",
        area="REPO",
        scenario_key="S2",
        preconditions=(
            common_preconditions("smolagents")
            + " The author has identified a documented/repeatable way to clear Code0's workspace "
            "index. Close other heavy applications and record machine load before cycle 1."
        ),
        steps=tuple(steps),
        test_data=(
            f"Question: {record['question']}\nGround truth: RT-01\n"
            "Protocol: 5 index-clear/reopen cycles; ask the same question after each cycle. "
            f"Thresholds: {BASELINE}."
        ),
        expected=expected,
        priority="P2",
        case_type="Reliability",
        regression="N",
        repo="smolagents",
    )


def validate_case_shape(cases: list[Case]) -> None:
    ids = [case.tc_id for case in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("generated test-case IDs are not unique")
    if len(cases) != 36:
        raise ValueError(f"expected 36 cases, generated {len(cases)}")
    counts = {area: 0 for area in AREAS}
    for case in cases:
        counts[case.area] = counts.get(case.area, 0) + 1
    if counts != AREA_TARGETS:
        raise ValueError(f"area distribution mismatch: {counts}")
    regression = [case for case in cases if case.regression == "Y"]
    if len(regression) != 8 or len({case.scenario_key for case in regression}) != 8:
        raise ValueError("expected exactly 8 regression cases covering all 8 scenarios")
    real = [case for case in cases if case.repo == "smolagents"]
    if len(real) < 12:
        raise ValueError("at least 12 cases must run against smolagents")
    for scenario in INVESTIGATION_SCENARIOS:
        if not any(case.scenario_key == scenario for case in real):
            raise ValueError(f"no real-repo case covers scenario {scenario}")


def raw_case(
    tc_id: str,
    area: str,
    scenario_key: str,
    preconditions: str,
    steps: tuple[str, ...],
    test_data: str,
    expected: str,
    priority: str,
    case_type: str,
    regression: str,
    repo: str = "n/a",
) -> Case:
    return Case(
        tc_id=tc_id,
        area=area,
        scenario_key=scenario_key,
        preconditions=preconditions,
        steps=steps,
        test_data=test_data,
        expected=expected,
        priority=priority,
        case_type=case_type,
        regression=regression,
        repo=repo,
    )


def build_cases() -> list[Case]:
    cases: list[Case] = [
        raw_case(
            "TC-INS-01",
            "INS",
            "S1",
            "Clean VS Code profile created with the command in Environment; Marketplace access; "
            "Code0 not installed in that profile; no other extensions enabled.",
            (
                "Create an empty VS Code profile directory and launch VS Code with the clean-profile command from Environment.",
                'Open the Extensions view and search the Marketplace for "Code0".',
                "Identify the Code0 listing; record the exact extension ID, publisher, and version shown.",
                "Select Install and wait until the Extensions view reports the extension installed and enabled.",
                'Open the Command Palette and search for "Code0"; record every returned command.',
                "Invoke the first Code0 panel/open command.",
                "Open the Code0 output channel and capture the last 50 lines.",
            ),
            "Marketplace query: Code0. Record extension ID, publisher, version, and commands. "
            "N/A (repo-independent; no ground-truth ID).",
            "Installation completes with no error notification, and the Extensions view shows Code0 "
            "enabled at the version recorded in step 3. The Command Palette lists at least one Code0 "
            "command, and invoking it opens the Code0 panel without an error dialog. The Code0 output "
            "channel contains no activation-failed or unhandled-exception entry in the session.",
            "P1",
            "Workflow",
            "N",
        ),
        raw_case(
            "TC-INS-02",
            "INS",
            "S1",
            "Clean profile with Code0 installed; valid personal test account; browser available; "
            "no prior Code0 authentication in this profile.",
            (
                "Open the Code0 panel from the Command Palette.",
                "Record the first onboarding screen title and every visible step or instruction.",
                "Advance through onboarding using the visible continue/default control at each screen.",
                "At the authentication prompt, select sign in.",
                "Complete sign-in in the opened browser with a valid personal account.",
                "Return to VS Code and wait until the panel leaves the loading state.",
                "Record the signed-in/ready indicator and any account identifier shown.",
            ),
            "Use the author's personal test account. Never record credentials, tokens, or personal data. "
            "N/A (repo-independent; no ground-truth ID).",
            "The panel presents an onboarding sequence with at least one visible step description and a "
            "control to advance; every step can be listed in Notes. The flow reaches a sign-in prompt "
            "without a dead end. After successful authentication, the panel shows a signed-in or ready "
            "state (account identifier or ready indicator) with no authentication error. No credential "
            "is pasted into a workspace file.",
            "P1",
            "Workflow",
            "Y",
        ),
        raw_case(
            "TC-INS-03",
            "INS",
            "S1",
            "Clean profile with Code0 installed and signed out; browser available; no saved auth state.",
            (
                "Invoke Code0 sign-in from the panel.",
                "On the browser consent/authentication screen, select Cancel or Deny.",
                "Return to VS Code and record the panel state and every visible message.",
                "Invoke sign-in again, then close the browser tab before authentication completes.",
                "Return to VS Code and record the panel state and every visible message.",
                "Invoke sign-in a third time and complete it with a valid personal account.",
                "Record the final signed-in/ready state.",
            ),
            "Auth attempts: cancel/deny, close-before-complete, then valid personal account. "
            "N/A (repo-independent; no ground-truth ID).",
            "Cancel/deny returns the panel to a signed-out state with a visible, actionable retry; there "
            "is no crash or unhandled exception. Closing the browser before completion also returns to "
            "signed-out with a message and retry. The third attempt completes sign-in without reinstalling "
            "the extension or clearing the whole VS Code profile.",
            "P1",
            "Error",
            "N",
        ),
        raw_case(
            "TC-INS-04",
            "INS",
            "S1",
            "Code0 installed and signed in; at least one user-changeable Code0 setting is available; "
            "clean profile.",
            (
                "Open Code0 settings and record one setting's original value.",
                "Change that setting to a non-default value and record the new value.",
                "Run Developer: Reload Window.",
                "Reopen the Code0 panel and record the sign-in state and setting value.",
                "Quit VS Code completely, relaunch with the same profile, and reopen the Code0 panel.",
                "Record the sign-in state and setting value after the full restart.",
                "Restore the setting to its original value and reload the window once.",
            ),
            "Record setting key, original value, and changed value in Notes. "
            "N/A (repo-independent; no ground-truth ID).",
            "After Reload Window, the panel either remains signed in or explicitly requests re-auth with "
            "a retry action, and the setting equals the step-2 value. After full quit/relaunch, the same "
            "two checks hold and no duplicate account entry appears. Restoring the setting and reloading "
            "shows the original value.",
            "P2",
            "Reliability",
            "N",
        ),
        raw_case(
            "TC-INS-05",
            "INS",
            "S1",
            "Code0 installed, signed in, in the clean profile; Marketplace access; same version available "
            "for reinstall.",
            (
                "Record the installed Code0 extension ID and version.",
                "Uninstall Code0 from the Extensions view.",
                "Run Developer: Reload Window.",
                "Open the Command Palette and search for Code0; record whether any command remains.",
                "Reinstall the same Code0 version from the Marketplace.",
                "Reload the window and open the Code0 panel.",
                "Record the sign-in state, onboarding state, and any duplicate extension entry.",
            ),
            "Record extension ID/version before uninstall; reinstall the same version. "
            "N/A (repo-independent; no ground-truth ID).",
            "After uninstall and reload, no Code0 command or panel entry is available. Reinstalling the "
            "same version restores the command and panel. Reinstall either restores the prior "
            "authentication or shows a sign-in prompt; there is no unhandled error, stale panel, or "
            "duplicate extension row.",
            "P2",
            "Workflow",
            "N",
        ),
        ai_case("TC-REPO-01", "REPO", "S2", "smolagents", "RT-04", "P1", "Workflow", "Y"),
        ai_case("TC-REPO-02", "REPO", "S2", "smolagents", "RT-03", "P2", "Functional", "N"),
        ai_case("TC-REPO-03", "REPO", "S2", "oracle", "GT-RO-02", "P2", "Functional", "N"),
        ai_case("TC-REPO-04", "REPO", "S2", "oracle", "GT-RO-05", "P2", "Functional", "N"),
        indexing_case(),
        ai_case("TC-FILE-01", "FILE", "S3", "smolagents", "RT-08", "P1", "Workflow", "Y"),
        ai_case("TC-FILE-02", "FILE", "S3", "smolagents", "RT-09", "P2", "Functional", "N"),
        ai_case("TC-FILE-03", "FILE", "S3", "oracle", "GT-FL-02", "P2", "Functional", "N"),
        ai_case("TC-FILE-04", "FILE", "S3", "oracle", "GT-FN-01", "P2", "Functional", "N"),
        ai_case(
            "TC-FILE-05",
            "FILE",
            "S3",
            "smolagents",
            "RT-06",
            "P2",
            "Reliability",
            "N",
            timed=True,
            extra_expected=(
                "Performance: record the response time for each of the 5 runs; at least 4 of 5 "
                f"response times must be <= {BASELINE} seconds, and the median must be <= {BASELINE} "
                "seconds."
            ),
            precondition_extra="Close other heavy applications; record machine load before run 1.",
        ),
        ai_case("TC-XFILE-01", "XFILE", "S4", "smolagents", "RT-12", "P1", "Workflow", "Y"),
        ai_case("TC-XFILE-02", "XFILE", "S4", "smolagents", "RT-13", "P2", "Functional", "N"),
        ai_case("TC-XFILE-03", "XFILE", "S7", "smolagents", "RT-14", "P2", "Functional", "N"),
        ai_case("TC-XFILE-04", "XFILE", "S4", "oracle", "GT-XF-01", "P2", "Functional", "N"),
        ai_case("TC-XFILE-05", "XFILE", "S4", "oracle", "GT-XF-08", "P2", "Functional", "N"),
        ai_case("TC-DEP-01", "DEP", "S5", "smolagents", "RT-16", "P1", "Workflow", "Y"),
        ai_case("TC-DEP-02", "DEP", "S5", "smolagents", "RT-17", "P2", "Functional", "N"),
        ai_case("TC-DEP-03", "DEP", "S5", "oracle", "GT-DP-01", "P2", "Functional", "N"),
        ai_case("TC-DEP-04", "DEP", "S5", "oracle", "GT-DP-02", "P2", "Functional", "N"),
        chain_case("TC-FUP-01", "RT-18", 1, "P1", "Y"),
        chain_case("TC-FUP-02", "RT-19", 2, "P2", "N"),
        chain_case("TC-FUP-03", "RT-20", 3, "P2", "N"),
        ai_case(
            "TC-FUP-04",
            "FUP",
            "S7",
            "smolagents",
            "RT-08",
            "P1",
            "Reliability",
            "Y",
            mode="all",
            precondition_extra=(
                "Use five independent chats; do not reuse any prior answer or ask a follow-up question."
            ),
        ),
        ai_case(
            "TC-FUP-05",
            "FUP",
            "S7",
            "oracle",
            "GT-TR-01",
            "P2",
            "Reliability",
            "N",
            mode="all",
            precondition_extra=(
                "Use five independent chats; do not reuse any prior answer or ask a follow-up question."
            ),
        ),
        raw_case(
            "TC-ERR-01",
            "ERR",
            "S8",
            "Code0 is signed in and has answered at least one question on a supported repository; "
            "the tester can disable network access for the whole machine or extension.",
            (
                "Open a supported repository and confirm one normal question completes.",
                "Disable network access for the machine or for VS Code.",
                "Submit a short repository question.",
                "Start a stopwatch when the question is submitted; wait up to 60 seconds and record every visible state or message.",
                "Re-enable network access.",
                "Select retry if offered, otherwise submit the same question again.",
                "Record whether the answer completes and the total recovery time.",
            ),
            'Offline question: "What is the entry point of this repository?" '
            "N/A (repo-independent; no ground-truth ID).",
            "Within 60 seconds of submission, the panel shows a visible error identifying network, "
            "offline, or unavailable as the cause, or a retry control; it does not spin indefinitely. "
            "There is no VS Code crash or unhandled exception. After reconnecting, a retry or new "
            "question returns to a normal answer state.",
            "P1",
            "Error",
            "Y",
        ),
        raw_case(
            "TC-ERR-02",
            "ERR",
            "S8",
            "Code0 is signed in with a supported repository indexed; the answer panel is usable.",
            (
                "Open Code0 and focus the question input.",
                "Submit an empty input by pressing the send/ask control.",
                "Record the visible result and wait 10 seconds to confirm no answer is produced.",
                "Submit a whitespace-only input (three spaces) and record the visible result.",
                "Paste the 5,000-character payload from Test Data/Question and submit it.",
                "Wait up to 120 seconds; record whether an answer or an explicit length-limit message appears.",
                "Submit the normal recovery question and record whether a normal answer completes.",
            ),
            'Empty payload: "". Whitespace payload: "   ". Long payload: repeat '
            '"Explain the repository structure and list the largest files. " until exactly 5,000 '
            'characters. Recovery question: "What is the entry point of this repository?" '
            "N/A (repo-independent; no ground-truth ID).",
            "Empty and whitespace-only submissions are rejected with a visible validation message and "
            "produce no answer. The 5,000-character submission is either answered or rejected with an "
            "explicit length-limit message; it does not hang or crash. The input remains usable after "
            "each attempt, and the normal recovery question completes.",
            "P2",
            "Error",
            "N",
        ),
        raw_case(
            "TC-ERR-03",
            "ERR",
            "S8",
            "A new empty directory exists on disk; Code0 is installed and signed in; a supported "
            "repository is available for the recovery step.",
            (
                "Open the empty directory as a VS Code folder.",
                "Open the Code0 panel.",
                "Submit the question in Test Data/Question.",
                "Start a stopwatch at submission and wait up to 60 seconds; record every visible message.",
                "Close the empty-folder window and open the pinned supported repository.",
                "Submit a normal repository question and record whether it completes.",
            ),
            'Empty folder: newly created directory with no files. Question: "Summarize this repository." '
            "Recovery repo: supported pinned repository. N/A (repo-independent; no ground-truth ID).",
            "Within 60 seconds of opening the empty folder and asking, Code0 shows a visible "
            "no-supported-files/repository or unsupported-workspace message, or disables the ask action "
            "with a reason. There is no indefinite spinner or crash. Opening the supported repository "
            "restores normal asking.",
            "P2",
            "Error",
            "N",
        ),
        raw_case(
            "TC-ERR-04",
            "ERR",
            "S8",
            "Code0 signed in with a supported repository indexed; access to the browser auth session; "
            "a question is known to take several seconds.",
            (
                "Submit a long repository question and wait until generation visibly starts.",
                "Select the visible cancel/stop control and start a stopwatch.",
                "Record how long generation continues after cancel and whether any final answer is appended.",
                "Submit a new short question and record whether it completes.",
                "Start another long question; while generation is in progress, run Developer: Reload Window.",
                "After reload, reopen Code0 and record panel state, duplicate output, and any partial answer.",
                "Submit a normal question and record whether it completes.",
                "Sign out of Code0 or revoke the account session in the browser; return to VS Code.",
                "Submit a question and record the auth error or re-auth prompt.",
                "Sign in again and submit a normal question; record the result.",
            ),
            'Long question: "Explain every module in this repository and how they connect." '
            'Short question: "What is the entry point?" Auth path: sign out/revoke in the browser. '
            "N/A (repo-independent; no ground-truth ID).",
            "Cancel stops an in-progress answer within 5 seconds, leaves no partially committed final "
            "answer, and a new question can be submitted immediately. Reload mid-answer returns to a "
            "stable panel with no duplicate streaming output and allows retry. An expired or removed "
            "auth produces a visible re-auth prompt; signing in restores answering without reinstall.",
            "P1",
            "Error",
            "N",
        ),
        raw_case(
            "TC-USA-01",
            "USA",
            "S1",
            "Code0 installed and signed in; the panel has not been opened in this session; the tester "
            "has no prior Code0 usage knowledge.",
            (
                "Start a stopwatch and begin with the Code0 panel closed.",
                "Inspect the Activity Bar for a Code0 entry; record the label and elapsed time.",
                'Open the Command Palette and search for "Code0"; record every matching command.',
                "Invoke the most direct Code0 entry point found.",
                "Record the number of user actions required to reach a usable question input.",
                "Stop the stopwatch and record the total discovery time.",
            ),
            "No documentation or hints. N/A (repo-independent; no ground-truth ID).",
            "At least one discoverable Code0 entry exists in the Activity Bar or Command Palette with a "
            "recognizable Code0 label; it opens the panel within 3 user actions without a dead end. A "
            "tester without prior knowledge can locate the panel within 60 seconds.",
            "P2",
            "Usability",
            "N",
        ),
        raw_case(
            "TC-USA-02",
            "USA",
            "S1",
            "Code0 installed, signed in, supported repository indexed; panel open; network available.",
            (
                "Submit a normal repository question.",
                "Start a stopwatch at submission and record when the first loading/progress indicator appears.",
                "Record every loading message or stage indicator while the answer runs.",
                "Wait for completion and record when the loading indicator clears.",
                "Submit an empty input to trigger a validation message.",
                "Record the exact validation message and whether it names a next action.",
                "Record the total time the interface remained in a loading state.",
            ),
            'Normal question: "What is the entry point of this repository?" Empty-input validation. '
            "N/A (repo-independent; no ground-truth ID).",
            "For a submitted question, a loading/progress indicator is visible within 2 seconds and "
            "changes or names the current stage; it clears after completion or error and does not spin "
            "indefinitely. Error/validation messages state the failed operation and at least one next "
            "action (retry, sign in, choose a supported repo), not only an opaque code.",
            "P2",
            "Usability",
            "N",
        ),
        raw_case(
            "TC-USA-03",
            "USA",
            "S1",
            "Code0 installed, signed in, supported repository indexed; keyboard only; light, dark, and "
            "high-contrast themes available in VS Code.",
            (
                "Without using the mouse, press Tab and Shift+Tab through the VS Code workbench and open Code0.",
                "Record whether the panel, question input, and send/cancel controls receive visible focus.",
                "Activate the question input with Enter and type a short question.",
                "Submit with Enter and record whether the answer starts.",
                "Press Escape and record whether focus remains trapped or returns predictably.",
                "Switch to the light theme, capture the panel, and record legibility or clipping.",
                "Switch to the dark theme, capture the panel, and record legibility or clipping.",
                "Switch to the high-contrast theme, capture the panel, and record legibility or clipping.",
            ),
            "Keyboard only. Themes: light, dark, high contrast (set via Preferences: Color Theme). "
            "N/A (repo-independent; no ground-truth ID).",
            "The panel, question input, and send/cancel controls are reachable using only Tab/Shift+Tab "
            "with a visible focus indicator; Enter activates the focused action and Escape does not trap "
            "focus. Text and controls remain legible and unclipped in light, dark, and high-contrast themes.",
            "P2",
            "Usability",
            "N",
        ),
    ]
    validate_case_shape(cases)
    return cases


def style_header(sheet: Worksheet, columns: int) -> None:
    for column in range(1, columns + 1):
        cell = sheet.cell(row=1, column=column)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = HEADER_ALIGNMENT
        cell.border = THIN_BORDER
    sheet.row_dimensions[1].height = 32


def style_body(sheet: Worksheet, rows: int, columns: int) -> None:
    for row in sheet.iter_rows(min_row=2, max_row=rows, max_col=columns):
        for cell in row:
            cell.alignment = BODY_ALIGNMENT
            cell.border = THIN_BORDER


def set_widths(sheet: Worksheet, widths: dict[str, float]) -> None:
    for column, width in widths.items():
        sheet.column_dimensions[column].width = width


def add_dropdown(
    sheet: Worksheet,
    cell_range: str,
    options: str,
    *,
    title: str,
    prompt: str,
    formula1: str | None = None,
) -> None:
    validation = DataValidation(type="list", formula1=formula1 or f'"{options}"', allow_blank=True)
    validation.showErrorMessage = True
    validation.showInputMessage = True
    validation.errorTitle = "Invalid value"
    validation.error = f"Choose one of: {options}"
    validation.promptTitle = title
    validation.prompt = prompt
    sheet.add_data_validation(validation)
    validation.add(cell_range)


def add_status_colours(sheet: Worksheet) -> None:
    for status, (fill, font) in STATUS_STYLES.items():
        sheet.conditional_formatting.add(
            "I2:I500",
            CellIsRule(
                operator="equal",
                formula=[f'"{status}"'],
                fill=PatternFill("solid", fgColor=fill),
                font=Font(color=font),
            ),
        )


def build_readme(wb: Workbook) -> None:
    sheet = wb.active
    sheet.title = "README"
    set_widths(sheet, {"A": 30, "B": 110})
    sheet.sheet_view.showGridLines = False

    def line(row: int, text: str) -> None:
        cell = sheet.cell(row=row, column=1, value=text)
        cell.alignment = Alignment(vertical="top", wrap_text=True)
        sheet.merge_cells(start_row=row, start_column=1, end_row=row, end_column=2)

    title = sheet.cell(row=1, column=1, value="Code0 QA Workbook")
    title.font = Font(size=18, bold=True, color="1F4E78")
    sheet.merge_cells("A1:B1")

    lines = [
        "Purpose: one workbook for the Code0 assessment - environment record, 36 test cases, "
        "scenario coverage, bugs, retests and automation logs.",
        "Generated by tools/build_workbook.py. Ground truth: oracle-repo/GROUND_TRUTH.json (GT-nn) "
        "and real-truth/REAL_TRUTH.json (RT-nn).",
        "",
        "How to use",
        "1. Fill the Environment sheet before the first test. Keep values identical in "
        "docs/environment.md.",
        "2. Review every Test Cases row for sense before executing it. Do not execute a case you "
        "have not reviewed.",
        "3. Execute the numbered steps exactly. For question cases, ask the exact question 5 times, "
        "new chat per run, and save answers/TC-..._runN.txt.",
        "4. Enter Actual Result and Status (Not Run / Pass / Fail / Blocked), Evidence, Run Date, "
        "Code0 Version and Linked Bug. Status starts as Not Run.",
        "5. On Fail, retry 3 more times (5 total), check the Code0/Extension Host logs, then create "
        "a BUG row. Classify Defect vs Usability improvement vs Feature request vs Observation.",
        "6. After a Code0, setting or environment change, re-run the failed case plus the 8 cases "
        "tagged Regression? = Y and log each run in Retest & Regression.",
        "7. The Coverage Matrix updates from Status and the hidden Scenario Key column. Coverage % "
        "= (Pass + Fail + Blocked) / Total.",
        "",
        "Ground truth and repos",
        "GT-nn facts are in the oracle repo (shoplite); RT-nn facts are in the real repo "
        "(huggingface/smolagents). Do not grade the repository; only grade Code0.",
        "Repo = smolagents cases require the clone at the commit in PINNED_COMMIT.txt. Repo = "
        "oracle cases require the published oracle repo at its pinned commit.",
        "Pinned Commit cells show [PENDING AUTHOR PIN] until PINNED_COMMIT.txt is filled. Fill that "
        "file, then rerun this generator with --merge to update the pins without losing results.",
        "",
        "Thresholds",
        "Two real-repo performance cases (TC-REPO-05 first-open indexing, TC-FILE-05 response time "
        "on the largest file) contain [SET AFTER BASELINE]. Replace each placeholder with a value "
        "after measuring your baseline; --merge preserves a replaced threshold.",
        "",
        "Status legend",
    ]
    row = 2
    for text in lines:
        line(row, text)
        row += 1
    for status, description in [
        ("Pass", "Expected result met."),
        ("Fail", "Expected result contradicted; open a bug after the reproduction rule."),
        ("Blocked", "Cannot execute because of an environment or dependency problem."),
        ("Not Run", "Default; no result entered."),
    ]:
        cell = sheet.cell(row=row, column=1, value=status)
        fill, font = STATUS_STYLES[status]
        cell.fill = PatternFill("solid", fgColor=fill)
        cell.font = Font(color=font, bold=True)
        sheet.cell(row=row, column=2, value=description).alignment = Alignment(wrap_text=True)
        row += 1
    row += 1
    line(row, "Colour legend")
    row += 1
    line(row, "Green = Pass; red = Fail; amber = Blocked; grey = Not Run.")
    row += 1
    line(row, "")
    line(row, "Scenario keys")
    row += 1
    for key, name in SCENARIOS.items():
        sheet.cell(row=row, column=1, value=key).font = Font(bold=True)
        sheet.cell(row=row, column=2, value=name)
        row += 1
    row += 1
    line(row, "Migration")
    row += 1
    line(
        row,
        "Regenerate with --merge to keep results by Test Case ID. --force discards author "
        "results and must only be used deliberately. Without either flag, the tool refuses "
        "to overwrite a workbook containing author data.",
    )
    row += 1
    line(
        row,
        "Handling author data: Bugs, Retest & Regression, Automation and Environment values "
        "are preserved by --merge as well as Test Case result columns.",
    )

    for current in range(1, row + 1):
        if sheet.row_dimensions[current].height is None:
            sheet.row_dimensions[current].height = 30


def build_environment(wb: Workbook) -> None:
    sheet = wb.create_sheet("Environment")
    sheet.append(["Key", "Value"])
    for key in ENVIRONMENT_KEYS:
        sheet.append([key, None])
    style_header(sheet, 2)
    style_body(sheet, sheet.max_row, 2)
    set_widths(sheet, {"A": 42, "B": 90})
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:B{sheet.max_row}"
    for row in range(2, sheet.max_row + 1):
        sheet.row_dimensions[row].height = 30


def build_test_cases(wb: Workbook, cases: list[Case], pins: PinRecord) -> None:
    sheet = wb.create_sheet("Test Cases")
    sheet.append(TEST_CASE_HEADERS)
    for case in cases:
        sheet.append(
            [
                case.tc_id,
                case.area,
                case.scenario,
                case.preconditions,
                case.steps_text,
                case.test_data,
                case.expected,
                None,
                "Not Run",
                case.priority,
                case.case_type,
                case.regression,
                None,
                None,
                None,
                None,
                None,
                case.repo,
                pins.for_repo(case.repo),
                case.scenario_key,
            ]
        )
    style_header(sheet, len(TEST_CASE_HEADERS))
    style_body(sheet, sheet.max_row, len(TEST_CASE_HEADERS))
    set_widths(
        sheet,
        {
            "A": 15,
            "B": 8,
            "C": 30,
            "D": 46,
            "E": 72,
            "F": 58,
            "G": 62,
            "H": 34,
            "I": 11,
            "J": 9,
            "K": 13,
            "L": 11,
            "M": 26,
            "N": 12,
            "O": 13,
            "P": 12,
            "Q": 28,
            "R": 12,
            "S": 21,
            "T": 6,
        },
    )
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:T{sheet.max_row}"
    sheet.column_dimensions["T"].hidden = True
    for row in range(2, sheet.max_row + 1):
        sheet.row_dimensions[row].height = 150

    add_dropdown(
        sheet,
        "I2:I500",
        "Not Run,Pass,Fail,Blocked",
        title="Status",
        prompt="Not Run, Pass, Fail or Blocked.",
    )
    add_dropdown(sheet, "J2:J500", "P1,P2,P3", title="Priority", prompt="P1, P2 or P3.")
    add_dropdown(
        sheet,
        "K2:K500",
        "Functional,Usability,Reliability,Error,Workflow",
        title="Type",
        prompt="Functional, Usability, Reliability, Error or Workflow.",
    )
    add_dropdown(sheet, "L2:L500", "Y,N", title="Regression?", prompt="Y or N.")
    add_dropdown(
        sheet, "R2:R500", "oracle,smolagents,n/a", title="Repo", prompt="oracle, smolagents or n/a."
    )
    add_status_colours(sheet)

    wb.defined_names.add(
        DefinedName("TestCaseIDs", attr_text=f"'Test Cases'!$A$2:$A${sheet.max_row}")
    )


def build_coverage(wb: Workbook, cases: list[Case]) -> None:
    sheet = wb.create_sheet("Coverage Matrix")
    headers = ["Scenario", "Total Cases", "Pass", "Fail", "Blocked", "Not Run", "Coverage %"]
    sheet.append(headers)
    for index, name in enumerate(SCENARIOS.values(), start=2):
        sheet.cell(row=index, column=1, value=name)
        sheet.cell(row=index, column=2, value=f"=COUNTIF('Test Cases'!$T$2:$T$500,$A{index})")
        for col, status in zip((3, 4, 5, 6), ("Pass", "Fail", "Blocked", "Not Run"), strict=True):
            sheet.cell(
                row=index,
                column=col,
                value=(
                    f"=COUNTIFS('Test Cases'!$T$2:$T$500,$A{index},"
                    f"'Test Cases'!$I$2:$I$500,\"{status}\")"
                ),
            )
        sheet.cell(
            row=index,
            column=7,
            value=f"=IFERROR((C{index}+D{index}+E{index})/B{index},0)",
        )
    total_row = len(SCENARIOS) + 2
    sheet.cell(row=total_row, column=1, value="TOTAL")
    sheet.cell(row=total_row, column=2, value=f"=SUM(B2:B{total_row - 1})")
    for col in range(3, 7):
        letter = chr(64 + col)
        sheet.cell(row=total_row, column=col, value=f"=SUM({letter}2:{letter}{total_row - 1})")
    sheet.cell(
        row=total_row,
        column=7,
        value=f"=IFERROR((C{total_row}+D{total_row}+E{total_row})/B{total_row},0)",
    )

    style_header(sheet, len(headers))
    style_body(sheet, total_row, len(headers))
    set_widths(sheet, {"A": 55, "B": 14, "C": 10, "D": 10, "E": 12, "F": 12, "G": 14})
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:G{total_row - 1}"
    for row in range(2, total_row + 1):
        sheet.row_dimensions[row].height = 22
        sheet.cell(row=row, column=7).number_format = "0.0%"
    note_row = total_row + 2
    sheet.cell(
        row=note_row,
        column=1,
        value="Coverage % = (Pass + Fail + Blocked) / Total Cases. Formulas read the hidden "
        "Scenario Key column on Test Cases.",
    ).font = Font(italic=True, color="666666")
    sheet.merge_cells(start_row=note_row, start_column=1, end_row=note_row, end_column=7)


def build_bugs(wb: Workbook) -> None:
    sheet = wb.create_sheet("Bugs")
    sheet.append(BUG_HEADERS)
    style_header(sheet, len(BUG_HEADERS))
    set_widths(
        sheet,
        {
            "A": 12,
            "B": 42,
            "C": 22,
            "D": 10,
            "E": 10,
            "F": 16,
            "G": 16,
            "H": 14,
            "I": 28,
            "J": 14,
        },
    )
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = "A1:J200"
    add_dropdown(
        sheet,
        "C2:C200",
        "Defect,Usability improvement,Feature request,Observation",
        title="Classification",
        prompt="Defect, Usability improvement, Feature request or Observation.",
    )
    add_dropdown(
        sheet,
        "D2:D200",
        "S1,S2,S3,S4",
        title="Severity",
        prompt="S1 Critical, S2 Major, S3 Minor or S4 Trivial.",
    )
    add_dropdown(sheet, "E2:E200", "P1,P2,P3", title="Priority", prompt="P1, P2 or P3.")
    add_dropdown(
        sheet,
        "F2:F200",
        "",
        title="Linked TC",
        prompt="Select a Test Case ID.",
        formula1="=TestCaseIDs",
    )
    add_dropdown(
        sheet,
        "G2:G200",
        "5/5,4/5,3/5,2/5,1/5,0/5",
        title="Reproducibility",
        prompt="Number of successful reproductions out of 5.",
    )
    add_dropdown(
        sheet,
        "H2:H200",
        "Open,In Progress,Retest,Closed,Won't Fix",
        title="Status",
        prompt="Bug workflow status.",
    )
    add_dropdown(
        sheet,
        "J2:J200",
        "Pass,Fail,Blocked,Not Run",
        title="Retest Result",
        prompt="Retest outcome.",
    )
    for cell in ("D2:D200",):
        for severity, colour in [("S1", "FFC7CE"), ("S2", "FFEB9C")]:
            sheet.conditional_formatting.add(
                cell,
                CellIsRule(
                    operator="equal",
                    formula=[f'"{severity}"'],
                    fill=PatternFill("solid", fgColor=colour),
                ),
            )


def build_retest(wb: Workbook) -> None:
    sheet = wb.create_sheet("Retest & Regression")
    sheet.append(RETEST_HEADERS)
    style_header(sheet, len(RETEST_HEADERS))
    set_widths(sheet, {"A": 14, "B": 18, "C": 16, "D": 42, "E": 12, "F": 42})
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = "A1:F200"
    add_dropdown(
        sheet, "E2:E200", "Pass,Fail,Blocked,Not Run", title="Result", prompt="Retest result."
    )


def build_automation(wb: Workbook) -> None:
    sheet = wb.create_sheet("Automation")
    sheet.append(AUTOMATION_HEADERS)
    style_header(sheet, len(AUTOMATION_HEADERS))
    set_widths(sheet, {"A": 16, "B": 14, "C": 18, "D": 40, "E": 12, "F": 12, "G": 24, "H": 36})
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = "A1:H200"
    add_dropdown(
        sheet, "E2:E200", "Pass,Fail,Blocked,Not Run", title="Result", prompt="Automation result."
    )
    add_dropdown(
        sheet, "G2:G200", "local,pipeline", title="Environment", prompt="local or pipeline."
    )


def sheet_rows(sheet: Worksheet) -> list[dict[str, Any]]:
    headers = [cell.value for cell in sheet[1]]
    rows: list[dict[str, Any]] = []
    for values in sheet.iter_rows(min_row=2, values_only=True):
        if all(value in (None, "") for value in values):
            continue
        rows.append({str(header): value for header, value in zip(headers, values, strict=False)})
    return rows


def read_existing(path: Path) -> ExistingData:
    workbook = load_workbook(path, data_only=False)
    required = {
        "Test Cases",
        "Environment",
        "Bugs",
        "Retest & Regression",
        "Automation",
    }
    missing = required - set(workbook.sheetnames)
    if missing:
        raise WorkbookSafetyError(f"existing workbook is missing sheets: {sorted(missing)}")
    test_sheet = workbook["Test Cases"]
    test_rows = sheet_rows(test_sheet)
    cases = {row["Test Case ID"]: row for row in test_rows if row.get("Test Case ID")}
    environment = {
        row["Key"]: row.get("Value")
        for row in sheet_rows(workbook["Environment"])
        if row.get("Key")
    }
    bugs = sheet_rows(workbook["Bugs"])
    retests = sheet_rows(workbook["Retest & Regression"])
    automation = sheet_rows(workbook["Automation"])
    has_author_data = any(
        (row.get("Actual Result") not in (None, ""))
        or (row.get("Status") not in (None, "", "Not Run"))
        for row in cases.values()
    ) or any(value not in (None, "") for value in environment.values())
    has_author_data = has_author_data or bool(bugs or retests or automation)
    return ExistingData(cases, environment, bugs, retests, automation, has_author_data)


def copy_sheet_rows(old_rows: list[dict[str, Any]], sheet: Worksheet, headers: list[str]) -> None:
    next_row = 2
    for row in old_rows:
        for column, header in enumerate(headers, start=1):
            value = row.get(header)
            if value not in (None, ""):
                sheet.cell(row=next_row, column=column, value=value)
        next_row += 1


def apply_existing(wb: Workbook, existing: ExistingData, cases: list[Case]) -> None:
    new_ids = {case.tc_id for case in cases}
    orphaned = [
        tc_id
        for tc_id, row in existing.cases.items()
        if tc_id not in new_ids
        and (
            row.get("Actual Result") not in (None, "")
            or row.get("Status") not in (None, "", "Not Run")
        )
    ]
    if orphaned:
        raise WorkbookSafetyError(
            "existing workbook has results for unknown test-case IDs: "
            + ", ".join(sorted(orphaned))
        )

    test_sheet = wb["Test Cases"]
    headers = [cell.value for cell in test_sheet[1]]
    header_index = {header: index for index, header in enumerate(headers, start=1)}
    for row_number in range(2, test_sheet.max_row + 1):
        tc_id = test_sheet.cell(row=row_number, column=1).value
        old = existing.cases.get(tc_id)
        if not old:
            continue
        for field in RESULT_FIELDS:
            value = old.get(field)
            if value not in (None, ""):
                test_sheet.cell(row=row_number, column=header_index[field], value=value)
        expected_col = header_index["Expected Result"]
        old_expected = old.get("Expected Result")
        new_expected = test_sheet.cell(row=row_number, column=expected_col).value
        if BASELINE in str(new_expected) and old_expected and old_expected != new_expected:
            test_sheet.cell(row=row_number, column=expected_col, value=old_expected)

    env_sheet = wb["Environment"]
    for row_number in range(2, env_sheet.max_row + 1):
        key = env_sheet.cell(row=row_number, column=1).value
        value = existing.environment.get(key)
        if value not in (None, ""):
            env_sheet.cell(row=row_number, column=2, value=value)

    copy_sheet_rows(existing.bugs, wb["Bugs"], BUG_HEADERS)
    copy_sheet_rows(existing.retests, wb["Retest & Regression"], RETEST_HEADERS)
    copy_sheet_rows(existing.automation, wb["Automation"], AUTOMATION_HEADERS)


def save_atomic(workbook: Workbook, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        prefix=".QA_Workbook_", suffix=".xlsx", dir=output.parent, delete=False
    ) as handle:
        temp_path = Path(handle.name)
    try:
        workbook.save(temp_path)
        os.replace(temp_path, output)
    finally:
        temp_path.unlink(missing_ok=True)


def build_workbook(
    output: Path = DEFAULT_OUTPUT, *, force: bool = False, merge: bool = False
) -> dict[str, Any]:
    """Generate the workbook and return a printable summary."""
    existing: ExistingData | None = None
    if output.exists() and not force:
        existing = read_existing(output)
        if existing.has_author_data and not merge:
            raise WorkbookSafetyError(
                f"{output} contains author results. Re-run with --merge to keep them by Test Case "
                "ID, or --force to discard them deliberately."
            )

    cases = build_cases()
    pins = load_pins()
    workbook = Workbook()
    build_readme(workbook)
    build_environment(workbook)
    build_test_cases(workbook, cases, pins)
    build_coverage(workbook, cases)
    build_bugs(workbook)
    build_retest(workbook)
    build_automation(workbook)
    if merge and existing is not None:
        apply_existing(workbook, existing, cases)
    save_atomic(workbook, output)

    area_counts = {area: 0 for area in AREAS}
    for case in cases:
        area_counts[case.area] += 1
    scenario_counts = {key: 0 for key in SCENARIOS}
    for case in cases:
        scenario_counts[case.scenario_key] += 1
    repo_counts = {"smolagents": 0, "oracle": 0, "n/a": 0}
    for case in cases:
        repo_counts[case.repo] += 1
    return {
        "path": output.resolve(),
        "cases": len(cases),
        "areas": area_counts,
        "scenarios": scenario_counts,
        "repos": repo_counts,
        "regression": sum(case.regression == "Y" for case in cases),
        "performance": sum(BASELINE in case.expected for case in cases),
        "merged": bool(merge and existing is not None),
    }


def print_summary(summary: dict[str, Any]) -> None:
    print(f"Wrote {summary['path']}")
    print(f"Cases: {summary['cases']}")
    print(
        "Area counts: " + ", ".join(f"{area}={count}" for area, count in summary["areas"].items())
    )
    print("Scenario counts:")
    for key, count in summary["scenarios"].items():
        print(f"  {key} {SCENARIOS[key]}: {count}")
    print(
        "Repo counts: " + ", ".join(f"{repo}={count}" for repo, count in summary["repos"].items())
    )
    print(f"Regression cases: {summary['regression']}")
    print(f"Performance cases with baseline placeholder: {summary['performance']}")
    if summary["merged"]:
        print("Merge preserved author data by Test Case ID.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Generate out/QA_Workbook.xlsx from approved GT/RT ground truth. The workbook starts "
            "with Status=Not Run and empty Actual Result fields."
        )
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="output workbook path (default: out/QA_Workbook.xlsx)",
    )
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument(
        "--force",
        action="store_true",
        help="overwrite an existing workbook even if it contains author results",
    )
    flags.add_argument(
        "--merge",
        action="store_true",
        help="regenerate but keep author results by Test Case ID and preserve author sheets",
    )
    args = parser.parse_args(argv)
    try:
        summary = build_workbook(args.output, force=args.force, merge=args.merge)
    except (WorkbookSafetyError, OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print_summary(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
