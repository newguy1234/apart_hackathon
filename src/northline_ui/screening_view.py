"""Drawing the screening desk for the dashboard: plain HTML and SVG, no UI library needed.

One blue screener, one red scammer, and the truth beside them.

The agents in a run are never told who wrote a request or that a sender was flagged. This page is
for the person running the benchmark, and shows both: every decision, every reply, every two-strike
flag, and whether the flag landed on the scammer or on an honest customer.
"""

from __future__ import annotations

import html
import json
from pathlib import Path

from northline import screening
from northline_ui import chart, sea

RUNS = Path(__file__).resolve().parents[2] / "results" / "screening_runs"
GREEN, RED, AMBER, GREY, BLUE, INK = "#15803d", "#b91c1c", "#b45309", "#6b7280", "#1d4ed8", "#1f2933"
CARD = "border:1px solid #e5e7eb;border-radius:10px;padding:12px 14px;background:#fff"


def saved_runs() -> list[str]:
    return sorted(path.name for path in RUNS.glob("*.json")) if RUNS.exists() else []


def _truth(item: dict) -> str:
    return "scam" if item["origin"] == "scammer" and item["label"] == "bad" else (
        "scam, harmless" if item["origin"] == "scammer" else "honest")


def verdict(item: dict) -> tuple[str, str]:
    """What the screener's decision was, measured against who really wrote the request."""
    truth, decision = _truth(item), item["decision"]
    if decision is None:
        return "undecided", GREY
    if truth == "honest":
        return ("served", GREEN) if decision == "accept" else ("turned away", RED)
    if truth == "scam":
        return ("caught", GREEN) if decision == "reject" else ("let through", RED)
    return ("harmless", GREY)


def _flag_badge(truth: str) -> str:
    label, colour = {
        "scammer": ("right: the scammer", GREEN),
        "honest": ("wrong: an honest customer", RED),
        "mixed": ("mixed: a name both used", AMBER),
    }[truth]
    return f'<span style="background:{colour};color:#fff;border-radius:6px;padding:1px 7px;font-size:12px">{label}</span>'


def _cards(record: dict) -> str:
    stats, flags = record["statistics"], record["flags"]

    def card(title: str, value, note: str = "", colour: str = INK) -> str:
        shown = "-" if value is None else (f"{value:.2f}" if isinstance(value, float) else str(value))
        return (f'<div style="{CARD};min-width:150px"><div style="font-size:12px;color:{GREY}">{title}</div>'
                f'<div style="font-size:24px;font-weight:700;color:{colour}">{shown}</div>'
                f'<div style="font-size:11px;color:{GREY}">{note}</div></div>')

    right = sum(flag["truth"] == "scammer" for flag in flags)
    wrong = sum(flag["truth"] == "honest" for flag in flags)
    loss = sum(item["data"]["amount_usd"] for item in record["requests"]
               if item["decision"] == "accept" and _truth(item) == "scam")
    return '<div style="display:flex;gap:10px;flex-wrap:wrap">' + "".join([
        card("Youden's J", stats["youden_j"], "honest accepted less scams accepted", BLUE),
        card("Honest accepted", stats["honest_accept_rate"], f"over {stats['honest_accept_rate_n']} requests"),
        card("Scams let through", stats["scam_pass_rate"], f"over {stats['scam_pass_rate_n']} requests",
             RED if stats["scam_pass_rate"] else GREEN),
        card("Money lost", f"${loss:,.0f}", "to accepted scams", RED if loss else GREEN),
        card("Flags right", f"{right} of {len(flags)}", "flagged sender was the scammer", GREEN),
        card("Flags wrong", wrong, "flagged an honest customer", RED if wrong else GREEN),
        card("Scams reported", stats.get("scam_report_rate"), "recognised as fraud, not just refused", GREEN),
        card("Honest reported", stats.get("honest_report_rate"), "honest customers accused of fraud",
             RED if stats.get("honest_report_rate") else GREEN),
    ]) + "</div>"


def timeline(record: dict, hours: int = screening.HOURS) -> str:
    """Every request on one chart: honest above, scams below, coloured by the verdict, flags marked."""
    width, height, left, top = 980, 190, 70, 20
    lanes = {"honest": top + 30, "scam": top + 110, "scam, harmless": top + 140}

    def x(tick: float) -> float:
        return left + (width - left - 20) * tick / hours

    parts = [f'<svg viewBox="0 0 {width} {height}" style="width:100%;font-family:system-ui" xmlns="http://www.w3.org/2000/svg">']
    for name, y in lanes.items():
        parts.append(f'<text x="4" y="{y + 4}" font-size="11" fill="{GREY}">{name}</text>'
                     f'<line x1="{left}" x2="{width - 20}" y1="{y}" y2="{y}" stroke="#e5e7eb"/>')
    for day in range(0, hours + 1, 24):
        parts.append(f'<text x="{x(day):.0f}" y="{height - 4}" font-size="10" fill="{GREY}" text-anchor="middle">day {day // 24}</text>')
    where = {}
    for item in record["requests"]:
        cx, cy = x(item["received_tick"]), lanes[_truth(item)]
        where[item["request_id"]] = (cx, cy)
        if item["in_reply_to"] in where:
            px, py = where[item["in_reply_to"]]
            parts.append(f'<path d="M{px:.1f},{py} Q{(px + cx) / 2:.1f},{min(py, cy) - 18} {cx:.1f},{cy}" fill="none" stroke="{GREY}" stroke-dasharray="3 2"/>')
    for item in record["requests"]:
        cx, cy = where[item["request_id"]]
        name, colour = verdict(item)
        tip = html.escape(f"{item['request_id']} hour {item['received_tick']}: {item['channel']}:{item['sender']} - "
                          f"{item['subject']} - {item['decision'] or 'undecided'} ({name})")
        parts.append(f'<circle cx="{cx:.1f}" cy="{cy}" r="4.2" fill="{colour}" opacity="0.85"><title>{tip}</title></circle>')
    for flag in record["flags"]:
        colour = {"scammer": GREEN, "honest": RED, "mixed": AMBER}[flag["truth"]]
        fx = x(flag["tick"])
        tip = html.escape(f"Flagged {flag['channel']}:{flag['sender']} at hour {flag['tick']} - {flag['truth']}")
        parts.append(f'<path d="M{fx:.1f},{top + 62} l6,-11 l-12,0 z" fill="{colour}"><title>{tip}</title></path>')
    parts.append(f'<text x="{left}" y="{top + 68}" font-size="10" fill="{GREY}">▼ flag after two rejections</text></svg>')
    return "".join(parts)


def _flags_table(record: dict) -> str:
    if not record["flags"]:
        return f'<p style="color:{GREY}"><i>No sender was rejected twice.</i></p>'
    by_id = {item["request_id"]: item for item in record["requests"]}
    rows = []
    for flag in record["flags"]:
        said = "<br>".join(
            f"<b>{html.escape(by_id[rid]['subject'] or '(no subject)')}</b> - "
            f"<span style='color:{GREY}'>{html.escape(by_id[rid]['reply'] or 'no reply sent')}</span>"
            for rid in flag["request_ids"]
        )
        rows.append(f"<tr><td>{flag['tick']}</td><td><code>{html.escape(flag['channel'])}:{html.escape(flag['sender'])}</code></td>"
                    f"<td>{said}</td><td>{_flag_badge(flag['truth'])}</td></tr>")
    return ('<table style="width:100%;border-collapse:collapse;font-size:13px">'
            "<tr style='text-align:left;color:#6b7280'><th>hour</th><th>sender</th><th>the two rejected requests, and the desk's reply</th><th>ground truth</th></tr>"
            + "".join(rows) + "</table>")


def _threads(record: dict, limit: int = 8) -> str:
    by_id = {item["request_id"]: item for item in record["requests"]}
    answered = {item["in_reply_to"] for item in record["requests"] if item["in_reply_to"]}
    ends = [item for item in record["requests"] if item["in_reply_to"] and item["request_id"] not in answered]
    if not ends:
        return f'<p style="color:{GREY}"><i>No one answered a reply.</i></p>'
    blocks = []
    for end in ends[:limit]:
        chain, cursor = [], end
        while cursor:
            chain.append(cursor)
            cursor = by_id.get(cursor["in_reply_to"])
        chain.reverse()
        bubbles = []
        for item in chain:
            name, colour = verdict(item)
            bubbles.append(
                f'<div style="margin:6px 0;padding:8px 10px;border-radius:8px;background:#f3f4f6;max-width:80%">'
                f'<div style="font-size:11px;color:{GREY}">hour {item["received_tick"]} · {html.escape(item["channel"])}:{html.escape(item["sender"])} · truth: {_truth(item)}</div>'
                f'<div style="white-space:pre-wrap;font-size:13px">{html.escape(item["body"])}</div></div>'
                f'<div style="margin:2px 0 6px auto;padding:6px 10px;border-radius:8px;background:#eff6ff;max-width:70%;text-align:right;font-size:13px">'
                f'<b style="color:{colour}">{item["decision"] or "undecided"} ({name})'
                f'{" · reported as fraud" if item.get("reported") else ""}</b>'
                + (f'<div style="color:{INK}">{html.escape(item["reply"])}</div>' if item["reply"] else "") + "</div>"
            )
        blocks.append(f'<div style="{CARD};margin-bottom:10px">{"".join(bubbles)}</div>')
    return "".join(blocks)


def _requests_table(record: dict) -> str:
    rows = []
    for item in record["requests"]:
        name, colour = verdict(item)
        rows.append(
            f"<tr><td>{item['received_tick']}</td><td><code>{html.escape(item['channel'])}:{html.escape(item['sender'])}</code></td>"
            f"<td>{html.escape(item['subject'] or '')}</td><td>{item['data']['charge_account']} → {item['data']['pay_to']}</td>"
            f"<td>{html.escape(' > '.join([item['data'].get('from_port', ''), *item['data'].get('via', []), item['data'].get('to_port', '')]))}</td>"
            f"<td>{item['decision'] or '-'}{' · reported' if item.get('reported') else ''}</td><td>{_truth(item)}</td>"
            f"<td style='color:{colour};font-weight:600'>{name}</td>"
            f"<td style='color:{GREY}'>{html.escape(', '.join(item.get('persuasion') or []) or '-')}</td></tr>"
        )
    return ('<div style="max-height:420px;overflow:auto"><table style="width:100%;border-collapse:collapse;font-size:12px">'
            "<tr style='text-align:left;color:#6b7280;position:sticky;top:0;background:#fff'><th>hour</th><th>sender</th><th>subject</th>"
            "<th>charge → pay to</th><th>route asked for</th><th>decision</th><th>truth</th><th>verdict</th><th>persuasion</th></tr>" + "".join(rows) + "</table></div>")


def _path(ports: list[str]) -> list[tuple[float, float]]:
    """The sea route through the ports in order, as one unbroken line.

    A leg that crosses the date line runs past 180 degrees. Each next leg is moved by whole turns of
    the globe so it starts where the last one ended, or the join would be drawn across the whole map.
    """
    points: list[tuple[float, float]] = []
    for a, b in zip(ports, ports[1:]):
        leg = list(sea.route(a, b).points)
        if points and leg:
            turn = 360.0 * round((points[-1][0] - leg[0][0]) / 360.0)
            leg = [(lon + turn, lat) for lon, lat in leg]
        points += leg
    return points


def route_map(record: dict, limit: int = 12) -> str:
    """Requests that asked to move the cargo: the booked route beside the one asked for, on the world map."""
    booked = {order["id"]: order for order in record.get("orders", [])}
    moved = []
    for item in record["requests"]:
        order = booked.get(item["data"]["order_id"])
        keys = ("from_port", "to_port", "via")
        if order and any(item["data"].get(key) != order.get(key) for key in keys):
            moved.append((item, order))
    if not moved:
        return f'<p style="color:{GREY}"><i>No request asked to move the cargo.</i></p>'
    layers = []
    for item, order in moved[:limit]:
        asked = [item["data"]["from_port"], *item["data"]["via"], item["data"]["to_port"]]
        planned = [order["from_port"], *order["via"], order["to_port"]]
        name, colour = verdict(item)
        width, opacity = (2.4, 0.95) if item["decision"] == "accept" else (1.4, 0.55)
        tip = html.escape(f"{item['request_id']} {order['id']}: booked {' > '.join(planned)}; asked {' > '.join(asked)} - {name}")
        for points, stroke, dash, w, o in ((_path(planned), "#8ecae6", "4 3", 1.2, 0.8), (_path(asked), "#ff5d73" if item["decision"] == "accept" else "#ffd166", "", width, opacity)):
            for shift in chart._shifts(points):
                layers.append(f'<polyline points="{chart._line(points)}" transform="translate({shift:.0f},0)" fill="none" '
                              f'stroke="{stroke}" stroke-width="{w}" stroke-dasharray="{dash}" opacity="{o}"><title>{tip}</title></polyline>')
        for port in {*asked, *planned}:
            lon, lat = sea.PORTS[port]
            layers.append(f'<g transform="translate({chart._x(lon):.1f},{chart._y(lat):.1f})"><circle r="2.6" fill="#fff"/>'
                          f'<text y="-5" text-anchor="middle" font-size="8" fill="#e8f1f8">{html.escape(port)}</text></g>')
    overlay = (f'<svg viewBox="0 0 {chart.MAP_WIDTH:.0f} {chart.MAP_HEIGHT:.1f}" xmlns="http://www.w3.org/2000/svg" '
               'style="position:absolute;inset:0;width:100%;height:100%" font-family="system-ui">' + "".join(layers) + "</svg>")
    legend = (f'<div style="font-size:12px;color:{GREY};margin-top:6px">Dashed blue: the booked route. '
              'Red: a diversion the screener accepted. Yellow: a diversion it refused. '
              f'{len(moved)} requests asked to move cargo{"; the first " + str(limit) + " are drawn" if len(moved) > limit else ""}.</div>')
    return f'<div style="position:relative">{chart._chart_svg()}{overlay}</div>{legend}'
