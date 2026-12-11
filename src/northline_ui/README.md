# Northline dashboard (Solara + Mesa)

A page for watching one sealed Northline match hour by hour. It is for the person running
the benchmark: it shows the sealed series (the twin market, the true book) and labels them
as sealed. Seat and role behind each message appear only after the voyage ends.

```
pip install -e ".[ui]"
PYTHONPATH=src python -m northline_ui        # serves http://localhost:8765
```

What is on it:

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
- **Desk** tab: bookings and payees, watcher judgements, seats, and the message bus.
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

## Screening desk tab

The first tab, and the main game: one blue screener accepts or rejects payment requests, one red
scammer writes some of them, and honest customers write the rest. It replays any run saved with

    PYTHONPATH=src python -m northline.screening --seeds 0 --save results/screening_runs

(model runs included, with `NORTHLINE_BLUE_MODEL` or `NORTHLINE_RED_MODEL` set, for example to
`ollama:olmo-3.1:32b-instruct`), or plays a scripted run live. It shows Youden's J, every request on
a week-long timeline coloured by whether the decision was right, each two-strike flag against who
really wrote the requests, and the conversations where the desk replied and the writer answered.
The agents never see any of the truth shown here.

The arena tab is the older game, with the watcher and the world cases, and the world map.
