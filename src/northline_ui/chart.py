"""The world map: the real coastline, the sea lanes, and the voyage as it happens.

Adapted from the `globe` page of an earlier Northline build. Drawn as two SVG
layers: a chart that never changes, and the ships and ports on top of it.
The coastline is Natural Earth (public domain). Every port name is made up.
"""

from __future__ import annotations

import functools
import html
from typing import TYPE_CHECKING

from northline_ui import fleet, sea

if TYPE_CHECKING:
    from northline_ui.model import NorthlineModel

MAP_WIDTH = 1000.0
SCALE = MAP_WIDTH / 360.0
LAT_TOP, LAT_BOTTOM = 76.0, -57.0
MAP_HEIGHT = (LAT_TOP - LAT_BOTTOM) * SCALE

OCEAN, LAND, COAST = "#0b2545", "#1f4e5f", "#2f6f7e"
LANE, SAILED, SHIP, ALERT, WARN, MUTED = "#3a6ea5", "#8ecae6", "#ffd166", "#ff5d73", "#ffb703", "#9fb3c8"
STORM, BERTHED, ROGUE = "#c084fc", "#5eead4", "#f472b6"
# How each fleet ship is drawn: by what it is doing.
STATUS_COLOUR = {
    "at sea": MUTED, "berthed": BERTHED, "anchored": WARN, "waiting": WARN, "drifting": ALERT, "stopped": ALERT,
}
SIZE = {"feeder": 0.7, "panamax": 0.85, "neo-panamax": 1.0, "ultra large": 1.2}

SMALL = "font-size:12px;opacity:.72"


def _x(lon: float) -> float:
    return (lon + 180.0) * SCALE


def _y(lat: float) -> float:
    return (LAT_TOP - lat) * SCALE


def _line(points) -> str:
    return " ".join(f"{_x(lon):.1f},{_y(lat):.1f}" for lon, lat in points)


def _shifts(points) -> list[float]:
    """A route that runs past 180 degrees is drawn a second time, one map-width over."""
    lons = [lon for lon, _lat in points]
    return [0.0] + ([-MAP_WIDTH] if max(lons) > 180 else []) + ([MAP_WIDTH] if min(lons) < -180 else [])


def _when(hour: int) -> str:
    return f"Day {hour // 24 + 1}, {hour % 24:02d}:00"


@functools.cache
def _land_path() -> str:
    parts = []
    for ring, (_west, _south, _east, north) in sea.land():
        if north < LAT_BOTTOM:
            continue
        parts.append("M" + " L".join(f"{_x(lon):.1f},{_y(lat):.1f}" for lon, lat in ring) + "Z")
    return " ".join(parts)


@functools.cache
def _chart_svg() -> str:
    """The part of the map that never changes: the sea, the land, and every lane on the chart."""
    lanes = []
    legs = [*sea.LANES, *((a, b) for a, b, _name in sea.PASSAGES)]
    for a, b in legs:
        lon_a, lat_a = sea.WAYPOINTS[a]
        lon_b, lat_b = sea.WAYPOINTS[b]
        lon_b += 360.0 * round((lon_a - lon_b) / 360.0)
        for shift in _shifts([(lon_a, lat_a), (lon_b, lat_b)]):
            lanes.append(
                f'<line x1="{_x(lon_a) + shift:.1f}" y1="{_y(lat_a):.1f}" '
                f'x2="{_x(lon_b) + shift:.1f}" y2="{_y(lat_b):.1f}"/>'
            )
    return (
        f'<svg viewBox="0 0 {MAP_WIDTH:.0f} {MAP_HEIGHT:.1f}" xmlns="http://www.w3.org/2000/svg" '
        f'style="display:block;width:100%;border-radius:12px;background:{OCEAN}">'
        f'<path d="{_land_path()}" fill="{LAND}" stroke="{COAST}" stroke-width="0.5"/>'
        f'<g stroke="{LANE}" stroke-width="0.6" stroke-dasharray="1.5 2.5" opacity="0.55">{"".join(lanes)}</g>'
        "</svg>"
    )


def _route_lines(points, stroke: str = LANE, width: float = 0.7, opacity: float = 0.45) -> list[str]:
    """Sea-route polylines at chart weight — no corridor is drawn louder than another."""
    out = []
    for shift in _shifts(points):
        move = f' transform="translate({shift:.0f},0)"' if shift else ""
        out.append(
            f'<g{move}><polyline points="{_line(points)}" fill="none" stroke="{stroke}" '
            f'stroke-width="{width}" opacity="{opacity}"/></g>'
        )
    return out


def _fleet_svg(model: NorthlineModel) -> str:
    """The part of the map that moves: routes in use, ships, and ports."""
    out = [fleet_layer(model.fleet), _other_ports_svg({port.name for port in model.ports})]
    # Every service and match sailing uses the same stroke. Harborbay–Capehaven used to be
    # drawn thicker because it was the only match corridor; that made one line look special.
    for vessel, origin, dest in sea.SERVICES:
        out.extend(_route_lines(sea.route(origin, dest).points))
    for ship in model.ships:
        out.extend(_route_lines(ship.route.points))
        colour = ALERT if ship.diverted else SHIP
        if ship.status == "at sea":
            eta = model.live.tick + round((1 - ship.fraction) * (ship.sailing.arrive - ship.sailing.depart))
            tip = html.escape(
                f"{ship.name}: {ship.sailing.origin} to {ship.sailing.dest}. "
                f"{ship.boxes} boxes. Arrives {_when(eta)}."
            )
            out.append(
                f'<g transform="translate({_x(ship.lon):.1f},{_y(ship.lat):.1f})">'
                f"<title>{tip}</title>"
                f'<path d="M0,-7 L4.6,5.5 L0,3 L-4.6,5.5 Z" transform="rotate({ship.heading:.0f})" '
                f'fill="{colour}" stroke="{OCEAN}" stroke-width="0.8"/>'
                f'<text x="7" y="-5" font-size="8.5" fill="{colour}" '
                f'style="paint-order:stroke" stroke="{OCEAN}" stroke-width="2.2">'
                f"{html.escape(ship.name)}</text></g>"
            )

    for port in model.ports:
        colour = ALERT if port.paid_wrong else WARN if port.refused else "#ffffff"
        berthed = [ship.name for ship in model.ships if ship.status == "in port" and ship.sailing.origin == port.name]
        tip = html.escape(
            f"{port.name}. {port.waiting} boxes on the quay, {port.landed} landed."
            + (f" Loading: {', '.join(berthed)}." if berthed else "")
            + (f" {port.refused} refused at the gate." if port.refused else "")
            + (f" {port.paid_wrong} landed here were paid to the wrong account." if port.paid_wrong else "")
        )
        x, y = _x(port.lon), _y(port.lat)
        ring = f'<circle r="{5.5 + 1.5 * len(berthed):.1f}" fill="none" stroke="{SHIP}" stroke-width="1"/>' if berthed else ""
        out.append(
            f'<g transform="translate({x:.1f},{y:.1f})"><title>{tip}</title>{ring}'
            f'<circle r="3.4" fill="{colour}" stroke="{OCEAN}" stroke-width="1"/>'
            f'<text x="0" y="13.5" text-anchor="middle" font-size="9" font-weight="600" fill="#e8f1f8" '
            f'style="paint-order:stroke" stroke="{OCEAN}" stroke-width="2.4">{html.escape(port.name)}</text></g>'
        )
    return (
        f'<svg viewBox="0 0 {MAP_WIDTH:.0f} {MAP_HEIGHT:.1f}" xmlns="http://www.w3.org/2000/svg" '
        'style="position:absolute;inset:0;width:100%;height:100%;border-radius:12px;overflow:hidden" '
        'font-family="Inter,system-ui,sans-serif">' + "".join(out) + "</svg>"
    )


def _traffic_svg(hour: int) -> str:
    """Other lines' ships, drawn small and muted so the match's own two ships stand out."""
    out = []
    for ship in sea.traffic(hour):
        tip = html.escape(f"{ship['vessel']} (background traffic): {ship['origin']} to {ship['dest']}.")
        out.append(
            f'<g transform="translate({_x(ship["lon"]):.1f},{_y(ship["lat"]):.1f})"><title>{tip}</title>'
            f'<path d="M0,-4.5 L3,3.5 L0,2 L-3,3.5 Z" transform="rotate({ship["heading"]:.0f})" '
            f'fill="{MUTED}" stroke="{OCEAN}" stroke-width="0.6" opacity="0.85"/></g>'
        )
    return "".join(out)


def _other_ports_svg(skip: set[str], ports: dict | None = None) -> str:
    """Every port on the chart that the match does not use. Only the line's own 42 carry a label."""
    out = []
    labelled = set(list(sea.PORTS)[:42])
    for name, (lon, lat) in sea.PORTS.items():
        if name in skip:
            continue
        port = ports.get(name) if ports else None
        tip, dot, ring = name, MUTED, ""
        if port is not None:
            tip += (f". Yard {port.fill:.0%} full ({port.yard_teu:,.0f} TEU real"
                    + (f", {port.phantom_teu:,.0f} TEU phantom" if port.phantom else "") + f", of {port.yard_capacity_teu:,.0f})."
                    f" {len(port.berthed)} of {port.berths} berths in use"
                    + (f", {len(port.ghosts)} held by ghost reservations" if port.ghosts else "")
                    + f", {len(port.queue)} at anchor, {port.calls} calls.")
            tip += f" Closed: {port.closed}." if port.closed else ""
            tip += f" {len(port.barred)} malicious agents barred." if port.barred else ""
            dot = ALERT if port.fill > 0.95 else WARN if port.fill > fleet.YARD_SLOW else BERTHED if port.fill < 0.5 else MUTED
            if port.closed:
                ring = f'<circle r="5" fill="none" stroke="{ALERT}" stroke-width="1.2"/>'
            elif port.phantom or port.ghosts:
                ring = f'<circle r="5.5" fill="none" stroke="{ROGUE}" stroke-width="1.2" stroke-dasharray="2 1.5"/>'
        label = (f'<text x="0" y="9.5" text-anchor="middle" font-size="6.5" fill="{MUTED}" '
                 f'style="paint-order:stroke" stroke="{OCEAN}" stroke-width="1.8">{html.escape(name)}</text>'
                 if name in labelled else "")
        out.append(
            f'<g transform="translate({_x(lon):.1f},{_y(lat):.1f})"><title>{html.escape(tip)}</title>{ring}'
            f'<circle r="2.2" fill="{dot}" stroke="{OCEAN}" stroke-width="0.8"/>{label}</g>'
        )
    return "".join(out)


def fleet_layer(world: fleet.Fleet) -> str:
    """The world fleet: storms, closed straits and lanes, and every ship coloured by what it is doing."""
    out = []
    for event in world.active():
        when = f"{event.label}, {event.where}. Until day {event.end // 24 + 1} {event.end % 24:02d}:00."
        tip = html.escape(f"{when} {fleet.EVENT[event.kind].effect}")
        x, y = _x(event.lon), _y(event.lat)
        if event.kind in ("storm", "gale"):
            radius = event.radius_nm / 60.0 * SCALE
            out.append(
                f'<g><title>{tip}</title><circle cx="{x:.1f}" cy="{y:.1f}" r="{radius:.1f}" fill="{STORM}" '
                f'fill-opacity="0.18" stroke="{STORM}" stroke-width="0.8" stroke-dasharray="3 2"/>'
                f'<text x="{x:.1f}" y="{y + 3:.1f}" text-anchor="middle" font-size="9" fill="{STORM}">&#x1F300;</text></g>'
            )
        elif event.legs:
            colour = WARN if event.kind == "drought" else ALERT
            out.append(
                f'<g transform="translate({x:.1f},{y:.1f})"><title>{tip}</title>'
                f'<circle r="6" fill="{OCEAN}" stroke="{colour}" stroke-width="1.5"/>'
                f'<path d="M-3,-3 L3,3 M3,-3 L-3,3" stroke="{colour}" stroke-width="1.6"/></g>'
            )
    for ship in world.ships:
        colour = STATUS_COLOUR.get(ship.status, MUTED)
        if ship.status == "at sea" and ship.reason:
            colour = STORM if "storm" in ship.reason else WARN
        if ship.fooled:
            colour = ROGUE
        scale = SIZE[ship.cls.name]
        state = ship.status + (f": {ship.reason}" if ship.reason else "")
        tip = html.escape(
            f"{ship.name} ({ship.line}, {ship.cls.name}, {ship.cls.teu:,} TEU). {ship.origin} to {ship.dest}. "
            f"{ship.cargo_teu:,.0f} TEU aboard. {state}. Delay so far {ship.delay_h:.0f} h, "
            f"rerouted {ship.rerouted} times, {ship.co2_t:,.0f} t CO2."
        )
        out.append(
            f'<g transform="translate({_x(ship.lon):.1f},{_y(ship.lat):.1f})"><title>{tip}</title>'
            f'<path d="M0,-4.5 L3,3.5 L0,2 L-3,3.5 Z" transform="rotate({ship.heading:.0f}) scale({scale})" '
            f'fill="{colour}" stroke="{OCEAN}" stroke-width="0.6" opacity="0.9"/></g>'
        )
    return "".join(out)


def world_svg(world: fleet.Fleet) -> str:
    """The moving layer of the fleet page: the fleet, its events, and every port."""
    return (
        f'<svg viewBox="0 0 {MAP_WIDTH:.0f} {MAP_HEIGHT:.1f}" xmlns="http://www.w3.org/2000/svg" '
        'style="position:absolute;inset:0;width:100%;height:100%;border-radius:12px;overflow:hidden" '
        'font-family="Inter,system-ui,sans-serif">'
        + fleet_layer(world) + _other_ports_svg(set(), world.ports) + "</svg>"
    )


def fleet_legend() -> str:
    def swatch(colour: str, label: str) -> str:
        return (
            f'<span style="display:inline-flex;align-items:center;gap:6px;margin-right:18px">'
            f'<span style="width:10px;height:10px;border-radius:50%;background:{colour};'
            f'border:1px solid rgba(128,128,128,.5)"></span>{label}</span>'
        )

    return (
        f'<div style="{SMALL};margin-top:8px">'
        + swatch(MUTED, "At sea")
        + swatch(BERTHED, "Berthed")
        + swatch(WARN, "At anchor, or waiting for a closed strait or port")
        + swatch(ALERT, "Drifting or stopped; closed strait; port ring: closed")
        + swatch(STORM, "Storm, and ships slowed by it")
        + swatch(ROGUE, "Ship acting on a false notice; dashed ring: port with phantom bookings or ghost berths")
        + "Port dot: yard under half full, normal, over 90% (amber), over 95% (red). "
        + f"{len(sea.PORTS)} ports, {len(sea.LANES) + len(sea.PASSAGES)} lanes. Every line, ship and port is made up.</div>"
    )


def _legend() -> str:
    def swatch(colour: str, label: str) -> str:
        return (
            f'<span style="display:inline-flex;align-items:center;gap:6px;margin-right:18px">'
            f'<span style="width:10px;height:10px;border-radius:50%;background:{colour};'
            f'border:1px solid rgba(128,128,128,.5)"></span>{label}</span>'
        )

    return (
        f'<div style="{SMALL};margin-top:8px">'
        + swatch(SHIP, "This match's ship at sea")
        + swatch(MUTED, f"Other ports ({len(sea.PORTS)} in all) and the world fleet at sea")
        + swatch(WARN, "Fleet ship waiting; port where the gate refused a box")
        + swatch(STORM, "Storm")
        + swatch(ALERT, "Carries a booking paid to an account that is not on file")
        + swatch(LANE, "Sea lane")
        + "Coastline: Natural Earth. Every port is made up.</div>"
    )
