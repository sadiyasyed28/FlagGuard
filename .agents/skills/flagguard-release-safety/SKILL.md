---
name: flagguard-release-safety
description: Use FlagGuard's release-safety workflow for Flagsmith feature flags. Trigger when auditing a flag, comparing environments, preparing a rollout or rollback, or investigating release risk.
---

# FlagGuard Release Safety

Use this skill to investigate a Flagsmith feature-flag release with evidence and controlled actions.

## Workflow

1. Clarify the flag, project, target environment, and requested operation before making tool calls. If any are ambiguous, ask one concise question.
2. Start read-only. Check authentication with `flagsmith auth status`, then inspect the relevant environment and flag using the verified CLI commands in the repository's `skills/flagguard-release-safety/SKILL.md` command matrix.
3. Compare source and target values when a release or parity check is requested. Inspect enabled state, value, type, and variants/weights.
4. Treat missing experiment results as UNKNOWN. Never invent experiment metrics or convert unavailable evidence into a pass.
5. Apply FlagGuard's deterministic verdict rules:
   - Critical check failure → BLOCKED.
   - Warning, unknown, or missing required evidence → REVIEW REQUIRED.
   - All required checks pass → READY.
6. Explain each finding, then provide a rollout proposal and rollback guidance grounded in retrieved state.
7. Do not write during an audit or preparation-only request. For a requested change, show the exact operation, current and proposed configuration, impact, and rollback first.
8. Require the user's explicit typed confirmation in the form `<flag> <environment>`. Do not infer approval from a general “yes” or from the request to prepare.
9. Execute an approved write once only. Never retry a failed write automatically. Re-read the flag and verify the resulting state.
10. Produce a sanitized receipt. Never expose or log API keys, environment keys, or tokens.

## Boundaries

- Never make an unapproved or production write.
- Never claim a simulated browser demo performed live Flagsmith operations.
- Do not invent state, experiment results, time savings, or token counts.
- If the CLI response or permissions do not support a check, report the limitation and stop that check safely.

## Example prompts

- “Audit checkout_v2_3 in production.”
- “Compare Development and Production for checkout_v2_3.”
- “Prepare checkout_v2_3 for production.”
- “Prepare a rollback for checkout_v2_3 in production.”

For the full verified command matrix, implementation details, and examples, consult the repository's original skill at `skills/flagguard-release-safety/SKILL.md`.
