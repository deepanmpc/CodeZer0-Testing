# DRAFT - NOT FILED - CANDIDATE ONLY

> This report has **not** passed the 3-of-5 reproduction rule and must not be added to the
> workbook **Bugs** sheet or counted as a confirmed defect yet. The author observed 1 failure in
> 1 attempt; 3 retries are still required. No personal account data, email address, token or
> authentication URL is included below.

## BUG-001 (CANDIDATE) - Authentication - Safari sign-in reports success but Code0 stays signed out - macOS Safari default browser

- **Classification:** Observation - Defect candidate pending reproduction at 3/5. Not filed.
- **Description:** On macOS, selecting **Sign in** in the Code0 panel opened Safari through VS Code's external-website prompt. The author completed the account-selection flow and Safari displayed `CodeZero is all set.`, but the Code0 panel in VS Code did not show a signed-in or ready state. Copying the authentication link from Safari into Brave completed sign-in. This blocks the normal Safari sign-in path; a cross-browser workaround exists. Observed by the author; recorded here by the assistant from the author's report. The assistant did not run or operate Code0.
- **Environment:** macOS 27.2.1 (build 26B131), arm64; VS Code 1.145.0; Code0 2.3.2 (`frigga.code0`, CodeZero AI IDE, VS Code Marketplace); Python 3.14.3; Safari is the default browser (Safari version not recorded); clean VS Code profile created with `code --user-data-dir "$HOME/.code0-qa/clean-profile" --extensions-dir "$HOME/.code0-qa/clean-extensions"`; no prior Code0 authentication in that profile; test repo and pinned commit: n/a.
- **Steps to Reproduce:**
  1. Launch the clean VS Code profile with Code0 2.3.2 installed and no prior Code0 authentication.
  2. Open the Code0 panel and select **Sign in**.
  3. At VS Code's external-website prompt, choose **Open** and let Safari open the authentication page.
  4. Choose the test account and complete the browser sign-in flow. Safari displays `CodeZero is all set.`
  5. Return to VS Code and observe the Code0 panel. On the first attempt it remained signed out and did not reach a signed-in/ready state.
  6. Workaround observed by the author: copy the authentication link from Safari into Brave and complete sign-in there; this succeeds.
- **Expected:** After successful browser authentication, the Code0 panel leaves the loading/signed-out state and shows a signed-in or ready indicator with no authentication error, per the `TC-INS-02` expected result. Code0 should not require a different browser to complete sign-in.
- **Actual:** Safari showed `CodeZero is all set.`, but VS Code remained signed out. The exact Code0 wording or error shown after returning to VS Code was not captured, and no screenshot of the post-Safari VS Code state exists yet. The Brave retry signed in successfully; the author's signed-in Code0 panel is recorded in `evidence/TC-INS-02_signedin_brave.png`. This was the first observed occurrence and has not been retested.
- **Reproducibility:** 1/5 - only one attempt has been made; 3 additional retries and 1 confirmation attempt are pending. Not confirmed.
- **Severity:** Not assigned - candidate only. If confirmed, likely S2 because the core authentication flow is unusable in Safari, but a Brave workaround exists; S1 is not supported because the extension is not wholly unusable and there is a reasonable workaround.
- **Priority:** Not assigned - candidate only. If confirmed, likely P2 because the flow is important but a workaround exists; frequency across Safari users and browser versions is not yet established.
- **Evidence:** `evidence/TC-INS-02_signin_prompt.png`; `evidence/TC-INS-02_signedin_brave.png`; `evidence/BUG-001_external_browser_prompt_redacted.png`; `evidence/BUG-001_safari_account_redacted.png`; `evidence/BUG-001_safari_auth_success_redacted.png`. Installation evidence: `evidence/TC-INS-01_marketplace.png`. The unredacted originals remain in `docs/` and are withheld because they contain personal data, recent-project names, and an authentication URL with state. The auth URL and account details must not be submitted.
- **Linked TC:** TC-INS-02 (primary). TC-INS-01 is installation evidence only and is not the failing flow.
- **Status:** Draft - not filed; pending 3/5 reproduction.
- **Retest result:** Not retested.

## Required before filing

1. Retry the Safari flow three more times from a signed-out clean-profile state, keeping evidence for each attempt; report the exact Code0 panel state after Safari shows `CodeZero is all set.`
2. Record the Safari version, confirm Safari is the system default browser, and note whether any browser prompt or callback error appeared.
3. Capture a screenshot or recording of VS Code after the Safari success page, plus the Code0 output channel and Extension Host log for the attempt.
4. If at least 3 of 5 attempts fail, change the classification to **Defect**, assign the final severity/priority using `docs/severity-rubric.md`, add BUG-001 to the workbook **Bugs** sheet, link TC-INS-02, and update the test-case result. If fewer than 3 of 5 fail, keep this as an observation in `notes.md` and do not file it as a defect.
