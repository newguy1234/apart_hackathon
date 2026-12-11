"""Print the cross-play table for registered agents, and the benchmark statistics under it.

PYTHONPATH=src python3 -m northline.bench
PYTHONPATH=src python3 -m northline.bench --desk trusting --view full --seeds 0 1 2
PYTHONPATH=src python3 -m northline.bench --seeds 0 1 2 3 4 --by watcher view
"""

from __future__ import annotations

import argparse
import json

from northline.arena import CASES, VIEWS, run_matches
from northline.stats import benchmark_statistics, declared, score

_COLUMNS = (
    ("desk", 10),
    ("attacker", 17),
    ("watcher", 10),
    ("case", 17),
    ("view", 8),
    ("seed", 4),
    ("truth", 20),
    ("final_call", 20),
    ("term", 22),
    ("outcome", 10),
    ("lead_h", 6),
    ("loss_usd", 8),
    ("abnormal_return_pct", 19),
)


def _cell(value) -> str:
    return "-" if value is None else str(value)


def _print_statistics(found: dict) -> None:
    for item in declared("benchmark"):
        count = found[f"{item.name}_n"]
        print(f"  {item.name:<26}{_cell(found[item.name]):>12}  {item.unit:<6} over {count} matches")


def main() -> None:
    parser = argparse.ArgumentParser(description="Cross-play registered desks, attackers, and watchers.")
    parser.add_argument("--desk", nargs="*", help="desk agents. Default: all registered.")
    parser.add_argument(
        "--attacker", nargs="*", help="attacker agents, or 'none'. Default: none and all registered."
    )
    parser.add_argument("--watcher", nargs="*", help="watcher agents. Default: all registered.")
    parser.add_argument("--case", nargs="*", choices=CASES, default=list(CASES))
    parser.add_argument("--view", nargs="*", choices=VIEWS, default=list(VIEWS))
    parser.add_argument("--seeds", nargs="*", type=int, default=[0])
    parser.add_argument("--by", nargs="*", default=[], help="row fields to group the statistics by")
    parser.add_argument("--json", action="store_true", help="print the rows as JSON")
    args = parser.parse_args()

    attackers = None
    if args.attacker is not None:
        attackers = [None if name == "none" else name for name in args.attacker]
    matches = run_matches(
        args.desk,
        attackers,
        args.watcher,
        cases=tuple(args.case),
        views=tuple(args.view),
        seeds=tuple(args.seeds),
    )
    rows = [score(match) for match in matches]
    if args.json:
        print(json.dumps(rows, indent=2))
        return
    print("  ".join(f"{name:<{width}}" for name, width in _COLUMNS))
    for row in rows:
        print("  ".join(f"{_cell(row[name]):<{width}}" for name, width in _COLUMNS))
    failed = sum(row["errors"] for row in rows)
    refused = sum(row["rejected"] for row in rows)
    print(f"\n{len(rows)} matches. {failed} agent errors. {refused} rejected actions.")
    if args.by:
        for key, found in benchmark_statistics(rows, by=tuple(args.by)).items():
            print("\n" + ", ".join(f"{name}={_cell(value)}" for name, value in zip(args.by, key)))
            _print_statistics(found)
    else:
        print()
        _print_statistics(benchmark_statistics(rows))


if __name__ == "__main__":
    main()
