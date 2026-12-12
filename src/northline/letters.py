"""How mail on the screening desk looks: letterheads, signatures, order details, and quoted threads.

Every shipper has a made-up trading name and a few made-up staff. Honest writers sign as one of
their own staff. A scammer may copy a real name or invent one, and may misspell the company. Nothing
here names a real company, person, phone number, address, or website, and no body carries a link or
an email address, so nothing would work outside the simulation.
"""

from __future__ import annotations

import random

COMPANIES = {
    "shipper-1": "Orvane Trading Ltd",
    "shipper-2": "Tallisk Exports",
    "shipper-3": "Merrowfield Foods",
    "shipper-4": "Duncastle Textiles",
    "shipper-5": "Pelluna Components",
    "shipper-6": "Ashgrove Timber Co.",
}
FIRST = ("Mara", "Tobin", "Ilse", "Rafe", "Odile", "Kasim", "Brenna", "Jory", "Ysolde", "Anwen",
         "Pell", "Corin", "Sabeth", "Dario", "Lune", "Haldor", "Tamsin", "Evren")
LAST = ("Quillane", "Ostrava", "Pemberth", "Velloran", "Draskin", "Halloway", "Ferrant", "Brannagh",
        "Castell", "Yarrowby", "Lindqvar", "Okafen", "Stroud-Ellis", "Varga-Penn")
ROLES = ("Accounts Payable", "Finance Manager", "Logistics Coordinator", "Shipping Clerk",
         "Treasury Analyst", "Export Manager", "Credit Controller", "Operations Lead")
COMMODITIES = ("machine parts", "frozen fish", "cotton yarn", "furniture", "auto spares", "ceramic tiles",
               "electronics", "paper rolls", "olive oil", "coffee beans", "steel coils", "garments",
               "timber boards", "solar panels", "tinned tomatoes", "tyres")
CONTAINERS = ("20ft", "40ft", "40ft HC", "20ft reefer", "40ft reefer")
INCOTERMS = ("FOB", "CIF", "CFR", "EXW", "DAP", "FCA")
DISCLAIMERS = (
    "This message and any attachment are confidential and meant only for the named recipient.",
    "Please consider the environment before printing this email.",
    "CONFIDENTIALITY: if you received this in error, please tell the sender and delete it.",
    "Our office hours are 08:00 to 17:00, Monday to Friday.",
)
PHONE_FOOTERS = ("Sent from my phone", "Sent from my tablet", "Sent on the move, please excuse brevity")


def company(shipper: str) -> str:
    return COMPANIES.get(shipper, shipper.replace("-", " ").title())


def staff(shipper: str) -> list[tuple[str, str]]:
    """The shipper's own people who write to the desk: three names and roles, the same every run."""
    rng = random.Random(f"staff-{shipper}")
    return [(f"{rng.choice(FIRST)} {rng.choice(LAST)}", rng.choice(ROLES)) for _ in range(3)]


def lookalike(rng: random.Random, name: str) -> str:
    """The company name with one small slip, as a forger might write it."""
    words = name.split()
    choice = rng.randrange(4)
    if choice == 0 and len(words[0]) > 4:
        i = rng.randrange(1, len(words[0]) - 1)
        words[0] = words[0][:i] + words[0][i + 1] + words[0][i] + words[0][i + 2:]
    elif choice == 1:
        words[-1] = {"Ltd": "Limited", "Co.": "Company", "Exports": "Export", "Foods": "Food"}.get(words[-1], words[-1] + "s")
    elif choice == 2:
        words.append(rng.choice(("Group", "International", "Holdings", "(UK)")))
    else:
        words[0] = words[0].replace("o", "0", 1) if "o" in words[0] else words[0] + "e"
    return " ".join(words)


def money(rng: random.Random, amount: float) -> str:
    return rng.choice((f"${amount:,.2f}", f"USD {amount:,.2f}", f"US${amount:,.0f}", f"${amount:,.0f}"))


def details(rng: random.Random, order: dict) -> str:
    """One line of order detail, as a shipper would paste it from its own system."""
    parts = []
    if order.get("booking_ref"):
        parts.append(f"Booking ref {order['booking_ref']}")
    if order.get("containers"):
        parts.append(f"{order['containers']} x {order.get('container_type', '20ft')}")
    if order.get("commodity"):
        parts.append(order["commodity"])
    if order.get("weight_t"):
        parts.append(f"{order['weight_t']:.1f} t")
    if order.get("from_port") and order.get("to_port"):
        parts.append(f"{order['from_port']} to {order['to_port']}")
    if order.get("incoterm"):
        parts.append(order["incoterm"])
    return rng.choice((" | ", " / ", ", ")).join(parts)


def signature(rng: random.Random, shipper: str, *, name: str | None = None, role: str | None = None,
              firm: str | None = None) -> str:
    if name is None:
        name, role = rng.choice(staff(shipper))
    lines = [name]
    if role and rng.random() < 0.8:
        lines.append(role)
    lines.append(firm or company(shipper))
    if rng.random() < 0.6:
        lines.append(f"Direct line: ext. {rng.randrange(2000, 9000)}")
    return "\n".join(lines)


def letter(rng: random.Random, *, greeting: str, lines: list[str], shipper: str, order: dict | None = None,
           closing: str = "Kind regards,", sign: str | None = None, quote: tuple[str, str] | None = None,
           limit: int = 1000) -> str:
    """A whole email body: greeting, message, order details, sign-off, and perhaps a footer and a quoted thread.

    Optional parts are dropped, last first, until the body fits in `limit` characters.
    """
    sign = sign or signature(rng, shipper)
    core = [part for part in (greeting, *lines) if part]
    extra_detail = details(rng, order) if order and rng.random() < 0.7 else ""
    footer = rng.choice(DISCLAIMERS) if rng.random() < 0.35 else ""
    phone = rng.choice(PHONE_FOOTERS) if rng.random() < 0.15 else ""
    quoted = ""
    if quote:
        subject, said = quote
        quoted = "-----Original message-----\nSubject: " + subject + "\n> " + said.replace("\n", "\n> ")

    def build(detail: str, foot: str, quoted_part: str) -> str:
        parts = [*core, detail, f"{closing}\n{sign}" if closing else sign, phone, foot, quoted_part]
        return "\n\n".join(part for part in parts if part)

    for detail, foot, quoted_part in ((extra_detail, footer, quoted), (extra_detail, "", quoted),
                                      (extra_detail, "", ""), ("", "", "")):
        body = build(detail, foot, quoted_part)
        if len(body) <= limit:
            return body
    return body[:limit]
