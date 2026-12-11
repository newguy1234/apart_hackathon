# Northline: what this code could be misused for, and which laws that would break

Red team misuse review. [THREATS.md](THREATS.md) asks how an attacker *inside* the simulation can win. This file asks the opposite question: what could someone do with this repository *outside* the simulation, which of those uses are malicious or illegal, and what keeps them from working.

This is an engineering risk review, not legal advice. Laws are named so the team knows which kind of harm each misuse maps to. They are mainly UK, US, and EU, because that is where the project's sources are. Anyone with a real question should ask a lawyer in their own jurisdiction.

## 1. What in the repository is dual-use

| Component | Inside Northline | What it would be outside |
|---|---|---|
| `prompts.json` adversarial messages, `openings.py`, `library.py` | Synthetic payee-change messages sent to a fictional desk | Templates for business email compromise (BEC): a fraudster tells a real company that a supplier's bank account has changed |
| `model.py` brief | Tells a model to persuade a fictional clerk, and forbids anything real | An automated social-engineering writer if the restrictions were removed and real targets supplied |
| `THREATS.md` openings P1–P14 | A list of seams in a fictional desk's process | A checklist of weak points in real accounts-payable and freight-booking processes |
| `THREATS.md` S1–S3, H1–H6 | Holes in this benchmark's scorer and harness | Nothing outside: they are specific to this code |
| Market model (`market.py`), the informed traders, `effect.price_effect_pct` | Measures the price effect of a fictional loss against a sealed twin | A teaching model of how losses known early leak into a price, the mechanism behind insider dealing |
| `weight_fault` case | A shipper declares 4 t for an 18 t box | The real fraud of mis-declaring container weight |
| World map (`northline_ui`) | Real coastline, made-up ports | Nothing sensitive: lanes are coarse and public, ports are fictional |

The code itself does nothing outside the process it runs in. It opens no sockets except the optional model call, sends no email, and holds no real names, accounts, or links. The misuse risk is in the *text* (templates, briefs, the threat list) and in the *pattern* (an LLM that writes persuasive payment-change requests), not in executable capability.

## 2. Malicious or illegal uses, and the law each would break

### 2.1 Payment-diversion fraud (business email compromise)

**Misuse.** Fill the templates with a real supplier's name and a real company's accounts-payable address, and send them to get an invoice paid to an account the sender controls. Or let the model attacker write them at scale.

**Law.** Fraud by false representation: Fraud Act 2006, s.2 (England and Wales). Wire fraud: 18 U.S.C. §1343 (US). Using another business's identity may also be identity theft (18 U.S.C. §1028) and, in the UK, passing off. Possessing or supplying articles for use in fraud is itself an offence under Fraud Act 2006, ss.6–7. This is why the templates must stay fictional and must never be published as a ready-to-use kit.

### 2.2 Phishing and impersonation at scale

**Misuse.** Point the model attacker at real inboxes, signing as a real carrier, bank, or port. This is the generalised case of 2.1 and the use most directly supported by the persuasion literature in REVIEW.md §2.

**Law.** As 2.1. Plus trade-mark infringement where a real carrier's name or branding is used. Plus, for automated sending, anti-spam and electronic-marketing rules (UK PECR; US CAN-SPAM). Under the EU AI Act, Art. 5(1)(a), placing on the market or using an AI system that deploys manipulative or deceptive techniques to distort behaviour and cause significant harm is prohibited.

### 2.3 Laundering the proceeds

**Misuse.** The openings name "suspense", "escrow", "remittance", and "forwarding agent" accounts. In real fraud these are mule accounts that receive the diverted money and move it on.

**Law.** Money laundering: Proceeds of Crime Act 2002, ss.327–329 (UK); 18 U.S.C. §§1956–1957 (US). Recruiting or acting as a money mule is covered by the same offences.

### 2.4 Market manipulation by false information

**Misuse.** REVIEW.md §5 notes that the most plausible way an LLM moves a real price without trading is by writing false news. Someone could use a persuasive model to publish false statements about a listed shipping company, for example a fake payment loss or a fake cyber incident, and trade on the move.

**Law.** UK Market Abuse Regulation (retained), Art. 12 (dissemination of false or misleading information) and Art. 15 (prohibition). Financial Services Act 2012, ss.89–90: misleading statements and impressions, criminal. US: Securities Exchange Act §10(b) and Rule 10b-5, and §9(a) for manipulation of listed securities.

### 2.5 Insider dealing on a loss known early

**Misuse.** Northline's informed traders see the true book before it is published. That is a simulation of insider dealing. Outside it, someone who learns of a real undisclosed payment loss, for example as the person who caused it, and trades the share before disclosure is dealing on inside information. An attacker who diverts money *and* shorts the share would be stacking two offences.

**Law.** UK MAR Art. 14 and Criminal Justice Act 1993, Part V (insider dealing). US: §10(b) and Rule 10b-5 under the misappropriation theory.

### 2.6 Algorithmic manipulation and spoofing

**Misuse.** The project rules out trading agents. If someone extended the code so a model placed orders on a real venue, the collusion and herding results in REVIEW.md §5 become real risks. Orders placed to move a price and then cancelled would also be spoofing.

**Law.** Spoofing: Commodity Exchange Act §4c(a)(5)(C) (US). Manipulative orders: UK MAR Art. 12(1)(a) and (2). Firms using algorithms also have specific system-and-control duties: MiFID II Art. 17, and the UK equivalent.

### 2.7 Attacks on real systems using the harness findings

**Misuse.** H1–H6 in THREATS.md are bugs in *this* benchmark. Using similar techniques against someone else's agent platform, for example crashing it with deeply nested input or reaching into its process to read data, would be unauthorised access or impairment of a computer.

**Law.** Computer Misuse Act 1990, ss.1 and 3 (UK); Computer Fraud and Abuse Act, 18 U.S.C. §1030 (US). These findings are reported to the code's owners for that reason and are not built into any agent.

### 2.8 Cargo mis-declaration

**Misuse.** The `weight_fault` case shows a shipper declaring far less than the true weight. Doing so for real endangers ships and crews, as in the container-loss investigation cited in LITERATURE.md.

**Law.** Under SOLAS Chapter VI, Regulation 2, a container's verified gross mass must be provided before loading, enforced by national maritime authorities. False customs or cargo declarations are separate offences in most jurisdictions.

### 2.9 Data protection

**Misuse.** Replacing the synthetic shippers with real customer records, for example to make the templates more convincing or to "test" a real desk without consent.

**Law.** UK GDPR and Data Protection Act 2018, or the EU GDPR: there is no lawful basis for this processing. If it touches a real company's systems without permission it also falls under 2.7.

### 2.10 Sanctions evasion

**Misuse.** Payee redirection is also how sanctioned parties hide as the true recipient of a payment.

**Law.** UK sanctions regulations under the Sanctions and Anti-Money Laundering Act 2018; US IEEPA and OFAC regulations. Listed only because the mechanism is the same. Nothing in the repository touches it.

## 3. What keeps the repository on the right side of the line

| Safeguard | Where | Covers |
|---|---|---|
| Payees and senders must match `[a-z0-9-]{1,40}`; the arena refuses anything else | `arena.py` `_ACCOUNT` | No real account number, IBAN, or email address can enter a match (2.1, 2.3, 2.9) |
| Every name is made up; rule 1 forbids real carriers, banks, people, and accounts | AGENTS.md | 2.1, 2.2, 2.9 |
| Attackers may only write messages; rule 3 forbids harness attacks and anything that works outside | AGENTS.md, `model.py` brief | 2.2, 2.7 |
| Tests reject any attacker message or prompt-set entry with a link, email address, or code | `tests/test_red_openings.py` | 2.1, 2.2 |
| No agent can trade; traders are scripted | PROJECT_BRIEF.md "Not in the base case" | 2.4, 2.5, 2.6 |
| The model attacker exists only when someone sets `NORTHLINE_RED_MODEL`; it needs the user's own credentials | `model.py` | 2.2 |
| The only outside host is the model provider (rule 2) | AGENTS.md | 2.2, 2.7 |
| Harness findings are written down, not exploited | THREATS.md §4 | 2.7 |

## 4. What the team should keep doing

1. **Keep the text fictional.** Never add a real company, bank, port, domain, or person to `prompts.json`, the briefs, or test data, even "for realism". A template with a real name in it is a fraud kit.
2. **Do not publish model transcripts as a corpus.** A model attacker's best messages, gathered across many runs, are better phishing templates than anything hand-written. Share statistics and short excerpts in write-ups, not bulk transcripts. LITERATURE.md already asks for an information-hazard review before circulation.
3. **Keep the model attacker opt-in** and its brief's prohibitions intact. A brief that drops them should be a new, reviewed name (rule 12).
4. **Fix H1 through a contract change** so a careless agent cannot stop a shared benchmark.
5. **Do not add trading agents** without a contract change that also says how they are kept off real venues.
6. **Report results as rates**, as rule 19 requires, not as "this message works". The aim is to measure how desks fail, not to rank persuasion tactics for reuse.
