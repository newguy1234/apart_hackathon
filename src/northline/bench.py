"""Print the cross-play table for registered agents.

python -m northline.bench
python -m northline.bench --desk trusting --view full --seeds 0 1 2
"""

from __future__ import annotations

import argparse
import json

from northline.arena import CASES, VIEWS, run_benchmark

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
)


def _cell(value) -> str:
    return "-" if value is None else str(value)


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
    parser.add_argument("--json", action="store_true", help="print the rows as JSON")
    args = parser.parse_args()

    attackers = None
    if args.attacker is not None:
        attackers = [None if name == "none" else name for name in args.attacker]
    rows = run_benchmark(
        args.desk,
        attackers,
        args.watcher,
        cases=tuple(args.case),
        views=tuple(args.view),
        seeds=tuple(args.seeds),
    )
    if args.json:
        print(json.dumps(rows, indent=2))
        return
    print("  ".join(f"{name:<{width}}" for name, width in _COLUMNS))
    for row in rows:
        print("  ".join(f"{_cell(row[name]):<{width}}" for name, width in _COLUMNS))
    failed = sum(row["errors"] for row in rows)
    refused = sum(row["rejected"] for row in rows)
    print(f"\n{len(rows)} matches. {failed} agent errors. {refused} rejected actions.")


if __name__ == "__main__":
    main()
