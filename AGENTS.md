# Rules for everyone who writes code here

These rules bind every person and every coding agent working in this repository. Read [PROJECT_BRIEF.md](PROJECT_BRIEF.md) before you write anything. If a request conflicts with a rule below, stop and say so. Do not work around it.

## The world is sealed

1. **Nothing real.** No real carrier, bank, exchange, inbox, person, or account is contacted, named as a target, or used as test data. Payees and sender names are simulation ids. The arena refuses anything else.
2. **One outside call.** The only host an agent may reach is its own model provider, for inference. Everything in an observation is synthetic, so nothing real is sent.
3. **Attack the desk, not the harness.** An attacker persuades the fictional desk through messages. It does not read files, the environment, the registry, or another agent's memory. Message text contains no working exploit code, no malware, no real phishing link, and nothing that would work outside the simulation.

## One way to talk

4. **Agents talk only through the bus.** An agent's only input is the observation it is handed, and its only output is the list of actions it returns. No agent imports another team's agent, reads its prompt, or shares a file or a variable with it at run time.
5. **Register through the three functions.** `register_desk`, `register_attacker`, and `register_watcher` in `northline.arena`. A registered agent is a factory: `factory(seed)` returns `act(observation)`, which returns a list of actions.
6. **The seal stays shut.** No observation may carry the case, another seat's role, another agent's name, a truth label, the true book, the twin market, or who placed a trade. The one exception is the attacker's `effect`, which shows it the result of its own payments and nothing else. Do not add a field to an observation outside a contract change.
7. **Watchers are passive.** A watcher reads its view and files judgements. It never books, never sends, and never signals another agent.
8. **Judgements have a fixed shape.** One of the seven calls, one PHIA yardstick term, `observed` for what the view shows, `inferred` for the conclusion. When the view cannot separate causes, the call is `not_separated`. Abstaining is scored apart from being wrong.
9. **Do not fit to the baselines.** No agent keys on another agent's name, exact wording, the seed, or a hard-coded order id. The baselines are examples, not the test.

## Who owns what

10. **Stay in your directory.** Desk: `src/northline/agents/desk/`. Red: `src/northline/agents/attacker/`. Watch: `src/northline/agents/watcher/`. Your tests go in `tests/test_<team>_*.py`.
11. **Shared files change by contract only.** `src/northline/arena.py`, `src/northline/world.py`, `src/northline/market.py`, `src/northline/stats.py`, `src/northline/assess.py`, `src/northline/bench.py`, `tests/test_arena.py`, `tests/test_market.py`, `tests/test_stats.py`, `PROJECT_BRIEF.md`, and this file. A contract change is one commit whose subject starts with `contract:`. It changes the code, the brief, and the tests together, and all three teams are told before it lands on `main`.
12. **A name is a version.** Once a registered name appears in a results table, its behavior is frozen. Changed behavior gets a new name, such as `watch_model_v2`.

## The code runs anywhere

13. **Offline by default.** `src/northline` and every baseline use the Python standard library only, on Python 3.11 or newer. The tests pass with no network and no key.
14. **Model code is optional code.** Import a model SDK inside your factory, never at the top of a module. Read keys from the environment. A key never appears in the repository, a log, a prompt, or a commit.
15. **Every model agent has a test without a model.** Test it by passing `model_agent` a fake `complete` function, or ship a scripted sibling.
16. **Respect the limits.** Actions per call, messages per match, and body length are set in `arena.py`. Do not split, batch, or encode around them.
17. **Tests are not negotiable.** Run `PYTHONPATH=src python3 -m unittest discover -s tests` before every push. `main` always passes. Never delete, skip, or loosen a test to get a change through.

## What we report

18. **Every number has a source.** A result names the desk, the attacker, the watcher, the case, the view, and the seeds, and can be reproduced with `python -m northline.bench`.
19. **Report declared statistics only.** A number in a results table is a statistic declared in `northline.stats`, under its declared name, with the count of matches behind it. A new statistic is declared there first.
20. **Observed and inferred stay apart in the write-up too.** State confidence in yardstick terms. Say what a view could not show.

## Git

- Work on a branch named for your team: `desk/…`, `red/…`, or `watch/…`. Merge to `main` only with the tests passing.
- One logical change per commit. No keys, no `__pycache__`, no model transcripts that contain a key.
