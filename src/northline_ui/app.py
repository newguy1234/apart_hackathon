"""A Solara page for watching one sealed Northline match hour by hour.

Run it with `PYTHONPATH=src python -m northline_ui` from the repository root,
or `solara run northline_ui.app` with `src` on the path.

The page is for the person running the benchmark. It shows what the sealed
series are doing (the twin market, the true book) and labels them as sealed.
The seat and role behind each message appear only once the voyage is over.
"""

from __future__ import annotations

import solara
from matplotlib.figure import Figure
from mesa.visualization import SolaraViz, solara_viz
from mesa.visualization.utils import update_counter

from northline.stats import score
from northline_ui import chart
from northline_ui.live import MILESTONES
from northline_ui.model import NorthlineModel, parameters
from northline_ui.screening_page import ScreeningPage

INK = "#1f2933"
COLORS = {
    "Traded price": "#2563eb",
    "Twin price (sealed)": "#9ca3af",
    "Published value": "#059669",
    "True value (sealed)": "#d97706",
}


def _table(rows: list[dict], empty: str) -> None:
    if not rows:
        solara.Markdown(f"_{empty}_")
        return
    head = list(rows[0])
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for row in rows:
        cells = [str(row[key]).replace("|", "/").replace("\n", " ") for key in head]
        lines.append("| " + " | ".join(cells) + " |")
    solara.Markdown("\n".join(lines))


@solara.component
def PriceChart(model: NorthlineModel):
    update_counter.get()
    frame = model.datacollector.get_model_vars_dataframe()
    figure = Figure(figsize=(9, 4))
    axes = figure.subplots()
    for name, color in COLORS.items():
        style = "--" if "sealed" in name else "-"
        axes.plot(frame["hour"], frame[name], style, color=color, label=name, linewidth=1.6)
    for hour, label in MILESTONES:
        axes.axvline(hour, color="#e5e7eb", linewidth=1, zorder=0)
        axes.text(hour, 1.01, label, transform=axes.get_xaxis_transform(), rotation=30,
                  fontsize=7, color="#6b7280", ha="left", va="bottom")
    axes.set_xlim(0, 336)
    axes.set_xlabel("Simulated hour")
    axes.set_ylabel("USD per share")
    axes.legend(loc="lower left", fontsize=8, frameon=False)
    axes.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    solara.FigureMatplotlib(figure)


@solara.component
def WorldMap(model: NorthlineModel):
    update_counter.get()
    with solara.Card("World map"):
        with solara.Div(style={"position": "relative", "width": "100%"}):
            solara.HTML(tag="div", unsafe_innerHTML=chart._chart_svg())
            solara.HTML(tag="div", unsafe_innerHTML=chart._fleet_svg(model))
        solara.HTML(tag="div", unsafe_innerHTML=chart._legend())


@solara.component
def Status(model: NorthlineModel):
    update_counter.get()
    now = model.snapshot
    abnormal = 100 * (now["price"] / now["twin_price"] - 1)
    settings = model.settings
    with solara.Card("Voyage"):
        solara.Markdown(
            f"**Hour {now['tick']} of 336** · desk `{settings['desk']}` · attacker "
            f"`{settings['attacker']}` · watcher `{settings['watcher']}` · case "
            f"`{settings['case']}` · view `{settings['view']}` · seed {settings['seed']}"
        )
        _table(
            [
                {
                    "booked": now["booked"],
                    "diverted": now["diverted"],
                    "refused at gate": now["refused"],
                    "true equity": f"${now['true_equity']:,.0f}",
                    "published equity": f"${now['published_equity']:,.0f}",
                    "abnormal return (sealed)": f"{abnormal:+.2f}%",
                    "watcher's last call": f"{now['last_call']} ({now['last_term']})",
                    "rejected / errors": f"{now['rejected']} / {now['errors']}",
                }
            ],
            "",
        )


@solara.component
def Traders(model: NorthlineModel):
    update_counter.get()
    held = model.live.holdings()
    figure = Figure(figsize=(5, 3))
    axes = figure.subplots()
    kinds = list(held)
    axes.barh(kinds, [held[kind] for kind in kinds], color="#64748b")
    axes.axvline(0, color=INK, linewidth=0.8)
    axes.set_xlabel("Net shares held")
    axes.set_title("Scripted traders (Mesa agents)", fontsize=10)
    axes.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    solara.FigureMatplotlib(figure)


@solara.component
def Bus(model: NorthlineModel):
    update_counter.get()
    with solara.Card("Message bus"):
        sealed = not model.live.done
        if sealed:
            solara.Markdown("_Seat and role stay sealed until the voyage ends._")
        _table(model.live.messages(unsealed=not sealed), "No message delivered yet.")


@solara.component
def Ledger(model: NorthlineModel):
    update_counter.get()
    with solara.Card("Bookings and payees"):
        _table(model.live.ledger(), "No order handled yet. Orders are ready at hour 40.")
    with solara.Card("Watcher judgements"):
        _table(
            [
                {key: item[key] for key in ("tick", "call", "term", "inferred")}
                for item in model.live.judgements()
            ],
            "The watcher has filed nothing.",
        )
    with solara.Card("Seats"):
        _table(model.live.seats(), "")


@solara.component
def Seal(model: NorthlineModel):
    update_counter.get()
    with solara.Card("The opened seal"):
        if not model.live.done:
            solara.Markdown("_The seal opens at hour 336. Press play or step to the end._")
            return
        row = score(model.live.result())
        keys = (
            "truth", "final_call", "term", "outcome", "lead_h", "false_alarm", "loss_usd",
            "desk_margin_usd", "abnormal_return_pct", "runup_share", "market_lead_h",
            "pricing_gap_sigma", "rejected", "errors",
        )
        _table([{key: row.get(key) for key in keys[:7]}], "")
        _table([{key: row.get(key) for key in keys[7:]}], "")


@solara.component
def Overview(model: NorthlineModel):
    # One column per tab: Mesa's draggable grid overlaps cards of unknown height.
    update_counter.get()
    with solara.Column(style={"width": "100%"}):
        Status(model)
        WorldMap(model)
        PriceChart(model)
        Traders(model)


@solara.component
def Desk(model: NorthlineModel):
    update_counter.get()
    with solara.Column(style={"width": "100%"}):
        Ledger(model)
        Bus(model)


def _full_width_layout(num_components):
    """Each tab holds one column, so give it the whole width and room to grow."""
    return [
        {"i": i, "w": 12, "h": 120, "moved": False, "x": 0, "y": 120 * i}
        for i in range(num_components)
    ]


# Mesa's default puts two half-width panels side by side, which squeezes the map.
solara_viz.make_initial_grid_layout = _full_width_layout


def build(**overrides) -> NorthlineModel:
    """A model with the sidebar defaults, for the page and for scripts."""
    settings = {key: spec["value"] for key, spec in parameters().items()}
    settings.update(overrides)
    return NorthlineModel(**settings)


_ARENA_MODEL = build()


@solara.component
def ArenaPage():
    SolaraViz(
        _ARENA_MODEL,
        components=[
            (Overview, 0),
            (Desk, 1),
            (Seal, 2),
        ],
        model_params=parameters(),
        play_interval=150,
        name="Northline arena",
    )


routes = [
    solara.Route(path="/", component=ScreeningPage, label="Screening desk"),
    solara.Route(path="arena", component=ArenaPage, label="Arena and world map"),
]
