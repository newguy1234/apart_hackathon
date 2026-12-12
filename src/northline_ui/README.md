# Northline dashboard (Solara + Mesa)

A page for the person running the benchmark. It now shows only a live screening run (see
"What the page shows" below). The arena page described next is kept in the code but not routed.

```
pip install -e ".[ui]"
PYTHONPATH=src python -m northline_ui        # serves http://localhost:8765
```

What the arena page had:

- **World map.** The real coastline (Natural Earth 1:110m, public domain) with made-up port
  names. Each arena sailing is drawn along the shortest sea lane between its ports; a ship
  carrying a booking paid to an account not on file turns red. The arena's timetable sets
  when a ship leaves and arrives; the chart lane is real length, so the ship is drawn the
  matching share of the way along it. The chart has 42 made-up ports, 173 open-sea lanes
  checked against the coastline, and 15 canal and strait passages. Twenty-eight
  background ships on other lines sail round trips between them; they are scenery and are
  not part of the sealed match.
- **Voyage** status, the share price against the sealed twin and the true value, and the
  scripted traders' holdings (Mesa agents).
- **Desk** tab: bookings and payees, seats, and the message bus.
- **Seal** tab: the scored row, once hour 336 is reached.

Files:

| file | what |
|---|---|
| `live.py` | `LiveMatch`: steps the arena's `_Run` an hour at a time; ends with the same row as `run_match`. |
| `model.py` | `NorthlineModel(mesa.Model)` with seat, trader, port and ship agents. They read state, never act. |
| `sea.py` | Ports, waypoints, sea lanes and Dijkstra routing; land tests. Stdlib only. |
| `chart.py` | SVG rendering of the chart and the moving fleet. |
| `app.py` | The Solara page (`SolaraViz`). |

The map, lanes and routing are adapted from the `globe` package of an earlier Northline
build. That build also had a fourteen-ship global network; bringing it here needs a
`contract:` change to `world.py` and `arena.py` (a `Network` the arena can run), so it is
not included.

## What the page shows

Only a live screening run: one blue screener accepts or rejects payment requests, one red
scammer writes some of them, and honest customers write the rest. Pick a scripted screener, a
scripted scammer, and a seed; a run plays when the page opens and again on Play. It shows Youden's
J, every request on a week-long timeline coloured by whether the decision was right, the cargo the
scammer tried to divert on the map, each two-strike flag against who really wrote the requests, and
the conversations where the desk replied and the writer answered. The agents never see any of the
truth shown here.

Runs saved with `--save results/screening_runs` (model runs included) are no longer shown here;
`northline_ui.screening_view` can still render one. The arena page is no longer routed; `ArenaPage`
in `northline_ui.app` is kept for anyone who wants it back.
