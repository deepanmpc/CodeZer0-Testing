# Run Sheet - three remaining manual cases

> Written by an agent. It contains **no** Code0 results. Every value below is a blank for the
> author to fill from a real run. Product under test: Code0 2.3.2 only.
> Repos are the question material: `smolagents` (real code) and `shoplite` (oracle, known answers).

## Card 1 - TC-USA-02, empty-input step only (about 2 minutes)

Already done: normal question `What is the entry point of this repository?` on the oracle repo.
Observed: first output about 2 s, completion about 30 s, footer `23s · 26k tokens · 6 tools`.

Do only this:

1. Click the question input. Press **Enter** with no text. Write down the time.
2. Take a screenshot at once: `evidence/TC-USA-02_empty-input.png`.
3. Copy the exact message text, character for character. Do not correct spelling.
4. Is the Send control clickable with empty text? Click it once and note what happens.
5. Did the input box clear? Did the panel send anything? Did any request start?
6. Does the message name a next action (for example "type a question", "retry", "choose a repo")?

Record in the workbook row `TC-USA-02`:

| Field | Value to enter |
|---|---|
| Actual Result | Empty input: "`<exact message>`". Send button disabled: yes/no. Next action named: yes/no. |
| Status | Pass if a visible validation message appears and nothing is sent; otherwise Fail |
| Evidence | `evidence/TC-USA-02_repo_entrypoint.png`, `evidence/TC-USA-02_empty-input.png` |
| Run Date | today |
| Code0 Version | 2.3.2 |

## Card 2 - TC-ERR-01, offline and recovery (about 3 minutes)

Precondition: the oracle repo is connected and indexed, and one normal question has completed in
this session. Do not change Code0 settings during this run.

1. Ask one normal question first and let it finish. This proves the session works online.
2. Turn the network off for the whole machine: click the Wi-Fi icon in the menu bar and turn Wi-Fi
   off. Confirm that a browser page fails to load.
3. Back in VS Code, submit exactly: `What is the entry point of this repository?`
   Start a stopwatch at the moment you press Enter.
4. Watch the panel. At about 5 s, 15 s, 30 s and 60 s write one line: what is visible (spinner,
   stage text, error, retry button, nothing).
5. Take screenshots: `evidence/TC-ERR-01_offline.png` and, if an error appears,
   `evidence/TC-ERR-01_offline_error.png`.
6. Do not close the panel. Open Output -> Code0 and Developer: Show Logs (Extension Host). Save the
   last 50 lines: `evidence/TC-ERR-01_code0-log.txt`.
7. Turn Wi-Fi back on. Wait for the network to return.
8. Click Retry if Code0 offers one. If not, submit the same question again. Start a second stopwatch.
9. Record when the answer starts and when it completes.

Record in the workbook row `TC-ERR-01`:

| Field | Value to enter |
|---|---|
| Actual Result | Visible error within 60 s: yes/no. Exact text: "`<quote>`". Retry control: yes/no. States seen at 5/15/30/60 s. Recovery time after reconnect: `__ s`. |
| Status | Pass if a visible cause or retry control appears within 60 s and the retry answers after reconnect; Fail if it spins past 60 s with no message; Blocked if you cannot disable the network |
| Evidence | the three files above |
| Run Date / Code0 Version | today / 2.3.2 |

If it spins with no message, repeat the offline step 3 more times before you call it a defect. A
defect needs 3 of 5 attempts.

## Card 3 - TC-INS-03, cancel, close, then sign in (about 6 minutes)

Precondition: clean profile, Code0 installed, signed **out**, no saved auth state.

1. Select sign in. Note the exact consent screen title.
2. Select **Cancel** or **Deny**. If the page has no such control, use the browser Back button and
   write "no cancel control" in Notes.
3. Return to VS Code. Record the panel state and the exact message. Screenshot:
   `evidence/TC-INS-03_cancel.png`.
4. Sign in again. When the browser opens, close the tab before you finish. Return to VS Code.
   Record the panel state and message. Screenshot: `evidence/TC-INS-03_closed-tab.png`.
5. Sign in a third time and complete it with your personal test account.
6. Record the signed-in/ready state. Screenshot: `evidence/TC-INS-03_complete.png`.
7. Redact the account name, e-mail and any URL with a state token before you commit a screenshot.

Record in the workbook row `TC-INS-03`:

| Field | Value to enter |
|---|---|
| Actual Result | Cancel: "`<message>`". Closed tab: "`<message>`". Third attempt: signed in yes/no, time `__ s`. |
| Status | Pass if both aborted attempts return to signed-out with a usable retry, and attempt 3 succeeds without reinstall |
| Evidence | the three screenshots |
| Notes | exact consent screen title; browser name; any deviation |

Known context: TC-INS-02 showed that Safari reported success but VS Code stayed signed out, and
Brave worked. If Safari fails again here, write it as a deviation, not a new bug. It belongs to
BUG-001.

## Send back to the agent

Paste these five things and the workbook rows and `notes.md` get filled for you:

1. The exact empty-input message, plus whether Send was disabled.
2. The offline timeline: what you saw at 5, 15, 30 and 60 s, and the exact error text.
3. The recovery time after you reconnected.
4. The cancel and closed-tab messages, and whether attempt 3 signed in.
5. The evidence file names you actually saved.

Rules that still hold: a message with no exact text does not become a status. A case stays
`Not Run` until its Actual Result is filled. Do not mark Pass from memory.
