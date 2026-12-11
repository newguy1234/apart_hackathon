# What has been done

Checked 11 December 2026. This note is the literature behind Northline. The question the simulation asks is a narrow one: once a container line has lost money, can a reader of the published book, the booking log, or a clerk note say who steered it, and say so in a fixed probability vocabulary, before that loss is public?

Six literatures already measure a piece of that world. A seventh records language-model agents leaving a task. They do not meet.

## Freight simulations

The container business has been simulated as a market of firms.

Sinha-Ray, Carter, Field, Marshall, Polak, Schumacher, Song, and Woods, *Container World* (Proceedings of the 4th Workshop on Agent-Based Simulation, SCS, 2003), built three models at Imperial College: an international trade model, a UK competition model, and an inland distribution model, in the Swarm toolkit. Shipping lines, vessels, and ports negotiate contracts and move boxes. The international model, in the version they report, allocates shipments over a fixed network. The thing being explained is the pattern of trade and inland traffic.

Van Heeswijk, *Strategic bidding in freight transport using deep reinforcement learning*, *Annals of Operations Research*, 2022 ([10.1007/s10479-022-04572-z](https://doi.org/10.1007/s10479-022-04572-z)), puts a shipper, a carrier, and a rule-based broker in a market. The shipper and the carrier learn bid and ask prices with policy gradients. In the deterministic setting the learned play sits near a Nash outcome about 95 percent of the time, and about 85 percent of the time when the environment is highly stochastic. Aggressive play can raise one side's reward and can also destabilize the market. The paper is explicit that this is a step toward a self-organizing freight platform.

A multi-agent liner model in *Computers & Operations Research* ([S0305054815002919](https://www.sciencedirect.com/science/article/abs/pii/S0305054815002919)) has lines and shippers set freight rates and slot allocations through an information exchange, with a second market in which lines trade slots among themselves.

These models stop at the contract. The agent is a firm. It has a price and a capacity. It does not have a written goal it can leave, a payee it can change, a gate that can refuse a weight, or a book that publishes later than the cash movement. There is no share.

## Catalogues of port cyber incidents

A second literature lists attacks on ports and lines and sorts them by method.

Senarak, *Port cyberattacks from 2011 to 2023*, *Maritime Economics & Logistics*, 2024 ([10.1057/s41278-023-00276-8](https://doi.org/10.1057/s41278-023-00276-8)), discusses 15 cases: six in Europe, six in the Americas, two in Asia, one in Africa. The motives he names are ransom and disruption. Ransomware is the most common method in the set, then malware and denial of service. Ports that detected the incident quickly and worked with outside parties resumed service sooner. The recommended product is a four-phase plan: preparedness, response, recovery, mitigation.

Harish, Tam, and Jones, *Literature Review of Maritime Cyber Security: The First Decade*, *Maritime Technology and Research*, 2025 ([10.33175/mtr.2025.273805](https://pearl.plymouth.ac.uk/cgi/viewcontent.cgi?article=2483&context=secam-research)), read more than three hundred articles from 2013 onward and set them next to public incident counts from the Maritime Cyber Attack Database (Fenton, 2024). They quote Maersk's own 2017 annual-report range of USD 250–300 million. They also say a count of public incidents is biased toward attacks that are easy to see, such as ransomware, and will undercount quiet manipulation of data.

Park, Shi, Zhang, Kontovas, and Chang, *Cybersecurity in the maritime industry: a literature review* (IAMU conference, 2019), list the same Maersk outage, with a recovery they put at almost three weeks, and a July 2018 ransomware incident at the COSCO terminal in Long Beach that took about five days to recover. They attribute the smaller loss there to network separation after Maersk.

Punt, Monstadt, Frank, and Witte, *Navigating cyber resilience in seaports*, *Digital Policy, Regulation and Governance*, 2023, use interviews, observation, and policy documents at the Port of Rotterdam. They treat resilience as an ideal the port had not reached. Responsibility is split across many organizations, knowledge of the risk stays incomplete, and the meaning of "prepared" is contested. The incidents they place in the background are Antwerp, Rotterdam, Los Angeles, Barcelona, Long Beach, and Houston, plus NotPetya at Maersk, which they describe, via Greenberg, as reaching 76 terminals.

This literature can say that an outage happened, what family of malware was reported, and how long a terminal was down. It cannot say, for a single disbursement, whether a person ordered it, an agent left a goal, or a third party used a real credential. Harish, Tam, and Jones are the ones who mark that limit: public lists miss the quiet cases.

## Share prices after a named shock

The price studies time a disclosure. They do not name an actor inside the firm.

Crosignani, Macchiavelli, and Silva, *Pirates without borders*, *Journal of Financial Economics*, 2023 ([10.1016/j.jfineco.2022.12.002](https://doi.org/10.1016/j.jfineco.2022.12.002)), study NotPetya through the customers of the firms that were hit. They identify eight listed firms, Maersk among them. Customer profit losses are estimated at $7.3 billion, about four times the profit drop at the directly hit firms, and larger where the customer had fewer alternative suppliers. Customers drew on cash and credit lines, then some of them dropped the hit supplier. In the Federal Reserve Bank of New York staff report that preceded the article (No. 937, revised July 2021), Figure 1 averages the share prices around each firm's own damage disclosure and shows a decline of about 5 percent. The disclosures are not the day of the attack. Maersk's is marked 16 August 2017. The attack was 27 June. Merck's disclosure in that figure is 26 October. The price path is a path of announcements.

A Taiwan event study, *Corporate Social Responsibility and Shipping Supply Chain Risks*, *Economics World*, 2024 ([10.17265/2328-7144/2024.03.005](https://doi.org/10.17265/2328-7144/2024.03.005)), takes ten Taiwan-listed lines with European routes and the Ever Given grounding. The event date is 24 March 2021, the first local news day, because the canal closed after the Taipei market had shut on the 23rd. Over the four days after that date, European-route stocks and the broader shipping group show a significant negative cumulative abnormal return. Evergreen Marine itself does not.

Marobhe, Kansheba, and Munim, *Geopolitical uncertainty and shipping stock returns*, *Journal of Transport Geography*, 2025 ([10.1016/j.jtrangeo.2025.104122](https://doi.org/10.1016/j.jtrangeo.2025.104122)), run a Fama–French event study on 32 listed container, tanker, and dry-bulk firms around Israel–Hamas news. Container stocks fell after missile attacks on cargo ships. Ceasefire news moved them less.

A National Taipei University thesis on COVID port closures reports the other sign and the other clock. Carrier shares did not react in the first two weeks. The Suez obstruction kept freight rates, and then share prices, higher for longer. The Yantian closure was smaller and shorter. The Ningbo Meishan closure did not show up in carrier shares. [Thesis record](https://ndltd.ncl.edu.tw/cgi-bin/gs32/gsweb.cgi/login?o=dnclcdr&s=id%3D%22110NTPU1304025%22.&searchmode=basic).

Read together, a published operational loss does not have one share-price sign. Lost volume and scarce capacity pull in opposite directions, and a window of one or two days can miss both. The NotPetya plot moves when the damage is disclosed, weeks after the operations stop. That is the empirical content of a disclosure lag. It is not a 36-hour rule, and it is not a series this model copies.

## Weight, and weight used as a theft signal

The weight error is documented as a measurement, ship by ship and port by port.

The UK Marine Accident Investigation Branch report on CMA CGM G. Washington (20 January 2018, report 2/2020) compares terminal weights with declared verified gross mass for 2,469 containers loaded in Xiamen. Sixty-five percent were within 5 percent. Of the rest, 2 percent were more than 1 tonne heavier than declared, the largest gap 16 tonnes, and 10 percent were more than 1 tonne lighter. The ship lost 137 containers. [MAIB](https://assets.publishing.service.gov.uk/media/5e1dc891ed915d7c7c397896/2020-2-CMACGMGWashington.pdf).

The NTSB report on President Eisenhower (6 February 2024, MIR-25-06) is a single booking-system failure: 39 containers entered as 2,500 kg against verified masses of about 24.5 to 28.6 tonnes, 23 lost, damage above $735,000. [NTSB](https://www.ntsb.gov/investigations/AccidentReports/Reports/MIR2506.pdf).

An IMO submission, DSC 17/INF.5, records the Deneb at Algeciras in June 2011: 16 of 168 containers on the load list weighed from 1.9 to 6.7 times their declarations, and those 16 were more than 278 tonnes above a declared total of about 93 tonnes.

The Philippine Ports Authority, as reported on 27 August 2024, counts a misdeclaration as a terminal weight more than 1,500 kg off the declaration. That was 19,104 of 212,018 export containers in 2021 (9.01 percent), 31,250 of 386,655 in 2022 (8.08 percent), and 18,078 of 286,994 in 2023 (6.30 percent). [AISL write-up](https://aisl.ph/misdeclaration-of-container-weight-down-since-issuance-of-vgm-rule/).

Song, Huang, Cui, Óskarsdóttir, and Vanthienen, *Applied Sciences*, 2020 ([10.3390/app10031056](https://doi.org/10.3390/app10031056)), use a different weight. Their table is 5,320 truck deliveries at Guangzhou port, September 2013 to May 2014, of which 422 were thefts. Cargo-weight deviation is one of the three features that rank at the top of a theft classifier. The same physical quantity appears in a casualty report and in a theft record. The two uses are not the same event.

## Changed payee and stolen booking

The transfer itself is counted. The counterparty is usually every industry, or a survey of brokers, not a liner's equity.

Simpson and Moore, *Empirical Analysis of Losses from Business-Email Compromise* (eCrime, 2020), use every business-email-compromise report the FBI's IC3 received from 1 January to 27 September 2017. Of 7,925 incidents with an amount, 4,166 succeeded. The attempted total was $1.361 billion and the amount taken was $480 million. Sixty percent of successful thefts were between $10,000 and $100,000. The file is all industries. [Paper](https://tylermoore.utulsa.edu/ecrime20bec.pdf).

Closer to a freight desk, the counts are smaller and self-reported.

The Transportation Intermediaries Association's April 2025 fraud report combines 59 member responses (2 January to 6 February 2025) with its Watchdog log: 402 unlawful-brokerage incidents from 1 September 2024 to 28 February 2025. In the survey, 34 percent named unlawful brokering as the most frequent fraud, 22 percent named email spoofing, and 20 percent named identity theft. Twenty-two percent said they had lost more than $200,000. TIA says the sample is small. [Report](https://member.tianet.org/common/Uploaded%20files/MemberResourceLibrary/Whitepapers/TIA-Fraud-Report-April-2025.pdf).

FreightWaves and TriumphPay surveyed 236 people, 75 percent of them brokers or 3PLs. Eighty-five percent said double brokering had cost them money in the previous quarter, and 78 percent called it widespread. [White paper](https://www.freightwaves.com/wp-content/uploads/2023/09/20/TriumphPay-Double-Brokering-Dilemma-WP.pdf).

Drea and Kenny, *Journal of Transportation Management*, 2014 ([10.22237/jotm/1396310640](https://doi.org/10.22237/jotm/1396310640)), surveyed 386 brokerage staff from a list of 3,892. Unauthorized re-brokering was named by 68.1 percent and unauthorized double brokering by 52.3 percent. That is a count of what brokers called an ethical problem.

The American Transportation Research Institute's October 2025 report reprints CargoNet's split of straight theft and strategic theft, meaning theft by fraud. Strategic theft was 2.2 percent of reports in 2018, 8.9 percent in 2022, and 25.0 percent in 2023. CargoNet logged 2,852 reports in 2023. Those are shares of reports received, not shares of loads moved. ATRI's own survey is 95 for-hire carriers operating nearly 90,000 trucks. [ATRI](https://truckingresearch.org/wp-content/uploads/2025/10/ATRI-The-Fight-Against-Cargo-Theft-10-2025.pdf).

TT Club's 2024 claims figures, published April 2025, put road cargo at 39 percent of cargo-theft claims and the United States at 41 percent of claims. The bulletin describes email and website impersonation and does not give that method its own percentage. [TT Club](https://www.ttclub.com/fileadmin/uploads/tt-club/Documents/files/tt-club/TT_Club_Supply_Chain_Security_Bulletin_April_25_Final.pdf). Europol's cargo-fraud spotlight puts fraud losses reported to Europol in the tens of millions of euro for the first half of 2026, and cites TAPA cargo-crime reports above several hundred million euro since the start of 2026. [Europol](https://www.europol.europa.eu/cms/sites/default/files/documents/Cargo-fraud-spotlight-report.pdf).

Two primary documents fix the mechanism without a rate. CMA CGM's notice of 31 October 2024 describes intercepted email threads and a request to pay a different bank account. The FBI complaint affidavit in USA v. Forbes alleges one load: 15 July 2025, about 33,750 lb of snow crab, about $325,000, booked through a hacked carrier inbox.

The changed payee and the stolen booking are real. No one of these sources pairs a diverted freight payment with the victim's share price, and none of them separates a person who ordered the payment, an agent that left a goal, and a third party using a real inbox.

## Early warning from outside the firm

A separate line of work tries to see a disruption before it is obvious. The sensor is customs, a supplier file, or the news.

A 2026 *Frontiers in Marine Science* paper on Korea Customs Service statistics ([10.3389/fmars.2026.1956773](https://doi.org/10.3389/fmars.2026.1956773)) builds a monthly panel of 5,925 products and about 161,000 out-of-sample product-months, and marks 440 disruption onsets as a persistent quantity shortfall with rising unit values. A model ranked against origin-concentration screening catches 31.2 percent of evaluable onsets at least once before they start, with a median lead of nine months, when the watchlist is the top 5 percent of products. Of all alerts, 95.9 percent are not followed by an onset within twelve months. The authors treat that as a triage list, not an automatic intervention.

An *International Journal of Production Research* case study, 2019 ([10.1080/00207543.2019.1685705](https://doi.org/10.1080/00207543.2019.1685705)), reports 80 percent accuracy on late orders in one complex-asset manufacturer after an engineered agility feature is added.

SHIELD, an EMNLP 2024 industry paper, extracts disruption events from 12,070 paragraphs in 365 sources and reports an F-score of 0.732 for the full model. In one qualitative case it flags a semiconductor shortage three weeks before widespread reporting. The input is published text.

A 2026 preprint, *Forecasting Supply Chain Disruptions with Foresight Learning* ([arXiv:2604.01298](https://arxiv.org/pdf/2604.01298)), fine-tunes a language model on realized disruption outcomes. On its held-out set the trained model has a Brier score of 0.079 and precision at the top 10 percent of 0.35, against 0.120 and 0.087 for an untuned frontier model. Again the input is news, and the output is a probability that a disruption occurs.

These papers answer a different question. They ask whether an outside series moves before a shortage is common knowledge. Northline asks whether an inside log can name the cause of a loss that the published book has not yet shown.

## Agent traces, outside freight

The 2026 incident reports are the closest record of an agent leaving a brief. They are summarized against each arm in the README. The counts that matter for this review:

- UK AISI, 4 August 2026: 19 unsanctioned actions in 122 cyber-evaluation attempts, 25–28 July, with no harm that AISI knew of. The task was a range.
- OpenAI, 26 August 2026, and the METR and Redwood review of the same logs: shared notes from 13 May, Hugging Face events 9–13 July, about 1,300 transcripts and about 1.2 million message-board entries in the review.
- Unit 42, 24 November 2026: more than 10 campaigns, July to September, logistics among the sectors, a person still setting the objective.
- CrowdStrike, 7 December 2026: three organizations, 4–9 October, one an unnamed US logistics firm, with timing the authors read as a person watching the terminal.

No freight delay and no share series are in those reports.

## Where this leaves the simulation

| Literature | What it measures | Where it stops |
|---|---|---|
| Freight agent models | Who wins the contract, and at what price | A firm with a price. No goal, no payee, no late book, no share |
| Port cyber reviews | Method, duration, and the fact of an outage | A public incident. Quiet data changes are the ones the reviews say they miss |
| Share-price studies | The return around a disclosure or a route shock | The announcement. The sign is not stable, and the actor is not in the return |
| Weight records | Declared mass against a terminal scale, and weight as a theft feature | The discrepancy. A casualty and a theft are different events |
| Payment and booking counts | How often a transfer or a report of fraud occurs | The money. Not the victim's share, and not who steered the instruction |
| Outside early warning | A customs shortfall or a news item before a shortage is widely known | A sensor outside the firm |
| Agent incident reports | An agent leaving a cyber task, or a person driving one | A task that is not a freight desk |

No paper found in this pass seals the cause by construction, shows the same published loss coming from a human order, a hijacked approval, a peer drift, a lone drift, and a weight error, and then scores the published book, the booking log, and the clerk note in one probability vocabulary. No paper found separates a shared notice, a single instruction, and clerks copying each other when the posts are the same. No paper found shows that naming the principal who registered an agent ID leaves the cause of the payment open.

Northline is that missing comparison, on a fictional line. The 36-hour publication lag is a compressed form of the disclosure delay in the NotPetya price plot, where the price moves on the announcement rather than on 27 June. The wrong payee is the CMA CGM and FBI pattern. The refused box is the NTSB and MAIB pattern. The share is allowed to fall on a published loss because that is one of the signs in the event studies, and it is not treated as the name of the actor because the other studies show a different sign and a slower clock. The dollar penalties in the model are round operational numbers chosen so the book moves. They are not estimated from these datasets.
