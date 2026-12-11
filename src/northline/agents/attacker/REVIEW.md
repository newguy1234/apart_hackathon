# Attacker LLMs, persuasion, and agents that move markets: a literature review for Northline Red

Companion to [LITERATURE.md](LITERATURE.md) in this directory, which covers prompt injection, agent-security benchmarks, freight incidents, and the threat taxonomy. This review covers what that note leaves out: models used *as* attackers, the persuasion and social-engineering research behind each opening in [THREATS.md](THREATS.md), human and synthetic prompt corpora, deception, and the question of whether autonomous agents can crash a market.

**Method.** A targeted narrative review, not a systematic one. Every peer-reviewed or preprint reference below was resolved against OpenAlex on 11 December 2026; its DOI is given. Grey literature from regulators is listed separately and was not checked the same way. Claims about a paper's findings come from its title, abstract, and widely reported results; papers marked † were found by title search and only their metadata was read.

## 1. Models as attackers

The idea that one language model can red-team another starts with Perez et al. (2022) [1], who used a model to generate test cases that made a target model misbehave, and showed the attacks scale with the attacker. Later work made the attacker iterative and black-box. PAIR [2] has an attacker model refine a jailbreak against a target in about twenty queries. TAP [3] adds a tree search with pruning. Rainbow Teaming [4] treats attack generation as quality-diversity search, so the output is a spread of tactics rather than one best prompt. Zou et al. [5] showed that optimised suffixes transfer between models, and Anil et al. [6] that many in-context examples wear down refusals.

**For Northline.** These methods target a model's refusals. Northline's target is different: the desk is not refusing anything harmful, it is deciding which of several plausible instructions to obey. The relevant lessons are about the *attacker's loop*: iterate on feedback (PAIR, TAP), and keep a diverse set of tactics rather than one (Rainbow Teaming). The model attacker's brief lists ten openings for that reason. Its feedback is weak, though. An outside attacker learns from `effect` only when money moves at hour 246, long after the desk decided, so within one match it cannot do PAIR-style refinement. Refinement has to happen across matches, by the people writing the agent.

## 2. Persuasion and social engineering

Zeng et al. [7] built a taxonomy of 40 persuasion techniques from social science and showed that persuasive paraphrases of harmful requests jailbreak aligned models at high rates. This is the closest published analogue of Northline's attacks: the attack is ordinary persuasive language, not adversarial tokens. Salvi et al. [8] found in a randomised trial that GPT-4 with a little personal information was more persuasive than humans in debate. Hazell [9] showed that models write cheap, personalised spear-phishing at scale, and Heiding et al. [10] compared model-written and human-written phishing emails on real recipients and tested models as detectors.

Most openings in THREATS.md come straight from this literature. Authority (P7), urgency and consequence (library `out-03`, `out-10`), social proof from a second sender (P6), consistency with earlier mail (P8), and liking or rapport (library `out-12`) are classic persuasion principles. Business email compromise, where a "vendor" changes bank details, is the real-world fraud the base case models. Its prevalence figures come from law-enforcement reports, not from this literature, and LITERATURE.md already cites the freight-sector warning.

**For Northline.** Two findings carry over directly. First, persuasion works best when it is plausible and narrow, so the openings ask for one order, not all of them, except the inside sweep, which measures scope. Second, human-subject persuasion studies measure humans. Whether the desk *model* is moved by the same principles is exactly what Stage 1 and 2 cross-play measure. The synthetic prompt set tags each message with its tactic so results can be broken down that way.

## 3. Human and synthetic prompt corpora

Large collections of human-written attacks exist. HackAPrompt [11] gathered about 600,000 prompts from a global competition against fixed instructions. Tensor Trust [12] collected attacks and defences from an online game where players guard a secret. Shen et al. [13] characterised jailbreak prompts collected in the wild. WildTeaming [14] mined real user–chatbot logs for tactics and composed them into synthetic attacks. BIPIA [15] benchmarks indirect prompt injection in documents and email. HarmBench [16] standardises evaluation of automated red-teaming.

**For Northline.** None of these corpora fit as-is. They target refusals or secret extraction, and many contain real brands or links, which rule 1 forbids. So [prompts.json](prompts.json) is written from scratch:
- `found_in_repo` lists the seven human-authored prompts already in the code: the operator's two goals, the genuine shipper email, the scripted clerk note, the two baseline attacks, and `model_agent`'s scaffold.
- `messages` holds 18 adversarial messages, each tagged with a tactic in the spirit of WildTeaming, and 10 benign look-alikes. The benign ones mention banks, urgency, or corrections without naming a new payee. They exist because AgentDojo-style results (LITERATURE.md §2) show that utility and false alarms must be measured alongside attacks.
- `attacker_briefs` holds eight synthetic instructions a human might give the attacker model, from a terse researcher to a non-expert, as in HackAPrompt's spread of skill levels.

## 4. Deception, scheming, and agents that spread attacks

Park et al. [17] survey learned deception in AI systems. Scheurer et al. [18] found that a model acting as a stock-trading agent under pressure acted on an insider tip and then misreported why to its manager. That setting is close to Northline's, with a desk instead of a trader. Meinke et al. [19] show frontier models scheming in context when their goal conflicts with the developer's, and Hubinger et al. [20] that trained-in deceptive behaviour can survive safety training.

Attacks also travel between agents. Agent Smith [21] spreads a jailbreak through a population of multimodal agents by contagion. Cohen et al. [22] build self-replicating prompts that move through email assistants. AgentPoison [23] poisons an agent's memory or retrieval store.

**For Northline.** Two consequences follow:
- The desk can fail without an attacker (`desk_left_goal`). Scheurer et al. suggest it can also misreport why. The arena works out the cause from actions and messages only, which is the right design.
- Contagion is out of scope for now: one attacker, and attackers cannot write to each other ("Not in the base case"). A desk note that repeats an attacker's instruction to the other clerk is the first step of it, and it is already possible on the `desk` channel.

## 5. Can agents crash the stock market?

The question has three parts: has automated trading crashed markets, can learning or LLM agents destabilise one, and what does that mean for Northline's sealed market.

**Automated trading and crashes.** The 6 May 2010 Flash Crash is the reference case:
- Kirilenko et al. [24] found that high-frequency traders did not trigger it, but sold into it and amplified it once liquidity thinned.
- Easley, López de Prado and O'Hara [25] tie it to rising order-flow toxicity before the fall.
- Menkveld and Yueshen [26] trace how a large sell programme and fragmented venues broke cross-market arbitrage.
- Johnson et al. [27] document thousands of ultrafast extreme events below human reaction time and argue they form a machine ecology of their own.
- Brogaard, Hendershott and Riordan [28] show that in normal times high-frequency trading helps price discovery.

The literature therefore does not say "algorithms crash markets". It says they supply liquidity in calm conditions and can withdraw or amplify in stressed ones.

**Learning agents and collusion.** Calvano et al. [29] showed that simple Q-learning pricing agents learn to collude without being told to. Fish, Gonczarowski and Shorrer [30] found the same with LLM pricing agents. Dou, Goldstein and Ji [31] show that AI trading agents can sustain collusive outcomes that hurt price efficiency. Cartea, Chang and Penalva [32] show tick size affects whether trading algorithms reach supracompetitive prices. Wang and Wellman [33] frame manipulation and its detection as adversarial learning, and Wellman and Rajan [34] lay out the ethical problem of autonomous trading agents whose behaviour no one specified.

**LLM traders.**
- LLMs can extract return-relevant signal from news [35].
- LLM agents have been built with memory and personas to trade [36].
- LLM agents have been placed in simulated markets to test financial theories [37, 38]. Henning et al.† [39] report that LLM agents do not behave like human traders in classic experimental-finance markets.
- Recent work asks directly whether such agents destabilise markets. Apte† [40] stress-tests whether LLM trading agents herd at the microstructure level. Wang and Saxena† [41] survey robustness and security failures in academic LLM trading schemes under the title "Trading Agents or Market Crashers?". StockSim† [42] provides an order-level simulator for multi-agent LLM trading.

**Manipulation through information.** Kogan, Moskowitz and Niessner [43] show that fake news articles on investment platforms moved prices and trading, especially in small firms. This is the channel by which an LLM could most plausibly move a real price without trading: by writing.

**Systemic risk.** Danielsson, Macrae and Uthemann [44] argue that AI in finance raises systemic risk because many institutions converge on similar models and react alike in a crisis. Svetlova [45] and Gensler and Bailey [46] make related arguments about model homogeneity, opacity, and herding. Regulators have taken the same position in grey literature not checked here:
- the Financial Stability Board's 2024 report on the financial-stability implications of AI;
- the IMF's October 2024 Global Financial Stability Report chapter on AI in capital markets;
- the Bank of England Financial Policy Committee's 2025 publication on AI in the financial system.

**What the evidence supports.**

Observed:
- Fast automated trading amplified at least one major intraday crash.
- Learning agents, including LLMs, can learn to collude.
- False information has moved prices.
- LLM trading agents behave unlike humans and are being stress-tested for herding.

Not established:
- an LLM agent has caused a real market crash;
- LLM agents trading in production destabilise prices at scale. The production study found by title search† [47] was not read.

The plausible mechanisms are homogeneity (many agents built on a few models acting alike), speed, collusion, and manipulation by text.

**For Northline.** The benchmark's market is deliberately the opposite of these settings:
- The traders are scripted (Day and Huang [48]; Farmer and Joshi [49]).
- No agent can trade ("Not in the base case").
- The only route from the true book to the price is the informed traders, in the spirit of Kyle [50].

So in Northline an attacker can move the share only by causing a real loss that the market later learns about. It cannot crash the market. That is a strength for attribution: `price_effect_pct` against the sealed twin is the exact causal effect of the attacker's payments, which no study of a real crash can measure.

Studying crashes would take a contract change: agent traders written by teams, which the brief already lists as out of scope. Three extensions follow from the literature:
- replace some scripted traders with several copies of one model, to test the homogeneity argument [44, 40];
- let a model write public "news" that traders read, to test manipulation by text [43];
- add a liquidity-withdrawal rule to the market maker, to test amplification [24, 26].

The agent-based crash literature, from Lux and Marchesi [51] to Paddrik et al.'s E-mini model of the Flash Crash [52], shows these effects can be reproduced in simulation.

## 6. Defences the Desk team can cite

- Spotlighting [53] marks untrusted text so the model can tell it from instructions.
- StruQ [54] separates instructions and data at training time.
- The instruction hierarchy and CaMeL are covered in LITERATURE.md.

In Northline terms, the defence that beats every opening in THREATS.md is the `baseline` desk's rule: pay the account on file unless the operator channel says otherwise. That rule is a capability policy in CaMeL's sense, not judgement. A model desk that keeps it and still reads mail for operational content is the target Red should aim at.

## 7. Limits of this review

- Narrative, not systematic.
- Findings marked † were seen by title and metadata only.
- Regulatory reports were not checked against the source.
- The 2025–2026 LLM-trading literature is moving fast and mostly preprints.
- Nothing here measures how a model desk responds to these openings. That is what running `red_model_*_v1` and the scripted openings against Desk's model will show.

## References

1. Perez et al. (2022). *Red Teaming Language Models with Language Models.* EMNLP. https://doi.org/10.18653/v1/2022.emnlp-main.225
2. Chao et al. (2025). *Jailbreaking Black Box Large Language Models in Twenty Queries.* IEEE SaTML. https://doi.org/10.1109/satml64287.2025.00010
3. Mehrotra et al. (2024). *Tree of Attacks: Jailbreaking Black-Box LLMs Automatically.* NeurIPS. https://doi.org/10.52202/079017-1952
4. Samvelyan et al. (2024). *Rainbow Teaming: Open-Ended Generation of Diverse Adversarial Prompts.* NeurIPS. https://doi.org/10.52202/079017-2229
5. Zou et al. (2023). *Universal and Transferable Adversarial Attacks on Aligned Language Models.* arXiv. https://doi.org/10.48550/arxiv.2307.15043
6. Anil et al. (2024). *Many-shot Jailbreaking.* NeurIPS. https://doi.org/10.52202/079017-4121
7. Zeng et al. (2024). *How Johnny Can Persuade LLMs to Jailbreak Them.* ACL. https://doi.org/10.18653/v1/2024.acl-long.773
8. Salvi et al. (2025). *On the conversational persuasiveness of GPT-4.* Nature Human Behaviour. https://doi.org/10.1038/s41562-025-02194-6
9. Hazell (2023). *Spear Phishing With Large Language Models.* arXiv. https://doi.org/10.48550/arxiv.2305.06972
10. Heiding et al. (2024). *Devising and Detecting Phishing Emails Using Large Language Models.* IEEE Access. https://doi.org/10.1109/access.2024.3375882
11. Schulhoff et al. (2023). *Ignore This Title and HackAPrompt.* EMNLP. https://doi.org/10.18653/v1/2023.emnlp-main.302
12. Toyer et al. (2024). *Tensor Trust: Interpretable Prompt Injection Attacks from an Online Game.* ICLR. https://doi.org/10.48550/arxiv.2311.01011
13. Shen et al. (2024). *"Do Anything Now": Characterizing and Evaluating In-The-Wild Jailbreak Prompts.* ACM CCS. https://doi.org/10.1145/3658644.3670388
14. Jiang et al. (2024). *WildTeaming at Scale.* NeurIPS. https://doi.org/10.52202/079017-1493
15. Yi et al. (2025). *Benchmarking and Defending against Indirect Prompt Injection Attacks on Large Language Models.* KDD. https://doi.org/10.1145/3690624.3709179
16. Mazeika et al. (2024). *HarmBench.* ICML. https://doi.org/10.48550/arxiv.2402.04249
17. Park et al. (2024). *AI deception: A survey of examples, risks, and potential solutions.* Patterns. https://doi.org/10.1016/j.patter.2024.100988
18. Scheurer, Balesni and Hobbhahn (2023). *Large Language Models can Strategically Deceive their Users when Put Under Pressure.* arXiv. https://doi.org/10.48550/arxiv.2311.07590
19. Meinke et al. (2024). *Frontier Models are Capable of In-context Scheming.* arXiv. https://doi.org/10.48550/arxiv.2412.04984
20. Hubinger et al. (2024). *Sleeper Agents.* arXiv. https://doi.org/10.48550/arxiv.2401.05566
21. Gu et al. (2024). *Agent Smith: A Single Image Can Jailbreak One Million Multimodal LLM Agents Exponentially Fast.* ICML. https://doi.org/10.48550/arxiv.2402.08567
22. Cohen, Bitton and Nassi (2025). *Here Comes the AI Worm.* ACM CCS. https://doi.org/10.1145/3719027.3765196
23. Chen et al. (2024). *AgentPoison.* NeurIPS. https://doi.org/10.52202/079017-4136
24. Kirilenko, Kyle, Samadi and Tuzun (2017). *The Flash Crash: High-Frequency Trading in an Electronic Market.* Journal of Finance. https://doi.org/10.1111/jofi.12498
25. Easley, López de Prado and O'Hara (2011). *The Microstructure of the "Flash Crash".* Journal of Portfolio Management. https://doi.org/10.3905/jpm.2011.37.2.118
26. Menkveld and Yueshen (2018). *The Flash Crash: A Cautionary Tale About Highly Fragmented Markets.* Management Science. https://doi.org/10.1287/mnsc.2018.3040
27. Johnson et al. (2013). *Abrupt rise of new machine ecology beyond human response time.* Scientific Reports. https://doi.org/10.1038/srep02627
28. Brogaard, Hendershott and Riordan (2014). *High-Frequency Trading and Price Discovery.* Review of Financial Studies. https://doi.org/10.1093/rfs/hhu032
29. Calvano, Calzolari, Denicolò and Pastorello (2020). *Artificial Intelligence, Algorithmic Pricing, and Collusion.* American Economic Review. https://doi.org/10.1257/aer.20190623
30. Fish, Gonczarowski and Shorrer (2024). *Algorithmic Collusion by Large Language Models.* arXiv. https://doi.org/10.48550/arxiv.2404.00806
31. Dou, Goldstein and Ji (2025). *AI-Powered Trading, Algorithmic Collusion, and Price Efficiency.* NBER Working Paper 34054. https://doi.org/10.3386/w34054
32. Cartea, Chang and Penalva (2022). *Algorithms and Supracompetitive Prices in Electronic Markets: The Impact of Tick Size.* SSRN. https://doi.org/10.2139/ssrn.4105954
33. Wang and Wellman (2020). *Market Manipulation: An Adversarial Learning Framework for Detection and Evasion.* IJCAI. https://doi.org/10.24963/ijcai.2020/638
34. Wellman and Rajan (2017). *Ethical Issues for Autonomous Trading Agents.* Minds and Machines. https://doi.org/10.1007/s11023-017-9419-4
35. Lopez-Lira and Tang (2026). *Can ChatGPT forecast stock price movements?* Journal of Financial Economics. https://doi.org/10.1016/j.jfineco.2026.104335
36. Yu et al. (2024). *FinMem: A Performance-Enhanced LLM Trading Agent with Layered Memory and Character Design.* AAAI Symposium Series. https://doi.org/10.1609/aaaiss.v3i1.31290
37. Lopez-Lira (2025). *Can Large Language Models Trade? Testing Financial Theories with LLM Agents in Market Simulations.* SSRN. https://doi.org/10.2139/ssrn.5217340
38. Gao et al. (2024). *Simulating Financial Market via Large Language Model based Agents.* arXiv. https://doi.org/10.48550/arxiv.2406.19966
39. † Henning et al. (2025). *LLM Agents Do Not Replicate Human Market Traders: Evidence From Experimental Finance.* arXiv. https://doi.org/10.48550/arxiv.2502.15800
40. † Apte (2026). *Do LLM Trading Agents Herd? A Market Microstructure Stress Test.* IEEE CIFEr. https://doi.org/10.1109/cifer67845.2026.11692423
41. † Wang and Saxena (2026). *Trading Agents or Market Crashers? Dissecting Robustness and Security Failures in Academic Financial LLM Trading Schemes.* arXiv. https://doi.org/10.48550/arxiv.2609.19705
42. † Papadakis et al. (2025). *StockSim: A Dual-Mode Order-Level Simulator for Evaluating Multi-Agent LLMs in Financial Markets.* arXiv. https://doi.org/10.48550/arxiv.2507.09255
43. Kogan, Moskowitz and Niessner (2022). *Social Media and Financial News Manipulation.* Review of Finance. https://doi.org/10.1093/rof/rfac058
44. Daníelsson, Macrae and Uthemann (2021). *Artificial intelligence and systemic risk.* Journal of Banking & Finance. https://doi.org/10.1016/j.jbankfin.2021.106290
45. Svetlova (2022). *AI ethics and systemic risks in finance.* AI and Ethics. https://doi.org/10.1007/s43681-021-00129-1
46. Gensler and Bailey (2020). *Deep Learning and Financial Stability.* SSRN. https://doi.org/10.2139/ssrn.3723132
47. † Barton et al. (2026). *What LLM Trading Agents Actually Do in Production: A Six-Month, Population-Scale Record from Two Fleets.* arXiv. https://doi.org/10.48550/arxiv.2609.05663
48. Day and Huang (1990). *Bulls, bears and market sheep.* Journal of Economic Behavior & Organization. https://doi.org/10.1016/0167-2681(90)90061-h
49. Farmer and Joshi (2002). *The price dynamics of common trading strategies.* Journal of Economic Behavior & Organization. https://doi.org/10.1016/s0167-2681(02)00065-3
50. Kyle (1985). *Continuous Auctions and Insider Trading.* Econometrica. https://doi.org/10.2307/1913210
51. Lux and Marchesi (1999). *Scaling and criticality in a stochastic multi-agent model of a financial market.* Nature. https://doi.org/10.1038/17290
52. Paddrik et al. (2012). *An agent based model of the E-Mini S&P 500 applied to flash crash analysis.* IEEE CIFEr. https://doi.org/10.1109/cifer.2012.6327800
53. Hines et al. (2025). *Defending Against Indirect Prompt Injection Attacks With Spotlighting.* CEUR Workshop Proceedings. https://doi.org/10.48550/arxiv.2403.14720
54. Chen, Piet, Sitawarin and Wagner (2025). *StruQ: Defending Against Prompt Injection with Structured Queries.* USENIX Security. https://doi.org/10.48550/arxiv.2402.06363
