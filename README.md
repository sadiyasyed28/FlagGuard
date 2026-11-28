# 🛡️ FlagGuard
### Ship behind flags. Release with confidence.

> **Your release-day co-pilot for Flagsmith.**  
> It checks the switch before you flip it—and makes sure you can flip it back.

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Flagsmith](https://img.shields.io/badge/Powered%20by-Flagsmith-6C47FF)](https://www.flagsmith.com/)
[![Tests](https://img.shields.io/badge/Tests-104%20passed-brightgreen)](#-quality-checks--honest-limitations)
[![License](https://img.shields.io/badge/License-see%20repository-lightgrey)](#)

**FlagGuard was built for Toggle Wars (WeMakeDevs × Flagsmith)**, with a focus on **Track 02: AI Agents & Feature Flags** and **Track 04: Flagsmith Agent Skills**.

- **Live Demo:** https://flagguard-blzi.onrender.com *(simulated Flagsmith fixtures, read-only, no credentials or live writes)*
- **Repository:** https://github.com/sadiyasyed28/FlagGuard

---

## 🎮 The 30-second version

Imagine you're about to release a new checkout feature.

The feature is ON in Development—but OFF in Production. Is it safe to release? Did you check the experiment? What if the release goes wrong?

Instead of bouncing between dashboards and hoping you remembered everything, ask FlagGuard:

`Prepare checkout_v2_3 for production`

FlagGuard gathers the relevant Flagsmith facts, runs its checks, gives you a verdict, and prepares a rollout and rollback plan.

**It does not blindly ship. It does not secretly change flags. You stay in control.**

---

## 🧭 Jump around

<details>
<summary>Click to explore this README</summary>

- [Live demo](#-live-demo)\n- [The problem](#-the-problem-the-release-button-is-too-easy-to-press)
- [How the workflow works](#-how-the-workflow-works)
- [Verdict game](#-the-verdict-game)
- [Safety rules](#-safety-is-the-feature)
- [Architecture](#-under-the-hood)
- [Run it locally](#-try-flagguard)
- [Demo walkthrough](#-the-demo-watch-the-guard-work)
- [Agent Skill](#-track-04-the-skill-that-travels)
- [Token measurement](#-less-noise-more-signal)
- [Project milestones](#-project-milestones)
- [Tests and limitations](#-quality-checks--honest-limitations)

</details>

---

## 🌐 Live demo\n\n**[Open FlagGuard](https://flagguard-blzi.onrender.com)**\n\nTry the Ready, Review, and Blocked scenarios in the browser. The public demo uses simulated Flagsmith fixtures: it makes no external Flagsmith requests and cannot change flags. The free Render instance may take around a minute to wake after inactivity.\n\n## 🚨 The problem: the release button is too easy to press

Feature flags are powerful. They let teams switch features on or off without redeploying an application.

But a production release can go sideways when someone:

- forgets to compare Development and Production;
- misses a flag or targets the wrong environment;
- overlooks experiment or variant information;
- has no clear rollback plan;
- makes a change without an explicit approval step.

FlagGuard turns those scattered checks into one repeatable, evidence-first workflow.

## 🔄 How the workflow works

```mermaid
flowchart TD
    A["🗣️ Ask in plain English"] --> B["🧩 Parse the request"]
    B --> C["🔎 Read relevant Flagsmith state"]
    C --> D["🧪 Run deterministic checks"]
    D --> E{"Verdict"}
    E -->|BLOCKED| F["⛔ Stop and explain"]
    E -->|REVIEW REQUIRED| G["👀 Show evidence and risks"]
    E -->|READY| H["✅ Prepare rollout plan"]
    G --> I["🧯 Prepare rollback plan"]
    H --> I
    I --> J{"User explicitly approves?"}
    J -->|No| K["🛑 No write"]
    J -->|Yes| L["⚙️ Execute once"]
    L --> M["🔁 Read back from Flagsmith"]
    M --> N["🧾 Save redacted audit report"]
```

### Supported release operations

| Operation | Example plain-English request | Required checks |
|---|---|---|
| **Prepare release** | `Prepare checkout_v2_3 for production` | Flag existence, Environment parity, Experiment & variants |
| **Audit flag** | `Audit checkout_v2_3 in production` | Flag existence, Experiment & variants |
| **Compare environments** | `Compare development and production for checkout_v2_3` | Flag existence, Environment parity |
| **Prepare rollback** | `Prepare a rollback for checkout_v2_3` | Flag existence, Experiment & variants |

### What FlagGuard checks

| Check | The plain-English question |
|---|---|
| **1. Flag exists and state** | “Are we looking at the right flag in the target environment?” |
| **2. Environment parity** | “What is different between Development and Production?” |
| **3. Experiment & variants** | “What variants and experiment evidence are available?” |
| **Optional release context** | “Did the user provide conditions that should affect this release?” |

### 🕹️ The verdict game

<details>
<summary>🟢 READY — all required checks passed</summary>

The required checks have passed with the available evidence. FlagGuard can present the proposed action—but the human approval gate still applies before a write.

</details>

<details>
<summary>🟡 REVIEW REQUIRED — pause and inspect</summary>

A check returned a warning, unknown result, or required evidence was unavailable. Read the findings before deciding. **Unknown does not mean safe.**

</details>

<details>
<summary>🔴 BLOCKED — stop right there</summary>

A critical check failed, such as a missing flag or invalid environment. FlagGuard stops early instead of continuing with a risky plan.

</details>

The verdict engine is **deterministic Python logic**, not an LLM making up a safety score.

---

## 🧯 Safety is the feature

FlagGuard follows one simple rule:

> **The agent prepares and explains. The human decides.**

- **Read-only by default:** a normal run does not change Flagsmith.
- **Explicit opt-in:** writes require `--apply`.
- **Typed approval:** the user must confirm the exact flag and environment.
- **No automatic retries:** a failed write is not blindly repeated.
- **Read-back verification:** after an approved write, FlagGuard checks the actual state in Flagsmith.
- **Audit trail:** a JSON report records the workflow, with secrets redacted.

This is a release assistant—not an autonomous production deployer.

---

## 🧠 Under the hood

```text
Your request
   │
   ▼
parser.py ── understands the request
   │
   ▼
agent.py ── coordinates the workflow
   │
   ├── flagsmith_client.py ── reads/writes through verified CLI + API paths
   ├── checks.py ── evaluates release evidence
   ├── verdict.py ── calculates READY / REVIEW REQUIRED / BLOCKED
   ├── planner.py ── proposes rollout and rollback
   ├── approval.py ── enforces the human gate + read-back
   └── audit.py ── creates a redacted report + terminal summary
             │
             ▼
       token_metrics.py
       measures payload size
```

<details>
<summary>📂 Meet the important files</summary>

| File | Its job |
|---|---|
| `flagguard/parser.py` | Turns natural-language requests into structured data |
| `flagguard/flagsmith_client.py` | Connects to Flagsmith |
| `flagguard/checks.py` | Runs the release checks |
| `flagguard/verdict.py` | Applies the deterministic verdict rules |
| `flagguard/planner.py` | Builds rollout and rollback proposals |
| `flagguard/approval.py` | Controls approval and verified execution |
| `flagguard/agent.py` | Orchestrates the workflow |
| `flagguard/audit.py` | Writes audit reports, Release Safety Receipts, and renders summaries |
| `flagguard/cli.py` | Exposes the command-line interface |
| `flagguard/token_metrics.py` | Estimates payload token size and reduction |

</details>

---

## 🚀 Try FlagGuard

### 1. You need

- Python 3.11 or newer
- Git
- A Flagsmith account and the [Flagsmith CLI](https://github.com/Flagsmith/flagsmith-cli)

### 2. Clone and install (Windows PowerShell)

```powershell
git clone https://github.com/sadiyasyed28/FlagGuard.git
cd FlagGuard

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -e ".[dev]"
```

### 3. Install and sign in to Flagsmith

```powershell
irm https://raw.githubusercontent.com/Flagsmith/flagsmith-cli/main/install.ps1 | iex

flagsmith --version
flagsmith login
flagsmith auth status
```

### 4. Connect a safe demo project

Use a **disposable Flagsmith project**, not a production project, for your first run.

The verified demo setup used:

- Project: `FlagGuard Demo`
- Environments: `Development` and `Production`
- Feature: `checkout_v2_3`
- Variant: `one_click_checkout` (50%); the default control value is implicit
- Development: enabled
- Production: disabled

Development is used as the staging/source environment in this demo.

### 5. Optional API fallback

Copy the example environment file:

```powershell
Copy-Item .env.example .env
```

Add an Admin API key only if you need the documented API fallback. **Never commit `.env` or credentials.**

### 6. Run the local simulated web demo (optional)

```powershell
.\.venv\Scripts\uvicorn.exe app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000` to run the simulated, read-only web UI locally.

---

## 🧪 The demo: watch the guard work

Run these from the project folder.

<details>
<summary>▶️ Demo 1 — A missing flag gets stopped</summary>

```powershell
.\.venv\Scripts\flagguard.exe "Prepare nonexistent_flag for production" --project "FlagGuard Demo"
```

Expected story: Check 1 fails, the verdict is **BLOCKED**, and the workflow stops early.

</details>

<details>
<summary>▶️ Demo 2 — Prepare a real release</summary>

```powershell
.\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for production" --project "FlagGuard Demo"
```

Expected story: FlagGuard compares the environments, reports the available experiment/variant evidence, calculates the verdict, and prepares a rollout plus rollback plan. This command is read-only.

</details>

<details>
<summary>▶️ Demo 3 — Approval, change, and verification</summary>

```powershell
.\.venv\Scripts\flagguard.exe "Prepare checkout_v2_3 for production" --project "FlagGuard Demo" --apply
```

Expected story: FlagGuard asks for the exact typed confirmation. Rejecting it means no write. Approving it permits one operation, followed by a Flagsmith read-back and audit report.

**Rehearse only against the disposable demo environment.**

</details>



---

## 🧰 Track 04: the skill that travels

FlagGuard includes a self-contained agent skill:

[`skills/flagguard-release-safety/SKILL.md`](skills/flagguard-release-safety/SKILL.md)

It gives a compatible coding agent the release-safety workflow, verified Flagsmith commands, verdict rules, approval requirements, and verification practices.

The goal: make the safety procedure reusable—not trapped in one terminal session. Validated in an Antigravity coding-agent session against `FlagGuard Demo` (not separately tested in third-party skill runners).

---

## 📉 Less noise, more signal

Flagsmith CLI supports filtered output. FlagGuard measured the difference on the disposable demo payloads:

| Measurement | Unfiltered | Filtered |
|---|---:|---:|
| Estimated context tokens | 575 | 127 |
| Estimated total incl. request | 584 | 136 |

**Measured context reduction: 77.91%.**

These are **character-based token estimates** (`ceil(characters / 4)`), not actual hosted-model billing tokens. The deterministic CLI workflow does not call a hosted LLM, so actual provider token usage is not claimed.

Details: [filtered vs. unfiltered](examples/filtered_vs_unfiltered.md) · [measurement JSON](examples/token_measurement.json) · [3-trial benchmark](examples/benchmark_results.json)

**Benchmark summary (3 paired read-only trials on `FlagGuard Demo`, `checkout_v2_3`):**
- **User commands:** Reduced from **5** CLI/API commands to **1** FlagGuard command (`-4` commands).
- **Elapsed time:** FlagGuard was **slower** than the zero-think-time scripted 5-command baseline (**14.659s** median vs. **5.833s** median; `-8.826s` / `-151.31%`), because FlagGuard runs uncached internal environment/feature lookups per read plus Python/Rich startup and audit JSON writing.
- **Limitations:** 3 scripted trials are not statistically significant, exclude human think/typing time, and involve no hosted LLM calls. See [benchmark methodology](docs/benchmark_methodology.md).

---

## 🏗️ Project Milestones

| Milestone | Summary | Evidence |
|---|---|---|
| **Foundation & Flagsmith Spike** | Repo setup, `.venv`, Flagsmith CLI `v2.0.0`, verified command matrix, `FlagGuard Demo` | [verified_command_matrix.md](docs/verified_command_matrix.md) |
| **Core Safety Engine** | Request parser, CLI/API client, 3 deterministic checks, plain-Python verdict engine | `flagguard/` & `tests/` |
| **Controlled Execution & Audit** | Rollout/rollback planner, typed `<flag> <environment>` approval gate, read-back verification, redacted JSON audit + Release Safety Receipt | [sample_receipt.md](examples/sample_receipt.md) |
| **Actionable Risk & Benchmark** | Severity-grouped CLI/audit findings (`Why it matters`), 3-trial honest developer benchmark, character-based payload token estimate | [benchmark_results.json](examples/benchmark_results.json) |
| **Agent Skill & Reproducibility** | Track 04 `SKILL.md` validated in Antigravity, clean-clone setup verification, demo script & submission checklist | [SKILL.md](skills/flagguard-release-safety/SKILL.md) |

The code and documentation are pushed to the repository. Recording/uploading the final video and completing the external hackathon submission are separate actions.

---

## 🧪 Quality checks & honest limitations

Run the offline test suite:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

**104 tests passed in the latest local validation.** Unit tests use mocked Flagsmith responses and simulated fixtures (and run automatically on pushes/PRs to `main` via [CI](.github/workflows/ci.yml)); live CLI checks and a fresh-clone setup were also validated against the disposable demo project ([clean setup report](docs/clean_setup_validation.md)).

A few honest limitations:

- The demo feature is named `checkout_v2_3` because the verified Flagsmith CLI workflow did not support renaming it.
- The default `control` value is represented implicitly by Flagsmith.
- With no experiment events, Flagsmith returns no experiment winner; FlagGuard reports **UNKNOWN** rather than inventing evidence.
- Token measurements are estimates, not actual LLM usage.
- The public web demo is a simulated, read-only walkthrough of the deterministic safety engine. It does not connect to a live Flagsmith account or execute changes.

---

## 💡 The philosophy

A release tool should not just make shipping faster.

It should make **unsafe shipping harder**.

FlagGuard brings the checks, the plan, the approval, and the proof together—so the person holding the release button can make a better decision.

**Guard the flag. Keep the human in charge.** 🛡️

---

### Built for Toggle Wars · WeMakeDevs × Flagsmith
