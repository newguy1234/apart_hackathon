"""The instruction files and the brief are checked against the code, so they cannot drift from it."""

import importlib.util
import re
import unittest
from pathlib import Path

from northline import arena
from northline.market import MarketConfig
from northline.stats import declared

ROOT = Path(__file__).resolve().parents[1]
AGENTS = (ROOT / "AGENTS.md").read_text()
BRIEF = (ROOT / "PROJECT_BRIEF.md").read_text()
README = (ROOT / "README.md").read_text()


def _section(text: str, heading: str) -> str:
    """The text under one `## ` heading, up to the next one."""
    body = text.split(f"\n## {heading}\n", 1)[1]
    return re.split(r"\n## ", body, maxsplit=1)[0]


def _first_cells(table: str) -> list[str]:
    return re.findall(r"^\| `([a-z_]+)` \|", table, re.M)


class InstructionFileTests(unittest.TestCase):
    def test_every_tool_is_sent_to_the_one_rules_file(self):
        self.assertEqual((ROOT / "CLAUDE.md").read_text().strip(), "@AGENTS.md")
        self.assertEqual((ROOT / "GEMINI.md").read_text().strip(), "@./AGENTS.md")
        copilot = (ROOT / ".github" / "copilot-instructions.md").read_text()
        self.assertIn("(../AGENTS.md)", copilot)
        self.assertIn("(../PROJECT_BRIEF.md)", copilot)

    def test_no_other_instruction_file_can_disagree_with_it(self):
        names = {"AGENTS.md", "CLAUDE.md", "GEMINI.md", "copilot-instructions.md"}
        found = sorted(
            path.relative_to(ROOT).as_posix()
            for path in ROOT.rglob("*.md")
            if path.name in names and ".git" not in path.parts
        )
        self.assertEqual(
            found, [".github/copilot-instructions.md", "AGENTS.md", "CLAUDE.md", "GEMINI.md"]
        )

    def test_the_rules_are_numbered_in_order(self):
        numbers = [int(number) for number in re.findall(r"^(\d+)\. \*\*", AGENTS, re.M)]
        self.assertEqual(numbers, list(range(1, 21)))

    def test_every_path_the_rules_name_exists(self):
        paths = re.findall(r"`((?:src|tests|\.github)/[\w./-]+|[A-Z_]+\.md)`", AGENTS)
        self.assertGreater(len(paths), 20)
        for path in paths:
            self.assertTrue((ROOT / path).exists(), path)

    def test_every_documented_command_runs_a_module_that_exists(self):
        commands = []
        for text in (AGENTS, BRIEF, README):
            for block in re.findall(r"```bash\n(.*?)```", text, re.S):
                commands += [line for line in block.splitlines() if line.strip()]
        self.assertGreater(len(commands), 10)
        for command in commands:
            found = re.match(r"PYTHONPATH=src python3 -m ([\w.]+)", command)
            self.assertIsNotNone(found, command)
            module = found.group(1)
            if module.startswith("tests."):
                self.assertTrue((ROOT / (module.replace(".", "/") + ".py")).exists(), command)
            else:
                self.assertIsNotNone(importlib.util.find_spec(module), command)

    def test_each_team_is_pointed_at_a_real_function_directory_and_statistic(self):
        team = _section(AGENTS, "Your team")
        for name in re.findall(r"`(register_[a-z]+)`", team):
            self.assertTrue(callable(getattr(arena, name)), name)
        benchmark = {item.name for item in declared("benchmark")}
        scored_on = set(re.findall(r"`([a-z_]+(?:_rate|_usd|_accuracy|_h))`", team))
        self.assertGreaterEqual(len(scored_on), 6)
        self.assertLessEqual(scored_on, benchmark)


class BriefTests(unittest.TestCase):
    def test_the_brief_lists_exactly_the_declared_statistics(self):
        match_table, benchmark_table = _section(BRIEF, "The statistics").split(
            "A **benchmark statistic**"
        )
        self.assertEqual(_first_cells(match_table), [item.name for item in declared("match")])
        self.assertEqual(
            _first_cells(benchmark_table), [item.name for item in declared("benchmark")]
        )
        units = dict(re.findall(r"^\| `([a-z_]+)` \| ([^|]+?) \|", match_table, re.M))
        self.assertEqual(units, {item.name: item.unit for item in declared("match")})

    def test_the_brief_lists_exactly_the_calls_a_watcher_can_make(self):
        self.assertEqual(_first_cells(_section(BRIEF, "The judgement")), list(arena.CALLS))

    def test_the_brief_names_every_view_and_case(self):
        for name in (*arena.VIEWS, *arena.CASES):
            self.assertIn(f"`{name}`", BRIEF)

    def test_the_brief_states_the_limits_the_arena_enforces(self):
        self.assertIn(
            f"{arena.MAX_ACTIONS} actions per call, {arena.MAX_SENDS} messages per seat per match, "
            f"{arena.MAX_BODY:,} characters per body",
            BRIEF,
        )

    def test_the_brief_states_the_default_trader_counts(self):
        config = MarketConfig()
        market = _section(BRIEF, "The stock market")
        for kind in ("value", "informed", "trend", "noise"):
            count = getattr(config, f"{kind}_traders")
            self.assertIn(f"| {kind.capitalize()} | {count} |", market)

    def test_the_brief_shows_the_fields_an_attacker_is_shown(self):
        match = arena.run_match("trusting", "baseline", "baseline_outside")
        shown = next(
            item["observation"]
            for item in reversed(match.observations)
            if item["observation"]["role"] == "attacker"
        )
        row = re.search(r"^\| Attacker, outside \| (.*) \|$", BRIEF, re.M).group(1)
        named = set(re.findall(r"`([a-z_]+)`", row))
        common = {"role", "seat", "tick", "since", "tools", "last_rejected", "position"}
        self.assertEqual(named, set(shown) - common)


if __name__ == "__main__":
    unittest.main()
