# Notes - running scratch file

Anything odd seen while testing Code0 goes here first. Entries are **raw material, not findings**:
an item becomes a bug report only after it passes the classification rules in
`docs/severity-rubric.md` and the reproduction rule in `docs/test-protocol.md`.

House rules:

- One entry per observation: date, context, Test Case ID.
- Paste exact quotes and error text, plus the evidence file name.
- Never paste secrets, tokens or personal data.
- Agents cannot run Code0; only the author adds entries from real runs.

## Log

### Entry template (copy below this line)

- Date:
- Context (TC / workflow):
- What happened:
- Evidence:
- Initial triage: Defect candidate / Usability improvement / Feature request / Observation / Discard
- Follow-up needed:

## Author decision - 2026-12-13 - main cases: run 5 times

- Date: 2026-12-13
- Context (TC / workflow): all remaining answer cases; main (regression, P1) cases on smolagents.
- What happened: The author decided: **we run 5 times for main cases**. Main smolagents cases are
  `TC-REPO-01`, `TC-FILE-01`, `TC-XFILE-01`, `TC-DEP-01`, and `TC-FUP-04`. Each run uses a new
  chat, the exact question, and the saved raw answer `answers/<TC-ID>_run<N>.txt` (N = 1..5).
  This supersedes a same-day "1 run only" note that was written before any case was recorded
  under it. `TC-REPO-01` already has 5 real runs and scorer PASS 5/5, so it stays Pass.
  Exception: the follow-up chain `TC-FUP-01` -> `TC-FUP-02` -> `TC-FUP-03` is 1 run each in
  one shared chat, by its own protocol.
- Evidence: `answers/TC-REPO-01_run1.txt` to `_run5.txt`;
  `out/answer_scores.smolagents.csv`; `docs/smolagents-run-steps.md`.
- Initial triage: Observation / process note only. Not a Code0 defect.
- Follow-up needed: Run each main case 5 times. A case needs at least 4 of 5 correct answers
  for Pass (see Expected Result in the workbook). Until run5 exists, the case stays `Not Run`.

## Log entries

### 2026-12-13 - TC-USA-02 - normal repository question on the oracle repo

- Date: 2026-12-13
- Context (TC / workflow): TC-USA-02; Code0 signed in; `code0-oracle-repo` connected and indexed; author had changed Code0 settings; exact question `What is the entry point of this repository?`
- What happened: The author reports that answer output began about 2 seconds after pressing Enter and the answer took about 30 seconds to finish. The screenshot shows a completed answer (`shoplite/main.py`), the stages and tool calls, and a completion footer of `23s · 26k tokens · 6 tools`. The empty-input validation step has not been run.
- Evidence: `docs/7.png`; `evidence/TC-USA-02_repo_entrypoint.png`.
- Initial triage: The normal-question path appears to match the expected progress/completion behaviour. TC-USA-02 remains Not Run only because the empty-input validation step is missing. The 30-second completion time is not itself a defect; this case has no finish-time threshold.
- Follow-up needed: Submit an empty input and record the exact validation message plus its next action; then record TC-USA-02. The earlier ~3-minute attempt remains unassigned because its repository/index state was not confirmed.

### 2026-12-13 - TC-USA-03 - keyboard-only and themes (author-reported)

- Date: 2026-12-13
- Context (TC / workflow): TC-USA-03; Code0 panel and repository open; keyboard-only interaction; light, dark, and high-contrast themes.
- What happened: Author reports that keyboard-only use and all three themes worked fine. Exact key sequence and screenshots were not supplied.
- Evidence: None yet for this case.
- Initial triage: Author-reported Pass candidate; needs the exact keyboard actions and theme evidence before recording as a confirmed result.
- Follow-up needed: Record the key sequence used and capture one screenshot per theme; then update TC-USA-03.

### 2026-12-13 - Settings and Session Usage (author-reported)

- Date: 2026-12-13
- Context (TC / workflow): Settings persistence and Session Usage; TC-INS-04 and adjacent UI.
- What happened: Author reports checking the settings and Session Usage and says both worked fine. The setting key, original value, changed value, reload/relaunch states, and screenshots were not recorded.
- Evidence: `docs/7.png` shows the current Code0 settings row (AI Provider Codex, model GPT-6-Luna, Effort medium, Agent Code-Zero), but not the settings-editor persistence check.
- Initial triage: Observation only; TC-INS-04 cannot be marked Pass without the required change/reload/relaunch/restore steps.
- Follow-up needed: Record one setting key and its original/new values, change it, run Developer: Reload Window, record sign-in plus value, fully quit/relaunch, record again, and restore the original value.

### 2026-12-13 - Unassigned - prompt did not finish within about 3 minutes

- Date: 2026-12-13
- Context (TC / workflow): Code0 2.3.2 signed-in UI; author had changed multiple Code0 settings; exact workspace/index state not confirmed. Screenshot `docs/6.png` shows the `FRIGGA_Tester` window with `No repositories connected to CodeZero yet.` The prompt text, repository state at submission, settings changed, and timestamps were not captured.
- What happened: After changing settings, the author submitted a prompt and waited about three minutes. No answer completed; the author closed the Code0 extension tab. The author did not report whether a loading/progress indicator appeared, what messages were visible, or whether there was an error.
- Evidence: None yet for this attempt. `docs/6.png` predates the prompt and shows no repository connected.
- Initial triage: Observation / possible hang or performance issue. It cannot be filed as a Defect or linked to TC-USA-02 until the supported-repository/index precondition and exact prompt are confirmed. If no repository was indexed, this is closer to TC-ERR-03 than TC-USA-02.
- Follow-up needed: Record the changed setting keys/values, connect `test-repo/` in Code0 and wait for the ready/index indicator, then run TC-USA-02 with the exact question and a stopwatch. Keep the panel open for at least 120 seconds; capture a screenshot and the Code0 output/Extension Host logs before closing anything.

### 2026-12-13 - TC-INS-02 - macOS Safari sign-in handoff

- Date: 2026-12-13
- Context (TC / workflow): TC-INS-02; Code0 2.3.2 in a clean VS Code profile; macOS; Safari is the default browser.
- What happened: The author selected sign in in the Code0 panel. VS Code showed the external-website prompt and Safari opened the authentication page. After choosing the account and completing the browser flow, Safari displayed `CodeZero is all set.` but the Code0 panel in VS Code remained signed out. Copying the same authentication link into Brave completed sign-in.
- Evidence: `evidence/TC-INS-02_signin_prompt.png`, `evidence/TC-INS-02_signedin_brave.png`, `evidence/BUG-001_external_browser_prompt_redacted.png`, `evidence/BUG-001_safari_account_redacted.png`, `evidence/BUG-001_safari_auth_success_redacted.png`; `evidence/TC-INS-01_marketplace.png` shows the installed version. The unredacted originals in `docs/` are withheld because they contain account data, an auth URL with state, and recent-project names.
- Follow-up observed: The author completed sign-in via the copied link in Brave. `docs/6.png` shows the Code0 panel open in the signed-in UI; sanitized copy `evidence/TC-INS-02_signedin_brave.png`. This confirms the Brave workaround, not a Safari fix. The exact onboarding step titles and signed-in/ready indicator still need to be recorded for TC-INS-02.
- Initial triage: Defect candidate, not confirmed. Only 1/5 attempts so far and the exact VS Code post-browser state/error was not captured. S1 is not supported; tentative S2 if reproduced. Draft: `docs/bugs/BUG-001_safari-signin.md`.
- Follow-up needed: Retry the Safari flow 3 more times from a signed-out state, capture the VS Code state after Safari shows success, record Safari version/default-browser setting, and check Code0/Extension Host logs. File as a Defect and link TC-INS-02 only if at least 3/5 attempts fail; otherwise keep this as an observation.

## Setup observations (pre-Code0)

- No Code0 answer runs yet; the installation/sign-in attempt is recorded above.
- 2026-12-13: `test-repo/` `origin` was `https://github.com/deepanmpc/code0-oracle-repo` (a setup
  mistake). It now points to `https://github.com/huggingface/smolagents`, tags were fetched, and
  `HEAD` is the detached pin `cc4678498680a31d22755137c40b4d62e78c2ff1`.
- `PINNED_COMMIT.txt` and `docs/environment.md` now hold the real smolagents pin and the real
  machine values. The oracle row is pinned too: the shoplite fixture was published to
  `deepanmpc/code0-oracle-repo` as commit `68f0938` (the repo first held a README-only stub).
- Harness fix: `parse_pin_record` used `\s*` after each label, which crossed newlines and filled
  blank PIN fields with the next line's text. It now uses `[ \t]*`. A missing `test-repo` origin is
  also a blocker now, and a `.git` suffix on the remote URL no longer counts as a mismatch.
