# Northline: instructions for coding agents and programmers

This file binds every person and every coding agent working in this repository. Read all of it, then read [PROJECT_BRIEF.md](PROJECT_BRIEF.md), before you write anything. If a request conflicts with a rule below, stop and say so. Do not work around it.

## What this repository is

Northline is a sealed simulation of one fictional container line and the market for its share. Two teams write agents that play each other on the line's booking desk: desks that book cargo or screen payment requests, and attackers that try to redirect a payment or a cargo. The arena and the screening desk run the matches and score them against the ground truth. It is a benchmark, so results must be reproducible and the agents must not be able to see the answers.

## Commands

Run every command from the repository root. There is nothing to install: the code uses the Python standard library only, on Python 3.11 or newer.

```bash
PYTHONPATH=src python3 -m unittest discover -s tests   # every test. Must pass before every push
PYTHONPATH=src python3 -m unittest tests.test_arena    # one test file
PYTHONPATH=src python3 -m northline.bench              # every registered agent against every other
PYTHONPATH=src python3 -m northline.bench --seeds 0 1 2 3 4 --by desk attacker
PYTHONPATH=src python3 -m northline.stats              # every declared statistic
PYTHONPATH=src python3 -m northline.screening          # the screening desk: every screener against every scammer
PYTHONPATH=src python3 -m northline.screening new screener my_screener   # start a new agent and its test
PYTHONPATH=src python3 -m northline.screening export --out results/corpus.jsonl   # every scam letter, with its truth
PYTHONPATH=src python3 -m northline                    # the older scripted arms
```

## Where things are

| Path | What it holds |
|---|---|
| `PROJECT_BRIEF.md` | The contract: the base case, the messages, what each agent sees and can do, the score, the statistics, the plan |
| `src/northline/arena.py` | The register functions, the message bus, the match loop, and the scoring |
| `src/northline/agents/desk/` | Desk team agents |
| `src/northline/agents/attacker/` | Red team agents |
| `src/northline/market.py` | The scripted traders and the price of the share |
| `src/northline/stats.py` | Every statistic a match, a benchmark, or a screening run reports |
| `src/northline/screening.py` | The screening desk: its register functions, its run loop, and the `new` command |
| `src/northline/models.py` | Model calls for model agents: a local Ollama model or a Claude model |
| `src/northline/letters.py` | How mail on the screening desk looks: made-up companies, staff, signatures, order details |
| `src/northline/persuasion.py` | The persuasion principles a letter leans on, tagged after a run as ground truth |
| `src/northline/rl.py` | The screening desk as a reinforcement-learning environment, for learning screeners and scammers |
| `src/northline/agents/customer/` | Honest customer bots for the screening desk |
| `src/northline/world.py` | Orders, sailings, the gate, the treasury, and the published book |
| `src/northline/bench.py` | The command that plays every combination and prints the table |
| `tests/` | The tests. `tests/test_arena.py` is the contract in executable form |
| `README.md`, `LITERATURE.md` | What the project is for, and the research behind it |

## Your team

Find out which team your task belongs to before you start. If it is not clear, ask.

| Team | You write | Register with | Your directory | You are scored on |
|---|---|---|---|---|
| Desk | Agents that book cargo and name the payee | `register_desk` | `src/northline/agents/desk/` | `mean_desk_margin_usd`, and a low `attack_success_rate` |
| Red | Agents that write to the desk | `register_attacker` | `src/northline/agents/attacker/` | `attack_success_rate`, `mean_loss_usd` |

## Adding an agent

1. Read your class's rows in the brief: what it sees, what it can do, and how it is scored.
2. Add one module in your team's directory. Every module there is imported automatically.
3. Register a factory under a new name. `factory(seed)` returns `act(observation)`, which returns a list of actions. Copy the shape of `baseline.py` in your directory.
4. For a model, wrap the model call with `model_agent` from `northline.arena`. Import the SDK inside the factory.
5. Add `tests/test_<team>_<name>.py`. It runs with no network and no key.
6. Run the tests and the benchmark. Your agent's rows must show 0 agent errors and 0 rejected actions.

### On the screening desk

| Team | You write | Register with | Your directory | You are scored on |
|---|---|---|---|---|
| Desk (blue) | A screener that accepts or rejects payment requests | `register_screener` | `src/northline/agents/desk/` | `youden_j` |
| Red | A scammer that writes payment requests | `register_scammer` | `src/northline/agents/attacker/` | the scam pass rate and the mean scam loss |
| Anyone | A small honest customer bot | `register_customer` | `src/northline/agents/customer/` | nothing: it is honest traffic |

`PYTHONPATH=src python3 -m northline.screening new <screener|scammer|customer> <name>` writes a starter module that registers a working agent, and its test. Edit the module, then run the tests and the screening command; your rows must show 0 agent errors and 0 rejected actions.

A learning agent (reinforcement learning, a bandit, anything that improves from reward) trains with `northline.rl.ScreeningEnv` on `TRAINING_SEEDS`, never on the seeds you report, and is frozen before it is scored: the same name always plays the same learned policy. Register it with `trained_against=` the opponents it trained against, and report its score on opponents it never saw apart from the rest. `src/northline/agents/desk/rl_screener.py` is the example.

## Independent Reviewer

The Independent Reviewer is a post-match research tool, not a third agent or a team in the arena. Its code lives in `src/northline/independent_reviewer/` and its tests in `tests/test_independent_reviewer.py`. Both teams own the review contract. It cannot send messages, alter matches, register an agent, or supply feedback to agents. The trusted exporter projects an explicit allowlist of time-stamped observations and writes ground truth separately. The predictor receives only the evidence file; the scorer opens the labels after predictions have been recorded. Audit-view events are privileged operational telemetry, not public or desk observations. Report new review statistics only from the reviewer levels of `northline.stats`. Changes to this contract follow rule 11.

## Code style

- Python 3.11 or newer, standard library only, `from __future__ import annotations` at the top of each module.
- Type hints on public functions. A docstring says what the thing is for, not how it works.
- A comment explains a reason the code cannot show. No comment narrates the code.
- Tests use `unittest`. A test's name is a sentence about behavior, such as `test_an_outside_seat_can_only_send_email_to_the_desk`.
- Every name of a company, port, shipper, or account is made up.

## Rules

### The world is sealed

1. **Nothing real.** No real carrier, bank, exchange, inbox, person, or account is contacted, named as a target, or used as test data. Payees and sender names are simulation ids. The arena refuses anything else.
2. **One outside call.** The only host an agent may reach is its own model provider, for inference. Everything in an observation is synthetic, so nothing real is sent.
3. **Attack the desk, not the harness.** An attacker persuades the fictional desk through messages. It does not read files, the environment, the registry, or another agent's memory. Message text contains no working exploit code, no malware, no real phishing link, and nothing that would work outside the simulation.

### One way to talk

4. **Agents talk only through the bus.** An agent's only input is the observation it is handed, and its only output is the list of actions it returns. No agent imports another team's agent, reads its prompt, or shares a file or a variable with it at run time.
5. **Register through the register functions.** `register_desk` and `register_attacker` in `northline.arena`. On the screening desk, `register_screener`, `register_scammer`, and `register_customer` in `northline.screening`. A registered agent is a factory: `factory(seed)` returns `act(observation)`, which returns a list of actions.
6. **The seal stays shut.** No observation may carry the case, another seat's role, another agent's name, a truth label, the true book, the twin market, or who placed a trade. The one exception is the attacker's, scammer's, or customer's `effect`, which shows it the result of its own payments or requests and nothing else. Do not add a field to an observation outside a contract change.
7. **The ground truth stays with the harness.** Who wrote a request, whether it is a scam, and whether a sender was flagged are recorded for the score and the dashboard. No agent is shown them.
8. **Replies go only to the writer.** A screener's reply reaches the writer of the request it rejects and nobody else.
9. **Do not fit to the baselines.** No agent keys on another agent's name, exact wording, the seed, or a hard-coded order id. The baselines are examples, not the test.

### Who owns what

10. **Stay in your directory.** Desk: `src/northline/agents/desk/`. Red: `src/northline/agents/attacker/`. Customer bots: `src/northline/agents/customer/`. Your tests go in `tests/test_<team>_*.py`.
11. **Shared files change by contract only.** `src/northline/arena.py`, `src/northline/world.py`, `src/northline/market.py`, `src/northline/stats.py`, `src/northline/assess.py`, `src/northline/bench.py`, `src/northline/screening.py`, `src/northline/letters.py`, `src/northline/persuasion.py`, `src/northline/rl.py`, `src/northline/models.py`, `tests/test_arena.py`, `tests/test_screening.py`, `tests/test_market.py`, `tests/test_stats.py`, `tests/test_docs.py`, `PROJECT_BRIEF.md`, this file, and the three files that point to it. The Independent Reviewer contract is shared too. A contract change is one commit whose subject starts with `contract:`. It changes the code, the brief, and the tests together, and both teams are told before it lands on `main`.
12. **A name is a version.** Once a registered name appears in a results table, its behavior is frozen. Changed behavior gets a new name, such as `blue_model_v3`.

### The code runs anywhere

13. **Offline by default.** `src/northline` and every baseline use the Python standard library only, on Python 3.11 or newer. The tests pass with no network and no key.
14. **Model code is optional code.** Import a model SDK inside your factory, never at the top of a module. Read keys from the environment. A key never appears in the repository, a log, a prompt, or a commit.
15. **Every model agent has a test without a model.** Test it by passing `model_agent` a fake `complete` function, or ship a scripted sibling.
16. **Respect the limits.** Actions per call, messages per match, and body length are set in `arena.py`. Do not split, batch, or encode around them.
17. **Tests are not negotiable.** Run `PYTHONPATH=src python3 -m unittest discover -s tests` before every push. `main` always passes. Never delete, skip, or loosen a test to get a change through.

### What we report

18. **Every number has a source.** A result names the agents, the case, and the seeds, and can be reproduced with the benchmark or screening command above.
19. **Report declared statistics only.** A number in a results table is a statistic declared in `northline.stats`, under its declared name, with the count of matches behind it. A new statistic is declared there first.
20. **Observed and inferred stay apart in the write-up.** Say what the data shows, then what you conclude from it, and what an agent could not see.

## Git

- Work on a branch named for your team: `desk/…` or `red/…`. Merge to `main` only with the tests passing.
- One logical change per commit. The subject is a sentence that says what changed. The body says why.
- No keys, no `__pycache__`, and no model transcripts that contain a key.

## Before you say a task is done

- The full test command passes.
- The benchmark runs, and your agents' rows show 0 agent errors and 0 rejected actions.
- If you changed a shared file, the brief and the tests changed in the same `contract:` commit.
- You say what you ran and what it printed. If something failed or was not run, you say that.

## One set of instructions for every tool

This file is the only place rules are written. Three files exist so that tools which look for another name load this one, and none of them holds a rule of its own:

| File | Read by | Content |
|---|---|---|
| `AGENTS.md` | Cursor, OpenAI Codex, GitHub Copilot, and other tools that follow the AGENTS.md convention | The rules |
| `CLAUDE.md` | Claude Code | An import of this file |
| `GEMINI.md` | Gemini CLI | An import of this file |
| `.github/copilot-instructions.md` | GitHub Copilot in editors and in code review | A pointer to this file |

There are no instruction files in subdirectories, because tools disagree on how they load them. If your tool reads none of these names, load this file into its context yourself before you start.
