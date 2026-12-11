# Crash-Override: Layered Agentic AI Workflows for Human-Centric Software Development

CS 567 final project, Colorado State University, Fall 2026 · Christopher Mills and Amber Ferrell

Developers increasingly review code written by AI agents. This project asks two questions:
do extra planning and review agents improve the code or the developer's review of it, and
does showing the agents' work in a 3D room instead of a 2D app change how developers judge it?

The system runs three agent workflows on GPT-4.1, scores every code change against hidden
tests, and shows the agents' outputs in a 2D web app or a 3D WebXR room:

| Workflow | Agents, in order |
| --- | --- |
| Programmer only | programmer |
| Programmer + Reviewer | programmer → reviewer |
| Planner + Programmer + Reviewer | planner → programmer → reviewer |

The user study was a 3 × 2 within-subjects design (3 workflows × 2 displays) with 11
participants and 66 trials. The anonymized data and the scripts that produce every result
in the paper are in this repository.

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate              # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

python scripts/generate_all_results.py # every table, figure and statistical test in the paper
```

To try the two displays, run each of these in its own terminal (with the environment active):

```bash
python -m src.backend.main serve       # 3D room: open http://localhost:8000/xr.html?participant=p99
streamlit run src/frontend/app_2d.py   # 2D app:  open http://localhost:8501 and enter p99
```

`p99` is a test ID. Its decisions are saved to `runtime/decisions.jsonl` with the study data,
so remove them afterward (see step 3 of [Run study sessions remotely](#run-study-sessions-remotely)).

## Contents

- **Overview:** [Repository structure](#repository-structure)
- **Using the system:** [Requirements](#requirements) · [Set up the environment](#set-up-the-environment) · [Run the example calculator](#run-the-example-calculator) · [Generate agent output](#generate-agent-output)
- **Running the study:** [In person](#run-a-study-session-in-person) · [Remotely](#run-study-sessions-remotely) · [Experiment mode and researcher tools](#experiment-mode-and-researcher-tools)
- **Results:** [Reproduce the statistics, figures and tables](#reproduce-the-statistics-figures-and-tables) · [Study data](#study-data)
- **Other:** [Run the tests](#run-the-tests) · [Known problems](#known-problems) · [Use of AI in the code](#use-of-ai-in-the-code)

## Repository structure

```
FA26_CS567_CrashOverride/
├── baseline/                         # The app the agents modify (unchanged during the study)
│   ├── app/example_calculator.py     # Console calculator: +, -, *, /
│   └── tests/                        # Its 4 visible tests
├── experiment/                       # Study material
│   ├── tasks/                        # The 6 feature requests (demo_task = floor division, modulo, exponent, ...)
│   ├── hidden_tests/                 # Researcher-only tests that decide whether a change is correct
│   ├── reference_solutions/          # Researcher-only correct implementations
│   ├── demo_fixtures/                # Offline agent outputs and the planted-bug versions
│   └── participant_context.json      # Study introduction and questions shown to participants
├── src/
│   ├── backend/
│   │   ├── main.py                   # Command line: generate, evaluate, serve, host, analyze, export-participant, merge
│   │   ├── agents/                   # Planner, programmer and reviewer roles (strict JSON output)
│   │   ├── pipelines/                # The three workflows; caches every output
│   │   ├── services/                 # OpenAI and demo providers, hidden-test scoring, HTTPS certificate
│   │   ├── experiment/               # Counterbalanced schedule, sessions, trial sections, metrics, remote export/merge
│   │   ├── server.py                 # Web server for the 3D room and its API
│   │   └── host.py, links.py         # One-command remote hosting through cloudflared tunnels
│   └── frontend/
│       ├── app_2d.py                 # 2D condition (Streamlit)
│       └── web/                      # 3D condition (Three.js WebXR room: xr.js, room.js)
├── runtime/
│   ├── cache/                        # The 24 cached agent outputs used in the study
│   ├── runs/                         # Each of those changes applied to a runnable copy of the calculator
│   └── decisions.jsonl               # Study data: 66 anonymized decisions
├── scripts/                          # Statistics, figures and tables for the paper
│   ├── generate_all_results.py       # Runs the three scripts below
│   ├── agent_metrics.py              # Table 1, Table 2, Figure 2
│   ├── participant_stats.py          # Table 3, Table 4, every test in Section 5.2
│   ├── participant_figures.py        # Figures 3 and 4
│   ├── load_data.py                  # Shared paths and data loaders
│   └── output/                       # Generated figures and CSV tables
├── tests/                            # System tests
├── HOSTING.md                        # Detailed guide to hosting remote sessions
├── PARTICIPANT_SETUP.md              # Setup guide for offline remote participants
├── requirements.txt                  # System and analysis packages
├── .env.example                      # OpenAI settings used in the study (gpt-4.1, temperature 0, seed 567)
└── Notebooks/ · Proposal/ · Research Sources/ · Images/   # Planning notes, proposal, background papers
```

## Requirements

| Need | Version / notes |
| --- | --- |
| Python | 3.10 or newer (developed on 3.10 in WSL Ubuntu and Windows) |
| OS | Windows (PowerShell or WSL), macOS or Linux |
| Python packages | `requirements.txt`: openai, python-dotenv, streamlit, pygments, cryptography (system); pandas, numpy, scipy, matplotlib (analysis) |
| Browser | Any current browser for the 2D app and the desktop version of the 3D room |
| VR headset (optional) | Meta Quest 2, 3, 3S or Pro with the Meta Quest Browser. Without a headset the 3D room runs in a desktop browser (mouse drag to look, W/A/S/D to walk). |
| OpenAI API key (optional) | Only to generate new outputs with GPT-4.1. The study outputs are already cached in `runtime/cache/`, and a `demo` provider runs offline. |
| cloudflared (optional) | Only for remote sessions over public links ([Run study sessions remotely](#run-study-sessions-remotely)). |

Nothing needs to be compiled; there is no build step beyond installing the Python packages.

## Set up the environment

Run every command in this README from the repository root.

```bash
git clone https://github.com/csu-hci-projects/FA26_CS567_CrashOverride.git
cd FA26_CS567_CrashOverride
```

Create and activate a virtual environment, then install the packages:

**macOS / Linux / WSL**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Windows PowerShell**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell refuses to run the activate script, run `Set-ExecutionPolicy -Scope Process Bypass`
first. Activate the environment again in every new terminal you open.

Only if you want to call GPT-4.1: copy the example settings and add your key.

```bash
cp .env.example .env        # PowerShell: copy .env.example .env
```

`.env` holds `OPENAI_API_KEY`, `OPENAI_MODEL=gpt-4.1`, `OPENAI_TEMPERATURE=0` and
`OPENAI_SEED=567` (the settings used in the study). `.env` is in `.gitignore`.

## Run the example calculator

The baseline application that the agents modify is a small console calculator in
`baseline/app/` (standard library only).

```bash
python baseline/app/example_calculator.py
```

Choose `+`, `-`, `*` or `/`, then enter two numbers; enter `q` to quit. Its visible tests:

```bash
python -m unittest discover -s baseline/tests -v
```

The six feature requests the agents implement are in `experiment/tasks/` (floor division =
`demo_task`, modulo, exponent, reuse_answer, overflow_guard, result_format).

## Generate agent output

**The outputs used in the study are already in `runtime/cache/` (with each change applied in
`runtime/runs/`) and are what every session shows. To try the generator without changing what
sessions show, pass `--runtime runtime/sandbox`**
(see [Known problems](#known-problems)).

Offline, with the `demo` provider (no API key; uses fixtures in `experiment/demo_fixtures/`):

```bash
# one task and workflow
python -m src.backend.main generate --provider demo --architecture programmer_only --runtime runtime/sandbox

# all 6 tasks x 3 workflows = 18 changes, each scored against the hidden tests
python -m src.backend.main generate --all --provider demo --runtime runtime/sandbox
```

`--architecture` is one of `programmer_only`, `programmer_reviewer`,
`planner_programmer_reviewer`; `--task` takes a file from `experiment/tasks/`
(default `demo_task.json`).

With GPT-4.1 (needs `.env`, see [Set up the environment](#set-up-the-environment)), the way the study material was made:

```bash
# 18 live changes (response_01..18 in the study)
python -m src.backend.main generate --all --provider openai --runtime runtime/sandbox

# live planner and reviewer, planted bugs in the programmer output for modulo and
# overflow_guard (response_19..24 in the study)
python -m src.backend.main generate --provider openai-seeded --task experiment/tasks/modulo.json --architecture programmer_only --runtime runtime/sandbox
#   ...repeat for the other two architectures, and for experiment/tasks/overflow_guard.json
```

Each run prints the hidden-test pass rate and the correct participant decision, for example
`response_01: demo_task / programmer_only -> hidden tests 100%, should accept`, and writes:

- `<runtime>/cache/response_XX.json`: task, every agent's prompt and response, token counts and
  times, the changed files, the diff, and the hidden-test results;
- `<runtime>/runs/response_XX/repo/`: a copy of the calculator with the change applied, which
  you can run, for example `python runtime/sandbox/runs/response_01/repo/app/example_calculator.py`;
- `<runtime>/runs/response_XX/events.jsonl`: the workflow's event log.

Re-score cached outputs against the hidden tests:

```bash
python -m src.backend.main evaluate runtime/cache/response_*.json
```

## Run a study session in person

Use this when the participant is in the room, with the laptop and a Quest on the same Wi-Fi.

**Terminal 1: 3D/VR page** (served over HTTPS on the local network, which WebXR requires)

```bash
python -m src.backend.main serve --https
```

It prints an address such as `https://192.168.1.23:8000`. On Windows, allow Python on private
networks if the firewall asks.

**Terminal 2: 2D app**

```bash
streamlit run src/frontend/app_2d.py
```

It opens `http://localhost:8501`.

**Starting the participant** (IDs `p01`, `p02`, ...; the number picks their row of the
counterbalanced schedule). Odd IDs start in 2D, even IDs start in 3D. Each participant does
three trials in each display and switches once.

1. In the headset, open the **Browser** app and go to the address from terminal 1. The first
   time it warns "Your connection is not private": choose Advanced, then Proceed (the
   certificate was made by the laptop).
2. Enter the participant ID and press **Start VR session**. The headset waits until it is the
   participant's turn in VR.
3. On the laptop, enter the same ID in the 2D app's sidebar and press **Begin**.
4. Both screens move on by themselves: the laptop continues once the VR part is done, and the
   headset says when it is the participant's turn. In the headset the participant presses
   **Enter VR**.

Without a headset, open `http://localhost:8000/xr.html?participant=p02` in a desktop browser:
drag with the mouse to look around and use W/A/S/D to walk.

**VR controls:** trigger = click. Grip (hold) = grab and move a panel; while holding, the
thumbstick pushes it away or pulls it closer. Left thumbstick = walk. Right thumbstick = scroll
the panel you point at (up/down) or turn (left/right). Panels snap to the walls when released
near them; **Reset layout** puts everything back.

**USB alternative** (developer mode and adb): run `python -m src.backend.main serve` without
`--https`, then `adb reverse tcp:8000 tcp:8000` and open `http://localhost:8000` in the headset.

Every decision is appended to `runtime/decisions.jsonl` ([Study data](#study-data)). To rerun a participant,
use a new ID or remove their lines from that file.

## Run study sessions remotely

Participants open two temporary public links: the 2D app in their laptop browser and the 3D
page in their Quest (or desktop) browser. Everything still runs, and saves, on the researcher's
laptop. Full details and troubleshooting: [HOSTING.md](HOSTING.md).

**Step 1: download cloudflared into the repository root (once).** It is in `.gitignore`.

| System | Command |
| --- | --- |
| WSL / Linux | `curl -L -o cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 && chmod +x cloudflared` |
| macOS (Apple silicon) | `curl -L https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-darwin-arm64.tgz \| tar xz` |
| Windows PowerShell | `curl.exe -L -o cloudflared.exe https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe` |

Check it: `./cloudflared --version` (PowerShell: `.\cloudflared.exe --version`).

**Step 2a: one command (unattended study).**

```bash
python -m src.backend.main host
```

This starts the 3D page (port 8000), the 2D app (port 8501) and two tunnels, checks both links
from the internet, and prints them with two lines to paste into the sign-up Apps Script.
Participant links end in `?pid=p03`, so the ID is filled in, and each app hands the participant
to the other when its part is done. Leave the window open; Ctrl+C stops everything. Logs are in
`runtime/logs/`.

**Step 2b: manual (live session on a video call).** Four terminals, each with the virtual
environment active:

```bash
python -m src.backend.main serve                                   # terminal 1: 3D page, port 8000
streamlit run src/frontend/app_2d.py --server.headless true        # terminal 2: 2D app, port 8501
./cloudflared tunnel --url http://localhost:8000                   # terminal 3: public 3D link
./cloudflared tunnel --url http://localhost:8501                   # terminal 4: public 2D link
```

Each tunnel prints a `https://<random-words>.trycloudflare.com` link.

**Step 3: test the links from another network** (for example a phone on mobile data) with the
test ID `p99`, then check the decision saved and remove the test lines:

```bash
tail -n 1 runtime/decisions.jsonl          # should show "participant_id": "p99"
grep -v '"participant_id": "p99"' runtime/decisions.jsonl > runtime/tmp.jsonl && mv runtime/tmp.jsonl runtime/decisions.jsonl
```

**Offline alternative (participant edition).** For a participant who runs everything on their
own laptop and emails back their decisions:

```bash
python -m src.backend.main export-participant          # -> dist/crash-override-participant.zip
python -m src.backend.main merge runtime/remote/p03.jsonl --dry-run
python -m src.backend.main merge runtime/remote/p03.jsonl
```

The zip has the cached outputs but no hidden tests, reference solutions or scores; the
participant follows [PARTICIPANT_SETUP.md](PARTICIPANT_SETUP.md) (included as its README).

## Experiment mode and researcher tools

```bash
python -m src.backend.experiment.schedule --participants 12     # full counterbalanced trial order
python -m src.backend.experiment.check_suites                   # validate hidden test suites
python -m src.backend.main analyze                              # decisions -> runtime/analysis/trials.csv, summary.csv
```

- **Researcher preview:** in the 2D app's sidebar (only on the host computer, never through a
  public link) to view any trial without recording a decision.
- Sessions use the newest cached output for each task and workflow in `runtime/cache/`. In the
  study these were `response_01..18` (live changes) with `response_19..24` replacing the modulo
  and overflow_guard changes (planted bugs).
- Participant-facing text (study introduction, questions) is in
  `experiment/participant_context.json`. `experiment/hidden_tests`, `reference_solutions` and
  `demo_fixtures` are researcher-only and never shown to agents or participants.

## Reproduce the statistics, figures and tables

All analysis is in `scripts/` (Python; pandas, numpy, scipy, matplotlib, installed by
`requirements.txt`). With the virtual environment active:

```bash
python scripts/generate_all_results.py
```

This prints every number in the paper's Results section and writes the figures and tables to
`scripts/output/`. Each script can also be run on its own:

| Script | Input | Produces (paper) |
| --- | --- | --- |
| `scripts/agent_metrics.py` | `runtime/cache/response_01..18.json` | Table 1, Table 2, Figure 2 (`fig_agent_cost.png`), Section 5.1 numbers, `agent_metrics.csv` |
| `scripts/participant_stats.py` | `runtime/decisions.jsonl` | Table 3 (`table3.csv`), Table 4 (`table4.csv`), every test and count in Section 5.2 |
| `scripts/participant_figures.py` | `runtime/decisions.jsonl` | Figure 3 (`fig_participant_accuracy.png`), Figure 4 (`fig_display_paired.png`) |
| `scripts/load_data.py` | | Shared paths and loaders used by the scripts above |

Tests used: Wilcoxon signed-rank on per-participant means for 2D vs. 3D (effect size
r = Z/sqrt(n), n = participants with a nonzero difference), Friedman with Kendall's W across
workflows (pairwise Wilcoxon follow-ups when significant), Fisher's exact test for H1 and a
Mann-Whitney U test for confidence (both at trial level), alpha = .05, no correction for multiple
comparisons. To analyze another copy of the decision log, set `CRASHOVERRIDE_DECISIONS` to
its path.

Figure 2 in the paper was drawn in Excel from the same numbers; `agent_metrics.py` redraws it
with matplotlib, so its values match but its styling differs slightly.

## Study data

`runtime/decisions.jsonl` holds the 66 decisions (11 participants x 6 trials), one JSON
object per line. It is anonymized: participants appear only as codes `p01` to `p11`, and no
names, email addresses, IP addresses, devices or free-text answers were recorded. Fields:

| Field | Meaning |
| --- | --- |
| `participant_id`, `trial_id` | Participant code and trial number. `original_trial_id` appears on the 13 trials that were renumbered to remove duplicate numbers and keeps the number first logged. |
| `display` | `2d` or `xr` (the 3D room) |
| `architecture`, `task_id`, `cache_id` | Workflow, feature task, and the cached output shown (`runtime/cache/<cache_id>.json`) |
| `decision`, `expected_decision`, `correct` | Participant's accept/reject, the correct decision from the hidden tests, and whether they matched |
| `decision_seconds` | Time from the start of the trial to the decision |
| `responses.trust`, `responses.confidence` | 1-7 ratings |
| `questionnaire.workload.*` | The six NASA-TLX ratings (0-100); `questionnaire_seconds` |
| `interactions` | Events with time from the start of the trial (`t`, seconds), `type` (`trial_start`, `view`, `scroll`, `click`, `choose`, `rate`, `grab`, `release`, `reset_layout`) and `target` (the section, such as `task`, `plan`, `before`, `after`, `review`, `decision`, sometimes with a scroll position or button label) |
| `timestamp` | When the decision was saved (UTC) |

`runtime/cache/` holds the 24 cached agent outputs shown to participants, including the
hidden-test results used to score each decision.

## Run the tests

```bash
python -m unittest discover -s baseline/tests -v      # calculator (4 visible tests)
python -m unittest discover -s tests -t .             # system tests (workflows, scoring, apps, hosting)
python -m src.backend.experiment.check_suites         # hidden test suites pass on reference solutions
```

## Known problems

- **New outputs replace the study's in sessions.** `generate` saves new outputs as
  `response_25` and up, so the 24 study outputs in `runtime/cache/` and `runtime/runs/` are
  never overwritten. Sessions, however, show the newest output for each task and workflow, so a
  new output generated into `runtime/` replaces the study's in later sessions. Generate with
  `--runtime runtime/sandbox` to avoid this, or delete the new `response_XX` files from
  `runtime/cache/` and `runtime/runs/`. The analysis scripts read the study outputs by name and
  are not affected.
- **GPT-4.1 outputs may not repeat exactly.** OpenAI's `seed` is best effort, so regenerating
  with `--provider openai` can give different code than the cached outputs used in the study.
- **The Quest cannot reach the laptop on some networks.** Campus Wi-Fi often blocks devices
  from talking to each other; use a phone hotspot for both, or the USB/adb route.
- **Certificate warning in the headset.** `serve --https` uses a certificate the laptop makes
  itself, so the browser warns once; choose Advanced, then Proceed.
- **2D app opens on port 8502, or decisions stop saving.** An old copy is still running. Find
  and stop it: `ps -eo pid,args | grep -E "streamlit|src.backend.main|cloudflared"` then
  `kill <pid>` (PowerShell: `netstat -ano | findstr ":8000 :8501"`, then `taskkill /PID <pid> /F`).
- **2D link blank or stuck on "Connecting" through a tunnel.** Start Streamlit with
  `--server.headless true --server.enableCORS false --server.enableXsrfProtection false`.
- **Tunnel links are temporary.** They change every time `host` or `cloudflared` starts and
  stop working when it stops or the computer sleeps. Anyone with a link can open it.
- **Headset vs. desktop 3D.** Only Quest controllers can grab panels; the thumbstick scrolls at
  most once every 0.15 s while a mouse wheel scrolls freely. The log does not record which device
  a participant used for the 3D part.
- **Section viewing is measured differently per display:** a tab click in 2D, and a panel held at
  the center of view for 0.4 s in 3D.

## Use of AI in the code

| Tool | Used for |
| --- | --- |
| GPT-4.1 (OpenAI) | The system under study: through the OpenAI API it generates the plans, code changes and reviews (`src/backend/agents/`, `src/backend/services/model.py`). It did not write the project's code. |
| Claude (Anthropic) | Coding assistant throughout development, under the authors' direction. It co-wrote the 3D WebXR room (`src/frontend/web/`), the hidden-test scoring (`src/backend/services/testing.py`, `test_runner.py`, `experiment/hidden_tests/`), the session manager and counterbalanced schedule (`src/backend/experiment/`), the metrics export, the remote participant package and hosting (`participant_export`, `merge`, `host.py`, `links.py`), and parts of the backend; gave step-by-step guidance for the Streamlit 2D app (`src/frontend/app_2d.py`); helped write the analysis scripts in `scripts/`; and helped with git tasks and this README. |

The authors reviewed and tested all AI-assisted code and are responsible for it. The paper's
Section 4.3 and Section 8 describe AI use in the research and the writing.
