# Judge Walkthrough: Real Flagsmith Path

This walkthrough demonstrates FlagGuard's **real CLI-backed workflow**. It is separate from the public Render browser demo, which uses fixtures and makes zero Flagsmith requests.

## Before recording

- Use a Flagsmith project you own, preferably a disposable hackathon/demo project.
- Confirm the Flagsmith CLI is installed and authenticated: `flagsmith auth status`.
- Set the project ID/name explicitly; do not rely on the demo default.
- Never show, paste, or record environment API keys or `FLAGSMITH_API_KEY`.
- Do not run an approved write against production during a judge walkthrough.

## Show the real integration (read-only)

In a terminal connected to your own Flagsmith account:

```powershell
flagsmith auth status
flagsmith project list --json
flagguard "Audit <your-test-flag> in <your-test-environment>" --project <your-project-id>
```

Then demonstrate the release-preparation path:

```powershell
flagguard "Prepare <your-test-flag> for <your-test-environment>" --project <your-project-id> --json
```

Show the actual retrieved state, parity/experiment checks, deterministic verdict, proposed rollout and rollback, and generated sanitized report. This command is read-only unless `--apply` is explicitly supplied.

## Show the human-control boundary

For a safe recording, stop at the proposal and explain the approval gate. To demonstrate the complete write/read-back sequence, use only a disposable, non-production flag in a project you control:

1. Invoke the CLI with `--apply`.
2. Show the exact proposed command, current/proposed state, impact, and rollback.
3. Demonstrate that absent or mismatched typed confirmation is rejected without a write.
4. Only if intentionally testing the full path, approve the exact `<flag> <environment>` confirmation.
5. Show the single write attempt and subsequent read-back verification. Do not retry automatically after failure.

Never stage fake terminal output as if it came from a live Flagsmith account. If credentials or a suitable project are unavailable, use the public fixture demo and label it simulated.

## Suggested short demo sequence

1. State the release-risk problem.
2. Show `flagsmith auth status` and a real project/flag read.
3. Run FlagGuard's audit or prepare command.
4. Explain one concrete check and why the verdict is READY, REVIEW REQUIRED, or BLOCKED.
5. Show the receipt and rollback plan.
6. Show the approval boundary; optionally show verified write/read-back only in a disposable environment.
7. Close by distinguishing the live CLI workflow from the simulated public browser demo.
