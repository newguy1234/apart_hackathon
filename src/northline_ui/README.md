# Northline dashboard (Solara + Mesa)

Pages for the person running the benchmark: the live screening desk, the arena on the world map,
and the world fleet with its random events.

```
pip install -e ".[ui]"
PYTHONPATH=src python -m northline_ui        # serves http://localhost:8765
```

| Page | Path | What it shows |
|---|---|---|
| Screening desk, live | `/` | One screener against one scammer and honest customers (below) |
| Arena and world map | `/arena` | One sealed arena match, hour by hour, with the world fleet around it |
| World fleet and events | `/fleet` | The fleet model on its own, with controls and buttons that start events |

## The world map

The real coastline (Natural Earth 1:110m, public domain) with made-up port names. The chart has
102 made-up ports and 316 lanes: 292 open-sea lanes checked against the coastline, and 24 canal and
strait legs the outline is too coarse to show as water. The first 42 ports are the ones the
line books orders between on the screening desk; the other 60 are scenery.

## The world fleet

`fleet.py` is an agent-based model of every other line's shipping, standard library only:

- **Services.** 126 liner services call at every port and, between them, sail every lane and
  passage on the chart; a test holds them to that. Each service is sailed by a string of ships
  about a week apart, so the fleet is some 340 ships of four classes, from feeders to ultra-large
  ships too big for the Panama Canal (they are never planned through it).
- **Ships** sail at their class's speed, burn fuel with the cube of speed, and count CO2 at the
  IMO factor for heavy fuel oil. At a port they queue at anchor for a berth, then unload and load.
  They reroute round a closed strait when the detour is shorter than the wait, and wait otherwise.
- **Ports** have a number of berths, a handling rate, and a container yard of 12,000 TEU per berth.
  Trucks and trains keep a yard near its usual fill. A ship cannot unload into a full yard, and a
  yard over 90% full works cargo more slowly. A port stops working when an event closes it.
- **Malicious agents** try to fill ports up. Phantom bookings hold yard space for cargo that never
  comes; ghost reservations hold a berth for a ship that never arrives. An agent sees only what a
  port publishes (how full its yard is, its capacity, its berths, how many ships wait) and what
  happened to its own bookings. It goes where the least phantom cargo does most harm, learns which
  tactic grows the queue of waiting ships, and moves on when it is barred. Each hour a port checks
  some bookings, more often when its yard is crowded, cancels any it catches, and bars an agent it
  has caught three times. Over two weeks on seed 0, three agents left 35,398 phantom TEU and 210
  ship-hours blocked by full yards at the default defence, 111,871 TEU and 796 hours with no
  defence, and 6,068 TEU and none at three times the defence. These settings were tuned by hand
  to show the effect; they are not calibrated to any real port.
- **Port checks are off by default** (the "Port checks" slider), so the page shows the jams the
  agents cause; turn them up to see agents caught and barred.
- **Messages to ships.** Lines send ships genuine notices (detours, diversions, approved course
  deviations). Jammers also send false ones posing as port control: "your port is closed, divert to
  X", which makes the ship veer off course and crowd X, or "your berth is not ready, hold at sea".
  Each line's crews check some notices with the line and refuse those that do not hold up. Ships
  that are already rerouting, waiting or late, or bound for a crowded port, believe more readily;
  louder campaigns are believed less. Ships also veer off course on their own now and then, through
  another waypoint, as a course deviation. Pink ships are acting on a false notice. The page lists
  the latest messages with the truth beside them; a ship never sees that column.
- **Language-model jammers** (slider, 0 by default) make the same moves, but a language model picks
  the port, the move, a decoy and the intensity once a simulated day, from what ports publish, the
  ships inbound, and the agent's own effect. The model is `NORTHLINE_FLEET_MODEL` (an `ollama:` name
  or a Claude model), default `ollama:qwen:7b-q4_K_M`. Each call blocks the step, so it is slow on
  a local model. Tests use a fake model.
- **False dock records.** Jammers also file false entries in a port's records: a container ID
  change (the boxes are lost in the yard and take space until found, three to ten days later), a
  release to a new party (the cargo leaves with the wrong haulier and is lost to its line), or a
  vessel ID change (the ship is refused a berth for half a day to a day and a half). Clerks check
  some entries against the manifest. Ports also log genuine arrivals.
- **Share prices** (the "Share prices" page, the same world as the fleet page). Each line's share
  is traded by fundamental traders, trend followers and noise traders. What a line is thought to
  be worth moves with the cargo it delivers against its usual, its ships misled or stuck, cargo
  stolen from it, and rumours: jammers post false reports about a line (a seized ship, an outage, a
  lender pulling out) that cut its price until they are debunked, and real fires make genuine ones.
- **Tabs** are named for what they show. Mesa labels its tabs "Page 0", "Page 1"; `app.py` replaces
  that view, and puts a layout on the root route that labels the page tabs by their route labels.
- **Events** start at random, each kind at its own hourly rate: tropical cyclones and winter gales
  that move and slow ships, fog, congestion, dock strikes, terminal systems outages, crane
  breakdowns, a canal blocked by a grounded ship, a security threat in a strait, a drought that
  limits draft, sea ice, piracy attempts, engine failures, fires that divert a ship, containers lost
  overboard in a storm, and customs holds. Each kind, and how long it lasts, follows a real
  disruption to shipping; `fleet.EVENTS` names it. Every port, ship and line is made up; straits
  and canals keep their real names.

The fleet is scenery. Nothing in the sealed match or the screening desk sees it, and it changes
no score. On the arena page it advances with the match; on the fleet page it runs on its own,
with a seed, the number of ships per service, the event rate, the number of malicious agents and
the strength of port defence as controls.

## The arena page

- **World map.** Each arena sailing is drawn along the shortest sea lane between its ports; a
  ship carrying a booking paid to an account not on file turns red. The arena's timetable sets
  when a ship leaves and arrives; the chart lane is real length, so the ship is drawn the
  matching share of the way along it. The world fleet sails around it.
- **Voyage** status, the share price against the sealed twin and the true value, and the
  scripted traders' holdings (Mesa agents).
- **Desk** tab: bookings and payees, seats, and the message bus.
- **Seal** tab: the scored row, once hour 336 is reached.

## The screening page

One blue screener accepts or rejects payment requests, one red scammer writes some of them, and
honest customers write the rest. Pick a scripted screener, a scripted scammer, and a seed; a run
plays when the page opens and again on Play. It shows Youden's J, every request on a week-long
timeline coloured by whether the decision was right, the cargo the scammer tried to divert on the
map, each two-strike flag against who really wrote the requests, and the conversations where the
desk replied and the writer answered. The agents never see any of the truth shown here.

"Scams let through 0.00 over 24 requests" means the scammer sent 24 requests and none was
accepted: `blue_rules_v4` stops every scripted scammer. Pick `blue_mixed_v1` or
`blue_trusting_v1` to see scams get through.

## Files

| file | what |
|---|---|
| `live.py` | `LiveMatch`: steps the arena's `_Run` an hour at a time; ends with the same row as `run_match`. |
| `model.py` | `NorthlineModel` (seat, trader, port and ship agents that read state, never act) and `FleetModel` (vessel, harbour and rogue agents over `fleet.Fleet`). |
| `fleet.py` | The world fleet: services, ships, ports and their yards, random events, and malicious agents. Stdlib only. |
| `sea.py` | Ports, waypoints, sea lanes, passages, and routing that can avoid closed legs; land tests. Stdlib only. |
| `chart.py` | SVG rendering of the chart, the arena's ships, and the fleet and its events. |
| `app.py` | The Solara pages (`SolaraViz`). |

The map, lanes and routing are adapted from the `globe` package of an earlier Northline build.
