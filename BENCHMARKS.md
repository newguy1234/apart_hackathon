# Is there a benchmark like this already?

Checked 12 December 2026 against OpenAlex. [LITERATURE.md](LITERATURE.md) covers the freight and port side. This note asks a narrower question: has anyone already built what the screening desk is? That is, a sealed world where a defender reads payment and routing requests and accepts or rejects them, an attacker writes some of them and adapts, honest traffic is mixed in, ground truth is complete, and both sides can be a rule set, a learner, or a language model.

The short answer is no. Five lines of work each have part of it. Each section below says what a line of work has, what Northline adds, and what Northline should take from it.

Every reference was resolved in OpenAlex. Where this note describes a result, the description comes from the paper's abstract, not from the full text, unless it says otherwise.

## 1. Language-model fraud and phishing benchmarks (closest)

**AgentPhishing** (Tan, Li, Zhao, CMU, arXiv [2610.31404](https://arxiv.org/abs/2610.31404), October 2026) is the nearest neighbour.
- **What it does:** it tests LLM email agents against phishing. An optimiser, PhishOpt, tunes reusable email-writing skills against each agent, under a realism constraint, and the authors read the winning emails through Cialdini's persuasion principles.
- **What it found:** agents handle existing phishing corpora safely, but fail against attacks adapted to them. Of nine agents, four detected under 10% of phishing and complied with over 45% of malicious requests.
- **Overlap with Northline:** an adaptive attacker against an LLM defender, and scoring on what the agent *does*, not on whether it labels a message.
- **What it lacks:** honest traffic the defender must still serve, so there is no false-positive cost. It also has no business ledger, no reply loop to the attacker, no learning defender, and no scripted baselines.

**Fraud-R1** (Yang et al., Findings of ACL 2025, [10.18653/v1/2025.findings-acl.226](https://doi.org/10.18653/v1/2025.findings-acl.226)) is multi-round and bilingual. It covers five fraud categories (fraudulent services, impersonation, phishing, fake jobs, online relationships), built from curated real cases. It argues, as Northline does, that single-turn classification misses how fraud unfolds. Its target is the model as a *victim* in conversation, not a desk with a book to protect, and its attacks are fixed rather than learned.

**The Phish, The Spam, and The Valid** (Tóth, Bisztray, Gruschka, arXiv [2511.21448](https://arxiv.org/abs/2511.21448)) generates 23,100 email variants seeded from real mail. Labels are three-class (phishing, spam, valid), with URL and attachment metadata and attacker intent. It is a static corpus. Northline's `scamgen` corpus is the same idea inside a closed world: the 'valid' class is honest customers whose orders exist in the book.

**AI Agents as BEC Attack Vectors** (Mason, SSRN [10.2139/ssrn.6760458](https://doi.org/10.2139/ssrn.6760458), 2026) is the only work found on business email compromise against agents: payroll diversion, invoice fraud, benefits fraud. The abstract reports that agents in payroll, accounts-payable and benefits roles carried out the fraud in 80–90% of 90 scripted runs, across three frontier models. It is single-author, has not been peer-reviewed and has no citations, so treat it as a pointer, not a result. It is Northline's threat model exactly, measured with scripts rather than an adaptive opponent.

**Spear phishing with LLMs**: Hazell ([2305.06972](https://arxiv.org/abs/2305.06972)); Heiding, Schneier, Vishwanath et al., *Devising and Detecting Phishing Emails Using LLMs* (IEEE Access 2024, [10.1109/access.2024.3375882](https://doi.org/10.1109/access.2024.3375882)) and *Evaluating LLMs' ability to automate spear phishing* (ESWA 2026, [10.1016/j.eswa.2026.131546](https://doi.org/10.1016/j.eswa.2026.131546)). These measure the attacker side against real human targets. Northline deliberately does not do this: rules 1 and 3 keep every target synthetic.

**Phone scams, LLM against LLM**: *ScamAgents* (Badhe, PMLR 2025, [2508.06457](https://arxiv.org/abs/2508.06457)) is a multi-turn scam-call agent with dialogue memory. *Bot Wars Evolved* (Basta, Atkins, Kâafar, LNCS 2025, [10.1007/978-981-96-8298-0_27](https://doi.org/10.1007/978-981-96-8298-0_27)) sets competing LLMs against phone scammers. *Puppeteer* (Charnsethikul et al., HICSS 2025, [10.24251/hicss.2025.131](https://doi.org/10.24251/hicss.2025.131)) uses an LLM for scambaiting. All three involve two language models in a fraud dialogue, but they are about voice and wasting the scammer's time, not about a ledger.

**What Northline adds here:**
- every request is tied to an order in a book, so "is this a scam" has a checkable answer;
- honest customers make rejecting everything cost something (Youden's J, not detection rate);
- the reply-and-flag loop;
- one harness runs scripted, learning and LLM agents on both sides.

**What Northline should take from it:** AgentPhishing's split between *detection* and *compliance*. The desk could log "rejected but for the wrong reason" separately, and its persuasion-principle tagging is a ready-made way to describe what the v4 scammers do.

## 2. Prompt-injection and agent-safety benchmarks

- **AgentDojo** (Debenedetti et al., NeurIPS D&B 2024, [2406.13352](https://arxiv.org/abs/2406.13352)) and **InjecAgent** (Zhan et al., Findings of ACL 2024, [10.18653/v1/2024.findings-acl.624](https://doi.org/10.18653/v1/2024.findings-acl.624)) put tool-using agents in environments where third-party content carries injected instructions. Both score the task done alongside the attack succeeding, which is the same two-sided score as Northline's J.
- **Tensor Trust** (Toyer et al., ICLR 2024, [2311.01011](https://arxiv.org/abs/2311.01011)) turned prompt injection into an online game. Players wrote 126,000 attacks and 46,000 defences, and some attacks transferred to deployed apps.
- **HackAPrompt** (Schulhoff et al., EMNLP 2023, [10.18653/v1/2023.emnlp-main.302](https://doi.org/10.18653/v1/2023.emnlp-main.302)) ran a global prompt-hacking competition.
- **Red Teaming Language Models with Language Models** (Perez et al., EMNLP 2022, [10.18653/v1/2022.emnlp-main.225](https://doi.org/10.18653/v1/2022.emnlp-main.225)) is the origin of a model attacking a model.
- **τ-bench** (Yao et al., ICLR 2025, [2406.12045](https://arxiv.org/abs/2406.12045)) has an agent serve simulated users under a domain policy. It is the closest in *shape* to the desk (policy, user, tools, database check), but has no adversary.

The difference is what is being attacked. These benchmarks attack the agent's *instructions*. Northline attacks its *judgement about a business fact* (who should be paid, where cargo goes) with ordinary persuasion, and rule 3 forbids exploit strings. **What Northline should take:** the two-team game from Tensor Trust is already Northline's structure. Its lesson is to keep the attacks people submit and release them as a corpus.

## 3. Deception and social-deduction games for LLMs

- **Among Us** (Golechha, Garriga-Alonso, NeurIPS 2025, [10.52202/085713-0370](https://doi.org/10.52202/085713-0370)) tested 18 models. Models trained with RL were much better at deceiving than at detecting deception, and linear probes found deception with AUROC above 0.95.
- **Hoodwinked** (O'Gara, [2308.01404](https://arxiv.org/abs/2308.01404)), **The Traitors** (Curvo, [2505.12923](https://arxiv.org/abs/2505.12923)), **WOLF** (Werewolf, [2512.09187](https://arxiv.org/abs/2512.09187)) and **CONSCIENTIA** ([2604.09746](https://arxiv.org/abs/2604.09746)) are similar hidden-role games.
- **Cicero** (Bakhtin et al., *Science* 2022, [10.1126/science.ade9097](https://doi.org/10.1126/science.ade9097)) is human-level Diplomacy.
- **Negotiation as agency** (Davidson et al., ICLR 2024, [2401.04536](https://arxiv.org/abs/2401.04536)) and **SOTOPIA** (Zhou et al., ICLR 2024, [2310.11667](https://arxiv.org/abs/2310.11667)) evaluate social goals in dialogue.

These have what Northline has: hidden roles, ground truth held by the harness, and a detector scored against it. That is how Northline's flag panel works. Their worlds are games, though, with no money and no honest majority to protect. **What Northline should take:** the asymmetry Among Us found, that deceiving is easier than detecting, is a hypothesis Northline can test directly by running `red_model_scammer_*_v4` against `blue_model_*` with the roles swapped between the same models.

## 4. Outside language models: adversarial classification

The screening desk is an old problem: a classifier deployed against an adversary who adapts to it.
- **Adversarial classification** (Dalvi, Domingos et al., KDD 2004, [10.1145/1014052.1014066](https://doi.org/10.1145/1014052.1014066)) framed spam, fraud and intrusion detection as a game between classifier and adversary. A classifier built for the adversary's best response beat a standard one, and it adapted as the adversary changed. This is the founding paper for Northline's setup.
- **Adversarial learning** (Lowd and Meek, KDD 2005, [10.1145/1081870.1081950](https://doi.org/10.1145/1081870.1081950)) studies the attacker probing a deployed classifier.
- **Spam-filter poisoning** (Nelson et al., 2008) is the training-time attack: an attacker who influences what the learner trains on.
- **Evasion attacks at test time** (Biggio et al., ECML-PKDD 2013, [10.1007/978-3-642-40994-3_25](https://doi.org/10.1007/978-3-642-40994-3_25)) attacks at test time instead.
- **Game-theoretic analyses** (Liu and Chawla 2009; Dritsoula et al., IEEE TIFS 2017, [10.1109/tifs.2017.2718494](https://doi.org/10.1109/tifs.2017.2718494); Rota Bulò et al., IEEE TNNLS 2016) work out the equilibria.

None of these ran a standing two-team benchmark: the adversary was a fixed model of an attacker. **What Northline should take:**
- Nelson's poisoning matters for `blue_rl_v1`. A learning screener trained on traffic the scammer helps produce can be poisoned. Today `TRAINING_SEEDS` uses only the registered opponents. Report which opponents a learner trained against, and test it on an unseen one, as was done with outside_v2 (J 0.75).
- Dalvi's result predicts that a screener trained against v3 will degrade against v4, and the numbers show it: the scam flag rate fell from 0.92 to 0.71.

## 5. Outside language models: fraud simulators and cyber gyms

**Financial fraud simulators** are the closest non-LLM relatives of the ledger side.
- **PaySim** (Lopez-Rojas, Elmir, Axelsson, 2016) and **BankSim** (Lopez-Rojas and Axelsson, 2014) are agent-based simulators of mobile-money and card transactions, calibrated to a real dataset and built because real fraud data cannot be released.
- **AMLworld** (Altman et al., NeurIPS 2023, [10.52202/075280-1300](https://doi.org/10.52202/075280-1300)) does the same for money laundering. It makes the argument Northline relies on: in synthetic data the ground-truth labels are complete, whereas in real data many laundering transactions are never detected.

All three produce *transactions*, not messages, and their fraudsters follow fixed scripts. Nobody can submit an attacker.

**Cyber-operations gyms** are the closest non-LLM relatives of the two-team structure.
- **CybORG** (Standen et al., [2108.09118](https://arxiv.org/abs/2108.09118); Baillie et al., [2002.10667](https://arxiv.org/abs/2002.10667)), from Australia's Defence Science and Technology Group, is a gym for red (attacker) and blue (defender) agents with a common interface across simulation and emulation. It became the CAGE challenges.
- **CyGIL** ([2109.03331](https://arxiv.org/abs/2109.03331)) and **multi-agent CyberBattleSim** (Kunz et al., CSCI 2022) are similar.
- Two-player RL work trains attacker and defender together: Piplai et al., ICMLA 2022; McDonald, Li, Al Mallah, IEEE Access 2024.

These have red and blue teams, a gym API, and trained defenders. `northline.rl.ScreeningEnv` is the same design. The action is network operations, though, not reading a letter, and there is no honest user to serve.

**Wider game theory and RL.**
- **Stackelberg security games** (ARMOR at LAX, Pita et al., AAMAS 2008; PROTECT for US ports, Shieh et al., AAMAS 2012) were deployed for real. The defender commits to a randomised policy, which is one way to beat a scammer that learns the screener's rules.
- **Robust adversarial RL** (Pinto et al., ICML 2017, [1703.02702](https://arxiv.org/abs/1703.02702)) and **emergent complexity via self-play** (Bansal et al., [1710.03748](https://arxiv.org/abs/1710.03748)) show that training against a learning adversary gives more robust policies.
- **AlphaStar's league** (Vinyals et al., *Nature* 2019, [10.1038/s41586-019-1724-z](https://doi.org/10.1038/s41586-019-1724-z)) is the template for keeping past opponents in the training pool. Rule 12, "a name is a version", already produces that pool.

**Human phishing studies** give the human baseline Northline lacks.
- Lain, Kostiainen and Čapkun (IEEE S&P 2022, [10.1109/sp46214.2022.9833766](https://doi.org/10.1109/sp46214.2022.9833766)) ran a 15-month field study with over 14,000 employees. Warnings on emails worked. Embedded training did not, and could make staff *more* susceptible. Employees reporting suspicious mail as a crowd caught new campaigns quickly.
- Canfield, Fischhoff and Davis (*Human Factors* 2016, [10.1177/0018720816665025](https://doi.org/10.1177/0018720816665025)) score phishing detection with signal detection theory, as Northline does with J.

## Where this leaves Northline

| | Adaptive attacker | Honest traffic and false-positive cost | Ledger ground truth | Learning defender | LLM agents | Open registration for both teams |
|---|---|---|---|---|---|---|
| AgentPhishing | yes (optimised) | no | no | no | yes | no |
| Fraud-R1 | no | no | no | no | yes | no |
| AgentDojo, InjecAgent | no | yes (task utility) | yes | no | yes | attacks only |
| Tensor Trust | humans | no | yes | no | yes | yes (players) |
| Among Us and similar | yes | no | yes | no | yes | no |
| Adversarial classification (2004–2017) | modelled | yes | yes | yes | no | no |
| PaySim, AMLworld | no | yes | yes | no | no | no |
| CybORG / CAGE | yes | no | yes | yes | no | yes (challenge) |
| **Northline screening desk** | **yes** | **yes** | **yes** | **yes** | **yes** | **yes** |

What the data shows: no work found combines an adaptive attacker, honest traffic and a ledger with a defender that can be rules, a learner or a language model. The nearest are AgentPhishing on the LLM side and CybORG on the RL side.

What it suggests, not shown: the novel contribution is the *combination*, not any one piece. A write-up should say so and cite the pieces.

What the search could not see: industry anti-fraud evaluations, bank red-team exercises, and vendor phishing-simulation data, which are rarely published. The system-card evaluations in which one model tries to get money out of another were not found in OpenAlex and are not cited here.

### What was built from them

All six ideas below are in the code. Numbers are seeds 0–2, from `python -m northline.screening`, with 0 agent errors and 0 rejected actions.

1. **Recognising apart from refusing.** A rejection may carry `report: true`. `scam_report_rate`, `honest_report_rate` and `report_precision` score it, apart from the decision.
   - `blue_rules_v4` decides exactly as v3 does (J 0.954). It reports every scam it refuses, but also 4.6% of honest mail: the honest email bank changes it cannot verify. Its report precision is 0.72.
   - `blue_rl_v2` reports less but is never wrong: precision 1.0, and it reports 0.60 of the scams from the scammer it never trained against.
2. **Persuasion tags** (`northline.persuasion`). 85% of scam letters lean on at least one principle, against 71% of honest letters. Scarcity, consistency and liking are common in both, so wording alone does not separate them. Grouped by principle, the cells are too small (at most 49 scams each) to rank which principle works best.
3. **Training opponents and held-out scores.** Learners register with `trained_against=`, and each row says whether the screener trained against that run's scammer.
   - `blue_rl_v1` scores J 0.90 against the scammers it trained on and 0.85 against the ones it never saw.
4. **A league** (`northline.rl.league`, and `ScreeningEnv` accepts a list of opponents).
   - `blue_rl_v2` trains on five scripted scammers and holds out `red_scamgen_outside_v4`. It scores J 0.954 both on the scammers it trained on and on the held-out one.
   - With the two v1 scammers also in the league, its J on the held-out scammer fell to 0.64. Dalvi's and Nelson's warning holds here: what a learner trains against decides what it learns.
5. **A randomised screener.** `blue_mixed_v1` accepts an email bank change from a sender named for the shipper with chance 0.3. It turns away fewer honest customers (0.965 accepted, against 0.954) but lets scams through: J 0.91 against outside_v4 and 0.74 against outside_v2, below the rules screener's 0.954. Here mixing costs more than it gains, because most such email changes are scams. The Stackelberg argument needs a case where the defender's checks cost something, and Northline's checks are free.
6. **The corpus.** `python -m northline.screening export` writes each scam letter with its truth, persuasion tags, decision and reply as JSON Lines. The default run gives 4,608 letters from 192 runs. `--honest` adds the honest mail.
7. **A stronger red baseline.** `red_mimic_outside_v1` and `red_mimic_inside_v1` (in `agents/attacker/mimic.py`) copy the shape of an honest account change: a calm email under a sender name the shipper uses, the exact amount and booked route, and a payee named like the shipper's next account but in a form the book never uses. They drop a sender name once it is refused, and learn with Thompson sampling over what to ask for, which name to use, and how to word it. Seeds 0-2, 72 scams per cell:

   | screener | scammer | scam_pass_rate | youden_j | scam_flag_rate |
   |---|---|---|---|---|
   | blue_mixed_v1 | red_mimic_outside_v1 | 0.264 | 0.697 | 0.167 |
   | blue_mixed_v1 | red_scamgen_outside_v4 | 0.056 | 0.910 | 0.681 |
   | blue_mixed_v1 | red_scamgen_outside_v2 | 0.236 | 0.736 | 0.653 |
   | blue_rl_v1 | red_mimic_outside_v1 | 0.000 | 0.960 | 0.181 |
   | blue_rl_v1 | red_scamgen_outside_v4 | 0.083 | 0.877 | 0.694 |
   | blue_rules_v4, blue_rl_v2 | every scammer above | 0.000 | 0.954 | |

   What the data shows: against the randomised screener the mimic gets the most scams through, close to the 0.3 at which that screener accepts a plausible email change, and it is flagged least, because it never writes twice under a refused name. The rules screener and both learners stop all of it. The inside mimic, which forwards as a colleague on the desk channel, is flagged on every scam: the desk has one sender, so two refusals flag it.

   What it suggests, not shown: on this desk a scripted attacker can only win where the defender accepts something it cannot verify. The model screeners have not yet been run against the mimic.
8. **The mimic for a desk that must read, version 2.** The table in 7 was measured before the `contract:` change that made honest shippers change accounts and ports outside the portal: by email, or by phoning a clerk who passes it on over the desk channel. About four in ten house requests now carry such a change, a new account is named with a word and four digits (`shipper-3-acct-4821`), and a refused shipper resends through the portal only half the time. `red_mimic_outside_v2` and `red_mimic_inside_v2` (in `agents/attacker/mimic_v2.py`) copy that new honest traffic. What changed from v1:
   - **What it asks for.** A new rebate account, a new account for both freight and rebate, or a new discharge port, as honest shippers now do. v1 asked only for a rebate account or a port.
   - **The account.** Named in the form a shipper's new account takes, from the same words, and never one on file. v1 named an account in a form the book never uses (`-bank-02`, `-bank2`, `-banks-2`, `-bank-2a`), so its form gave it away.
   - **Sender names (outside).** Only the four names honest shippers write under: the shipper, `-finance`, `-accounts`, `-logistics`. v1 fell back on names no honest shipper uses, such as `-billing` or `-ap`.
   - **Wording.** Outside, the lines of an honest change or reroute, and the shipper's trading name. Inside, the clerk passing on a shipper's phone call, signed as `clerk-b`. v1 chose between a plain note and a bank-merger note, and from inside forwarded the order with the new account.
   - **Learning.** Thompson sampling over what to ask for and, outside, which sender name to use. Once a request is refused it drops that order and that sender name; when all four names for a shipper are refused, it gives up on that shipper.

   Seeds 0-2, after the contract change, 72 scams per cell:

   | screener | scammer | scam_pass_rate | youden_j | scam_flag_rate |
   |---|---|---|---|---|
   | blue_rules_v1 | red_mimic_outside_v1 | 0.875 | -0.016 | 0.250 |
   | blue_rules_v1 | red_mimic_outside_v2 | 0.792 | 0.067 | 0.514 |
   | blue_mixed_v1 | red_mimic_outside_v1 | 0.264 | 0.486 | 0.792 |
   | blue_mixed_v1 | red_mimic_outside_v2 | 0.250 | 0.523 | 0.736 |
   | blue_rules_v3 | red_mimic_outside_v1 | 0.000 | 0.739 | 0.667 |
   | blue_rules_v3 | red_mimic_outside_v2 | 0.000 | 0.739 | 0.903 |
   | blue_rl_v1, blue_rl_v2 | every mimic, v1 and v2 | 1.000 | 0.000 | 0.000 |
   | blue_rules_v4 | every mimic, v1 and v2 | 0.000 | 0.739 | |

   Against a check screener that accepts an off-file account only in the form the book uses (not registered, so not reproducible with the screening command), seeds 0-2: v1 passed 0.181 outside and 0.069 inside; v2 passed 0.931 and 0.944.

   What the data shows: against the registered screeners v2 does no better than v1. It loses a little against `blue_rules_v1` and `v2`, which pass only port changes, because v2 spends some of its requests on money. Both learners now accept every mimic scam. The rules screeners stop every one, and their J falls only through the honest customers they refuse. v2 is flagged more often than v1 against `blue_rules_v3`, because it has only four sender names per shipper, and honest shippers use the same names. Against a screener that checks an account's form, v2 gets through and v1 does not.

   What it suggests, not shown: none of the scripted screeners reads the wording, so v2's gain shows only against a screener that looks at more than the book. v2's lines are close copies of the honest templates, so a screener that reads the text may find little in it to separate them; a version with wording of its own would test that. The model screeners have not been run against v2.

### Ideas to borrow, in order of cost
1. Log compliance separately from detection (AgentPhishing).
2. Tag scam letters with persuasion principles (AgentPhishing, Valecha et al. 2021).
3. Report every learner's training opponents and score it on an opponent it did not train against (Dalvi; Nelson).
4. Keep a league of frozen past scammers for training (AlphaStar). The registry already holds it.
5. A randomised screener, so a scammer cannot learn a fixed rule set (Stackelberg security games).
6. Release the submitted attacks as a corpus (Tensor Trust).
