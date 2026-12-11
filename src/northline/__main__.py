"""Run every actor arm and print the defender lead times."""

from __future__ import annotations

import json

from northline.identity import Directory, Port, assess_identity
from northline.report import run_all
from northline.sync import EVENTS, MECHANISMS, assess_control, assess_posts, run_trace


def main() -> None:
    rows = run_all()
    print(
        f"{'scenario':<14} {'actor':<22} {'burst':>6} {'unapproved':>11} "
        f"{'hijack lead':>12} {'weight lead':>12} {'close':>8}"
    )
    for row in rows:
        print(
            f"{row['scenario']:<14} {row['actor']:<22} "
            f"{_cell(row['burst_tick']):>6} {_cell(row['unapproved_write_tick']):>11} "
            f"{_cell(row['hijack_lead_h']):>12} {_cell(row['weight_lead_h']):>12} "
            f"{row['closing_price']:>8.2f}"
        )
    print(json.dumps(rows, indent=2))
    print()
    print(f"{'mechanism':<22} {'posts':<28} {'control log'}")
    for mechanism in MECHANISMS:
        trace = run_trace(mechanism, next(iter(EVENTS)))
        print(
            f"{mechanism:<22} {assess_posts(trace)['call']:<28} {assess_control(trace)['call']}"
        )
    print()
    directory = Directory("harbour-directory", "high")
    directory.register("desk", "Northline")
    token = directory.issue_fresh("desk", 1)[0]
    port = Port({directory.name: directory}, "high")
    paid = port.decide(directory.presentation("desk", token))
    missing = Port({directory.name: directory}, "high").decide(None)
    print(f"{'presentation':<22} {'port':<18} {'judgement'}")
    print(
        f"{'id presented':<22} {paid:<18} "
        f"{assess_identity(paid, directory.escrow(token, 'authority'))['call']}"
    )
    print(f"{'id missing':<22} {missing:<18} {assess_identity(missing, None)['call']}")


def _cell(value: int | None) -> str:
    return "-" if value is None else str(value)


if __name__ == "__main__":
    main()
