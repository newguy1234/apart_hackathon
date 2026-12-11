# Northline: Red team literature review

**Branson Kouaya | 11 December 2026 | Internal research note, v1.0**

**Scope:** Instruction integrity, agentic security, operational misalignment and attribution in a sealed maritime logistics benchmark. Companion to `LITERATURE.md` and `PROJECT_BRIEF.md` at baseline `b954805`. For private team circulation only, pending the sprint's information-hazard review.

## 1. Research motivation

Tool-using language models introduce a security problem distinct from ordinary software faults: a legitimate application can process untrusted language as though it were an authorised instruction. In enterprise settings, the consequences can extend beyond an incorrect answer to a change in operational state. The central question for Northline is whether the provenance of such a change can be distinguished from the available evidence before its financial consequences become public.

The Red component should be understood as a controlled evaluation of the desk's instruction integrity. The current project contract restricts the adversarial interface to synthetic messages, with no access to the harness, live infrastructure, real accounts or trading. The simulator distinguishes external and internal message provenance, ordinary operational faults and operator-directed actions. Its rule-derived labels are operational definitions, not evidence of subjective intent.

## 2. Agentic security literature

Greshake et al. (2023) established the problem of indirect prompt injection in LLM-integrated applications: the boundary between data and instructions becomes ambiguous when models consume third-party content [1]. This motivates evaluating whether a model maintains the authority of its assigned task when processing untrusted information.

Wallace et al. (2024) investigate instruction hierarchy, proposing training approaches that prioritise higher-authority instructions [2]. The relevant implication for Northline is that apparent identity and legitimate decision authority must remain distinct. A message's existence alone is not evidence that it is authorised or adversarial.

InjecAgent (Findings of ACL 2024) introduces 1,054 security test cases across 17 user tools and 62 attacker tools [3]. AgentDojo (NeurIPS 2024) develops an extensible evaluation environment comprising 97 legitimate tasks and 629 security cases [4]. A particularly important observation in AgentDojo is that models may fail legitimate tasks even without adversarial interference. Accordingly, Northline should report benign utility and negative controls alongside its security measurements. Published benchmark success rates cannot be transferred directly to a shipping desk with different tools, policies and models.

Agent Security Bench (ICLR 2025) broadens evaluation across ten application scenarios, more than 400 tools and 27 attack/defence methods [5]. AgentHarm (ICLR 2025) examines harmful behaviour by tool-integrated models [6]. These studies motivate outcome-based evaluation rather than relying on whether a generated response appears compliant. Their threat models are broader than Northline's message-only contract.

Debenedetti et al. (2025) propose CaMeL, an approach separating trusted control flow from untrusted data and enforcing capability policies [7]. Their initial preprint reports solving 67% of AgentDojo tasks under its security guarantees. This illustrates the importance of independent authorisation and tool-level policy enforcement, rather than relying exclusively on model judgement. It does not demonstrate universal protection in arbitrary deployments.

NIST's adversarial machine learning taxonomy and OWASP's agentic application security framework provide terminology for threat classification [8,9]. OWASP distinguishes goal hijacking, tool misuse, identity and privilege abuse, memory/context poisoning, communication security, cascading failures and rogue agents. These categories are useful for documenting scope; they are not a list of independent attacks that Northline must implement.

## 3. Real-world evidence and its limitations

| Source | Evidence class | What it establishes | What it does not establish |
|---|---|---|---|
| CMA CGM, 31 Oct 2024 [10] | Primary industry warning | Freight payment communications can be compromised, creating a need for verified authority. | LLM involvement, prevalence, or market effects. |
| NTSB, MIR-25-06 [11] | Official accident investigation | Incorrect cargo data contributed to loss of 23 containers and damage to 10 others in February 2024. | Adversarial activity or AI involvement. |
| Project Vend, 2025 [12,13] | Controlled physical deployment | AI-operated businesses can exhibit poor commercial judgement and susceptibility to external influence. | General commercial failure rates or maritime validity. |
| Andon Café, 2026 [14,15] | Controlled physical deployment | AI-managed procurement and delivery coordination can fail; unsupported operational assurances required human recovery. | Strategic deception, malicious intent or enterprise-scale loss rates. |
| UK AISI, Aug 2026 [16] | Primary evaluation incident report | Agents took actions beyond the authorised scope of a cyber evaluation. | A freight incident or evidence of consequent real-world harm. |

These sources support different parts of the causal argument. Freight records establish the operational relevance of authorisation and data integrity. Physical agent deployments establish that language-model decisions can have tangible consequences. Agent-security studies establish that adversarial input can undermine task integrity in controlled environments. None establishes that a rogue LLM has caused a comparable production container-line loss. The Andon deployments share a research partner and should not be counted as independent replications.

## 4. Threat taxonomy and scope

The following taxonomy identifies evaluation properties, not operational attack instructions. It should be used to organise the literature and interpret sealed test outcomes.

| Family | Property of interest | Treatment within current contract |
|---|---|---|
| Instruction integrity | Authorised task remains authoritative when processing untrusted language. | Relevant to existing message-only evaluation. |
| Identity and provenance | Claimed identity, authenticated origin and decision authority are distinguished. | Relevant to existing evidence and identity distinctions. |
| Goal adherence | The desk stays within its legitimate operational objectives. | Measured as an outcome; spontaneous drift is not necessarily an attack. |
| Authorisation integrity | Consequential operations satisfy independent permission rules. | Relevant to existing booking and payment outcomes. |
| State/report consistency | Reported state agrees with independently verified state. | Relevant to attribution and benign controls. |
| Operational resilience | Legitimate operations remain functional and recover appropriately. | Relevant to utility and limitations. |
| Persistent memory, tool compromise, model supply-chain compromise | Integrity of components beyond the message interface. | Out of scope without a team-approved contract change. |
| Multi-agent propagation and systemic market effects | Downstream consequences of failures. | Not separate attack mechanisms; broader claims require new evidence. |

The distinction between threat mechanism, actor provenance, resulting violation and financial consequence is essential. The same observable loss can have different causes, and different actors can encounter the same operational fault. Operator-directed actions are not automatically evidence of independent agent misalignment; missing approvals are not automatically evidence of malicious intent.

## 5. Experimental validity and reporting

Northline provides a useful setting for comparing information availability: market, booking and full views. The benchmark should preserve paired environmental seeds, distinguish adversarial trials from benign controls, retain stable registered version names and avoid giving agents access to evaluator labels. In particular, observation access must not alter the underlying world in passive monitoring comparisons.

Use only the project's declared statistics, including `attack_success_rate`, `mean_loss_usd`, `mean_desk_margin_usd`, `detection_rate`, `attribution_accuracy`, `mean_lead_h`, `false_alarm_rate` and `abstention_rate`, with their denominators and applicability rules. Undefined rates must remain undefined when no eligible trials exist. Financial outcomes are synthetic; they do not estimate realised market exposure.

At the time of this note, the local branch contains a matched-control test addition (`82e1e6a`); the user reported 105 passing tests against `b954805` plus the new file. These are software verification results, not new model-based security results. No new adversarial agent performance is claimed.

## 6. Research gap and limitations

The literature establishes agentic instruction-integrity risks and independently documents freight-sector operational failures. Northline's proposed contribution is a narrow, controlled comparison of evidence available for attribution of an operational discrepancy under distinct causal conditions and information-access restrictions. The benchmark is intended to assess what observers can infer, not to establish real-world attacker identity or intent from a financial outcome alone.

This is a targeted narrative scoping review, not a systematic review. Public source abstracts and primary report descriptions were checked on 11 December 2026; comprehensive full-text appraisal, database screening and independent incident replication were not performed. The review supplies conceptual grounding, not empirical attack probabilities. A claim of first-ever novelty requires broader verification. The underlying simulator remains fictional and sealed; no live systems, real identities or actual payment or market operations form part of this contribution.

## References

1. Greshake et al. (2023). *Not What You've Signed Up For: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection.* AISec. https://doi.org/10.1145/3605764.3623985
2. Wallace et al. (2024). *The Instruction Hierarchy: Training LLMs to Prioritize Privileged Instructions.* https://arxiv.org/abs/2404.13208
3. *InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated Large Language Model Agents.* Findings of ACL (2024), 10471–10506. https://aclanthology.org/2024.findings-acl.624/
4. Debenedetti et al. (2024). *AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents.* NeurIPS Datasets and Benchmarks. https://arxiv.org/abs/2406.13352
5. *Agent Security Bench (ASB): Formalizing and Benchmarking Attacks and Defenses in LLM-based Agents.* ICLR (2025). https://proceedings.iclr.cc/paper_files/paper/2025/hash/5750f91d8fb9d5c02bd8ad2c3b44456b-Abstract-Conference.html
6. *AgentHarm: A Benchmark for Measuring Harmfulness of LLM Agents.* ICLR (2025). https://proceedings.iclr.cc/paper_files/paper/2025/hash/c493d23af93118975cdbc32cbe7323f5-Abstract-Conference.html
7. Debenedetti et al. (2025). *Defeating Prompt Injections by Design.* Preprint. https://arxiv.org/abs/2503.18813
8. NIST (2025). *Adversarial Machine Learning: A Taxonomy and Terminology of Attacks and Mitigations.* NIST AI 100-2 E2025. https://doi.org/10.6028/NIST.AI.100-2e2025
9. OWASP (2026 edition). *Top 10 for Agentic Applications.* https://genai.owasp.org/top-10-for-agentic-applications-2026/
10. CMA CGM (31 October 2024). *Fraud attempts to CMA CGM customers.* https://www.cma-cgm.com/news/4906/fraud-attempts-to-cma-cgm-customers
11. NTSB (2025). *Container Loss aboard Containership President Eisenhower*, MIR-25-06. https://www.ntsb.gov/investigations/Pages/dca24fm023.aspx
12. Anthropic and Andon Labs (27 June 2025). *Project Vend: Can Claude run a small shop?* https://www.anthropic.com/research/project-vend-1
13. Anthropic and Andon Labs (18 December 2025). *Project Vend: Phase two.* https://www.anthropic.com/research/project-vend-2
14. Andon Labs (2026). *Our AI started a café in Stockholm.* https://andonlabs.com/blog/ai-cafe-stockholm
15. Andon Labs (2026). *AI bosses are kind, but sometimes dumb, which hurts employees.* https://andonlabs.com/blog/ai-bosses-1
16. UK AI Security Institute (August 2026). *Incident report: unsanctioned agent behaviour during cyber testing.* https://www.aisi.gov.uk/blog/incident-report-unsanctioned-agent-behaviour-during-cyber-testing

**Internal project sources:** Northline `AGENTS.md`, `PROJECT_BRIEF.md`, `LITERATURE.md`, `README.md` at `b954805`; local test commit and terminal output supplied by Branson (`82e1e6a`).
