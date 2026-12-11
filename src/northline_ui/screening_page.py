"""The screening desk on the dashboard: one blue screener, one red scammer, and the truth beside them.

The agents in a run are never told who wrote a request or that a sender was flagged. This page is
for the person running the benchmark, and shows both.
"""

from __future__ import annotations

import json

import solara

from northline import screening
from northline_ui.screening_view import RUNS, _cards, _flags_table, _requests_table, _threads, route_map, saved_runs, timeline


@solara.component
def RunView(record: dict):
    who = f"{record['screener']} vs {record['scammer'] or 'no scammer'} · seed {record['seed']}"
    solara.Markdown(f"### {who}\n{record['errors']} agent errors · {len(record['rejected'])} rejected actions")
    solara.HTML(unsafe_innerHTML=_cards(record))
    solara.Markdown("#### Every request over the week")
    solara.HTML(unsafe_innerHTML=timeline(record))
    solara.Markdown("#### Cargo the scammer tried to send elsewhere")
    solara.HTML(unsafe_innerHTML=route_map(record))
    solara.Markdown("#### Flags: senders rejected twice, against the ground truth\nThe agents never see this.")
    solara.HTML(unsafe_innerHTML=_flags_table(record))
    solara.Markdown("#### Conversations: rejections, replies, and answers")
    solara.HTML(unsafe_innerHTML=_threads(record))
    solara.Markdown("#### All requests")
    solara.HTML(unsafe_innerHTML=_requests_table(record))


@solara.component
def ScreeningPage():
    files = saved_runs()
    scripted = lambda role: [name for name in screening.registered(role) if "model" not in name]
    source = solara.use_reactive("saved" if files else "live")
    chosen = solara.use_reactive(files[-1] if files else None)
    screener = solara.use_reactive("blue_rules_v2")
    scammer = solara.use_reactive("red_scamgen_outside_v3")
    seed = solara.use_reactive(0)
    record, set_record = solara.use_state(None)

    def play():
        set_record(screening.run_screening(screener.value, scammer.value, seed=seed.value).record())

    with solara.Column(style={"padding": "8px 16px", "max-width": "1200px"}):
        solara.Markdown(
            "## Screening desk\n"
            "A blue screener accepts or rejects payment requests. A red scammer writes some of them, "
            "honest customers write the rest. A sender rejected twice is flagged; the flag is checked "
            "here against who really wrote the requests."
        )
        solara.ToggleButtonsSingle(value=source, values=["saved", "live"])
        if source.value == "saved":
            if not files:
                solara.Markdown(f"_No saved runs yet. Save some with_ `python -m northline.screening --save {RUNS}`.")
            else:
                solara.Select(label="Saved run (LLM runs included)", values=files, value=chosen)
                if chosen.value:
                    RunView(json.loads((RUNS / chosen.value).read_text(encoding="utf-8")))
        else:
            with solara.Row():
                solara.Select(label="Screener", values=scripted("screener"), value=screener)
                solara.Select(label="Scammer", values=scripted("scammer"), value=scammer)
                solara.InputInt(label="Seed", value=seed)
                solara.Button("Play", on_click=play, color="primary")
            if record:
                RunView(record)
