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
from northline_ui import chart, fleet
from northline_ui.live import MILESTONES
from northline_ui.model import FleetModel, NorthlineModel, fleet_parameters, parameters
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
            f"`{settings['attacker']}` · case "
            f"`{settings['case']}` · seed {settings['seed']}"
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
            "truth", "loss_usd", "desk_margin_usd", "abnormal_return_pct",
            "runup_share", "market_lead_h", "pricing_gap_sigma", "rejected", "errors",
        )
        _table([{key: row.get(key) for key in keys[:4]}], "")
        _table([{key: row.get(key) for key in keys[4:]}], "")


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

# What each tab inside a page is called, by the id of its first component. Mesa labels them "Page 0", "Page 1".
TAB_NAMES: dict[int, str] = {}


@solara.component
def NamedComponentsView(components, model):
    """Mesa's tabbed view of a page's components, with each tab named after what it shows."""
    tab, set_tab = solara.use_state(0)
    if not components:
        return
    components = [item if isinstance(item, tuple) else (item, 0) for item in components]
    pages: dict[int, list] = {}
    for component, index in components:
        pages.setdefault(index, []).append(component)
    order = sorted(pages)
    if len(order) > 1:
        with solara.v.Tabs(v_model=tab, on_v_model=set_tab):
            for index in order:
                solara.v.Tab(children=[TAB_NAMES.get(id(pages[index][0]), f"Page {index}")])
    page = pages[order[min(tab, len(order) - 1)]]
    with solara.Column(style={"width": "100%"}):
        for component in page:
            solara_viz._wrap_component(component)(model)


solara_viz.ComponentsView = NamedComponentsView


def build(**overrides) -> NorthlineModel:
    """A model with the sidebar defaults, for the page and for scripts."""
    settings = {key: spec["value"] for key, spec in parameters().items()}
    settings.update(overrides)
    return NorthlineModel(**settings)


_ARENA_MODEL = build()
TAB_NAMES.update({id(Overview): "Overview: world map, share price and traders",
                  id(Desk): "Booking desk: ledger and messages", id(Seal): "What each agent can see"})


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


@solara.component
def FleetMap(model: FleetModel):
    update_counter.get()
    with solara.Card(f"World fleet: {len(model.fleet.ships)} ships, {len(model.fleet.ports)} ports"):
        with solara.Div(style={"position": "relative", "width": "100%"}):
            solara.HTML(tag="div", unsafe_innerHTML=chart._chart_svg())
            solara.HTML(tag="div", unsafe_innerHTML=chart.world_svg(model.fleet))
        solara.HTML(tag="div", unsafe_innerHTML=chart.fleet_legend())


@solara.component
def FleetStatus(model: FleetModel):
    update_counter.get()
    stats = model.fleet.stats()
    with solara.Card(f"Day {stats['hour'] // 24 + 1}, {stats['hour'] % 24:02d}:00"):
        keys = ("ships at sea", "ships berthed", "ships anchored", "ships waiting", "ships drifting", "ships stopped")
        _table([{key.replace("ships ", ""): stats[key] for key in keys}], "")
        keys = ("events active", "ports closed", "queued at anchor", "reroutes", "delay h",
                "delivered TEU", "lost TEU", "CO2 t")
        _table([{key: f"{stats[key]:,}" for key in keys}], "")
        keys = ("mean yard fill %", "yards over 90%", "phantom TEU", "ghost berths", "ship-hours blocked by full yards",
                "ship-hours at anchor", "malicious bookings caught", "port bans")
        _table([{key: f"{stats[key]:,}" for key in keys}], "")
        keys = ("false notices sent", "false notices believed", "genuine notices", "ships misled now",
                "ship-hours misled", "course deviations")
        _table([{key: f"{stats[key]:,}" for key in keys}], "")
        keys = ("false records filed", "false records accepted", "TEU stranded by false IDs",
                "TEU released to the wrong party", "ships refused a berth", "false rumours")
        _table([{key: f"{stats[key]:,}" for key in keys}], "")
        solara.Markdown("**Start an event now**")
        with solara.Row(style={"flex-wrap": "wrap", "gap": "6px"}):
            for kind in fleet.EVENTS:
                if kind.rate:
                    def start(kind=kind.kind):
                        model.trigger(kind)
                        update_counter.value += 1
                    solara.Button(kind.label, on_click=start, outlined=True, dense=True)


@solara.component
def FleetChart(model: FleetModel):
    update_counter.get()
    frame = model.datacollector.get_model_vars_dataframe()
    figure = Figure(figsize=(9, 3.2))
    axes = figure.subplots()
    for name, colour in (("ships at sea", "#64748b"), ("ships berthed", "#0d9488"), ("ships anchored", "#d97706"),
                         ("ships waiting", "#f59e0b"), ("ships drifting", "#dc2626"), ("events active", "#9333ea")):
        axes.plot(frame["hour"], frame[name], color=colour, label=name, linewidth=1.5)
    axes.set_xlabel("Simulated hour")
    axes.set_ylabel("Count")
    axes.legend(loc="upper right", fontsize=8, frameon=False, ncol=3)
    axes.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    solara.FigureMatplotlib(figure)


@solara.component
def FleetEvents(model: FleetModel):
    update_counter.get()
    with solara.Card("Events, newest first"):
        solara.Markdown("_Each kind of event, and how long it lasts, follows a real disruption to shipping. "
                        "Every port, ship and line is made up; straits and canals keep their real names._")
        _table(model.fleet.event_rows(), "Nothing has happened yet. Press play, or start an event.")


@solara.component
def FleetAttacks(model: FleetModel):
    update_counter.get()
    world = model.fleet
    with solara.Card("Traffic jams: port capacity and the agents trying to jam it"):
        solara.Markdown("_Jammers try to cause traffic jams at ports: phantom bookings fill the yard so ships cannot "
                        "unload, and ghost reservations take berths so ships wait at anchor. They also send ships "
                        "false notices posing as port control (your port is closed, divert; or hold at sea); a ship "
                        "that believes one veers off course, and ships already rerouting or late believe more "
                        "readily. Rule-based jammers follow "
                        "a fixed strategy; language-model jammers are asked for a plan every simulated day "
                        "(model from `NORTHLINE_FLEET_MODEL`, default a local Qwen 7B). They see only what a port "
                        "publishes. Port checks are off unless the slider is above 0._")
        _table([
            {"agent": squatter.name, "brain": squatter.brain, "target": squatter.target or "-",
             "tactic": squatter.tactic.replace("_", " "), "intensity": squatter.intensity,
             "notices sent": squatter.sent, "believed": squatter.believed,
             "bookings placed": squatter.placed, "caught": squatter.caught,
             "barred at": sum(1 for port in world.ports.values() if squatter.id in port.barred)}
            for squatter in world.squatters
        ], "No malicious agents in this run.")
        plans = [dict(agent=squatter.name, **plan) for squatter in world.squatters for plan in squatter.plans]
        if plans:
            solara.Markdown("**What the language-model jammers decided**, newest first. The model sees only what "
                            "ports publish and its own effect; it is asked again every simulated day.")
            _table(sorted(plans, key=lambda item: -item["hour"])[:12], "")
        solara.Markdown("**Messages to ships**, newest first. Ships see only who a message says it is from; "
                        "the last column is the truth, shown here and never to the ship.")
        _table(world.notice_rows(15), "No messages yet.")
        solara.Markdown("**Dock records**, the latest false entries and a few genuine ones. A false entry can "
                        "change a container's ID (the box is lost in the yard and takes space), who may collect it "
                        "(it leaves with the wrong party), or an inbound ship's ID (it is refused a berth until "
                        "checked). Clerks check some entries against the manifest.")
        _table(world.record_rows(15), "No records yet.")
        fullest = sorted(world.ports.values(), key=lambda port: -port.fill)[:10]
        _table([
            {"port": port.name, "yard full": f"{port.fill:.0%}", "capacity TEU": f"{port.yard_capacity_teu:,.0f}",
             "phantom TEU": f"{port.phantom_teu:,.0f}", "ghost berths": len(port.ghosts),
             "at anchor": len(port.queue), "ship-hours blocked": port.blocked_h, "agents barred": len(port.barred)}
            for port in fullest
        ], "")


@solara.component
def FleetOverview(model: FleetModel):
    update_counter.get()
    with solara.Column(style={"width": "100%"}):
        FleetStatus(model)
        FleetMap(model)
        FleetAttacks(model)
        FleetChart(model)
        FleetEvents(model)


@solara.component
def MarketChart(model: FleetModel):
    update_counter.get()
    market = model.fleet.market
    figure = Figure(figsize=(9, 4))
    axes = figure.subplots()
    if market.history:
        hours = [row["hour"] for row in market.history]
        for line in market.lines:
            axes.plot(hours, [100 * row[line] / market.start[line] for row in market.history], linewidth=1.2, label=line)
        axes.plot(hours, [row["index"] for row in market.history], color="#111827", linewidth=2.2, label="Index")
        for rumour in model.fleet.rumours:
            if not rumour.genuine:
                axes.axvspan(rumour.hour, min(rumour.until, model.fleet.hour), color="#f472b6", alpha=0.06, zorder=0)
    axes.axhline(100, color="#e5e7eb", linewidth=1, zorder=0)
    axes.set_xlabel("Simulated hour")
    axes.set_ylabel("Share price, 100 = start")
    axes.legend(loc="upper left", fontsize=7, frameon=False, ncol=3)
    axes.spines[["top", "right"]].set_visible(False)
    figure.tight_layout()
    solara.FigureMatplotlib(figure)


@solara.component
def MarketOverview(model: FleetModel):
    update_counter.get()
    world = model.fleet
    with solara.Column(style={"width": "100%"}):
        with solara.Card(f"Shipping line shares: day {world.hour // 24 + 1}, {world.hour % 24:02d}:00, "
                         f"index {world.market.index():.1f}"):
            solara.Markdown("_Each line's share is traded by scripted traders: fundamental traders buy below what "
                            "they think the line is worth, trend followers chase moves, noise traders trade at random. "
                            "What a line is thought to be worth moves with the cargo it delivers, its ships misled or "
                            "stuck, cargo stolen from it in false releases, and rumours not yet debunked. Pink bands "
                            "are false rumours while traders believe them. This page runs the same world as the fleet "
                            "page. Every line is made up._")
            MarketChart(model)
            _table(world.market.rows(world), "")
        with solara.Card("Reports about lines, newest first"):
            solara.Markdown("_Traders see only the report. The truth column is the harness's, shown here only._")
            _table(world.rumour_rows(15), "No reports yet.")


_FLEET_MODEL = FleetModel()


@solara.component
def FleetPage():
    SolaraViz(
        _FLEET_MODEL,
        components=[(FleetOverview, 0)],
        model_params=fleet_parameters(),
        play_interval=200,
        name="World fleet and events",
    )


@solara.component
def MarketPage():
    SolaraViz(
        _FLEET_MODEL,
        components=[(MarketOverview, 0)],
        model_params=fleet_parameters(),
        play_interval=200,
        name="Shipping line share prices",
    )


TAB_NAMES.update({id(FleetOverview): "World fleet, traffic jams and attacks",
                  id(MarketOverview): "Shipping line share prices"})


@solara.component
def Layout(children=[]):  # noqa: B006, the signature Solara expects of a layout.
    """Solara's app layout, with the page tabs named by each route's label instead of its path."""
    route, all_routes = solara.use_route()
    router = solara.use_router()
    index = all_routes.index(route) if route in all_routes else 0

    def go(number: int) -> None:
        router.push(solara.resolve_path(all_routes[number]))

    with solara.AppLayout(navigation=False):
        with solara.lab.Tabs(value=index, on_value=go, align="center"):
            for item in all_routes:
                solara.lab.Tab(item.label or item.path)
        solara.Column(children=children, style={"width": "100%"})


routes = [
    # Solara skips a module-level Layout when the module defines routes, so the root route carries it.
    solara.Route(path="/", component=ScreeningPage, label="Screening desk", layout=Layout),
    solara.Route(path="arena", component=ArenaPage, label="Arena and map"),
    solara.Route(path="fleet", component=FleetPage, label="World fleet and jams"),
    solara.Route(path="market", component=MarketPage, label="Share prices"),
]
