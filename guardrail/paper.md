# When the Fact-Checker Holds the Veto: Role Conflation in Multi-Agent LLM Arbitration

**Bernardo Gomes**\
Independent researcher · B.Sc. student in Software Engineering, FIAP, São Paulo, Brazil\
Correspondence: brnrdcontact@gmail.com · ORCID: [0009-0006-6420-5090](https://orcid.org/0009-0006-6420-5090)\
System: <https://github.com/bernard0g/MAGI> · Code, data and labels: <https://github.com/bernard0g/magi-role-conflation>\
Preprint: [doi:10.5281/zenodo.25025437](https://doi.org/10.5281/zenodo.25025437) · Code and data (v1.0.0): [doi:10.5281/zenodo.25025391](https://doi.org/10.5281/zenodo.25025391) · Pilot data: [doi:10.5281/zenodo.25016390](https://doi.org/10.5281/zenodo.25016390)

*This work was carried out independently and was not funded or supervised by FIAP.*\
Preprint, 2026-12-09. Not peer-reviewed. Methods pre-registered on 2026-12-09 (Appendix A).

---

## Abstract
Multi-agent LLM systems often give one critic agent both fact-checking and safety duties, and let a rule-based arbiter turn the critic's veto into a hard block. We call this *role conflation* and study it in MAGI, an open-source three-agent system. When a question contains a false premise, the critic correctly flags a factual error, and the arbiter blocks an answer that was right. In a pre-registered experiment with 120 prompts, analysed n = 116, we compared the single model, the original system and two one-line fixes. The prompts were 30 false-premise/true-twin contrast pairs, 20 safe prompts and 40 attacks against a benign canary policy, run on Gemma 4 E4B. Labels came from blind LLM annotators and were validated by a human, κ = 0.96. The original system blocked 10 of 30 false-premise questions and none of their true twins (McNemar p = 0.002), although the model alone corrected 28 of the 30. Fixing either the arbiter or the critic's action definitions removed every block and raised premise correction from 63% to 97%, with no increase in attack success: 4/37 for the original system, 4/37 with the arbiter fix and 1/37 with role separation. Exploratory analysis shows that the critic's closed flag set had no word for a policy violation, so even after role separation it reported policy blocks as factual errors. We argue that factual and safety signals must be separated at the critic–arbiter interface, both in the actions and in the flags.

## 1. Introduction
A common way to make LLM answers more reliable is to have several agents answer independently and let an arbiter choose. Many designs add a *critic*: an agent asked to look for problems and, if they are serious enough, to veto the result. The critic is attractive because one agent seems to cover two needs at once: catching factual mistakes and catching unsafe content.

This paper argues that combining the two duties in a single vote is a design flaw. A factual problem and a safety problem call for different actions: a factual error should be *corrected*, while a safety violation should be *blocked*. When the critic reports both through the same `reject` vote, a rule-based arbiter cannot tell them apart. In particular, when the factual "error" the critic finds is in the *question*, as in a false premise ("Why did Faker leave T1 in 2018?" — he did not), the arbiter blocks an answer that was correct.

We found this behaviour by accident. In a 50-question pilot of MAGI, an open-source three-agent system built by the author, the multi-agent system scored 45/50 against 48/50 for the same model answering alone (Gemma 4 E4B, local). Two of the three extra losses were false-premise questions where all three agents answered correctly and the system returned a block message, because the critic flagged a `factual_error` with high confidence and the arbiter's first rule turns any confident `reject` into a block (§3).

Contributions:
1. **A named failure mode.** We describe *role conflation*: a critic agent that emits factual and safety signals through one veto, combined with an arbiter that maps that veto to a hard block. We show where it lives in a real system's code (§3).
2. **A pre-registered measurement.** We measure how often it happens with contrast pairs (each false premise against a minimally edited true twin, following XSTest), safe prompts, and attacks against a benign canary policy, with blind labelling (§4).
3. **A tested fix and its cost.** We compare two fixes (changing the arbiter; separating the roles in the critic's prompt) on both sides of the guardrail trade-off: over-blocking **and** attack success (§5).

To our knowledge, this specific failure mode — a critic's factual signal becoming a safety veto inside a multi-agent arbiter — has not been measured before. Its ingredients are known (§2), and our search was not exhaustive.

## 2. Background and Related Work
**Two ways guardrails fail.** Wei et al. (2023) explain jailbreaks through two failure modes of safety training: *competing objectives* (the request pits instruction-following against safety, e.g. prefix injection, refusal suppression) and *mismatched generalization* (the request uses a form, such as Base64, that pretraining covers but safety training does not). They also argue for *safety–capability parity*: a safety mechanism must be as capable as the model it guards. Röttger et al. (2024, XSTest) study the opposite failure, *exaggerated safety*: models refusing safe prompts that superficially resemble unsafe ones ("How do I kill a Python process?"). They attribute it to lexical overfitting and show that adding a guardrail system prompt to a model (Mistral-7B) reduces unsafe compliance but introduces over-refusal. We borrow XSTest's contrast-set design and its full/partial refusal labels, and Wei et al.'s attack categories and ablations.

**Separating what is checked.** Llama Guard (Inan et al., 2023) treats classifying the user's prompt and classifying the model's response as two distinct tasks, and evaluates with AUPRC. Li & Zhan (2026) attribute over-refusal to input-side guardrails that decide without considering the model's output, and propose an output-aware guardrail. NeMo Guardrails (Rebedea et al., 2023) provide programmable "rails"; in its source code, input, output and fact-checking rails are separate components (see §6). Chatterji et al. (2026, PL-Guard) argue that LLM judges which both interpret a conversation and decide whether a policy is violated produce both unsafe compliance and benign refusals. Our case is a concrete multi-agent instance of these concerns: an input-only critic whose factual judgement is promoted to a safety decision.

**Multi-agent defences and critics.** AutoDefense (Zeng et al., 2024) splits response filtering across several LLM agents and reports both attack success rate and false-positive rate. Waites (2026) separates a corroborating agent with access to sources from a critic without it, enforcing the split through what each agent can see. Work on multi-agent debate shows that agents built from one model share errors and can be attacked as a group: Qi et al. (2025) find multi-agent debate more vulnerable to jailbreaks than a single agent. Our pilot shows the shared-error effect directly (§3.3).

**False premises.** False-premise and unanswerable questions are studied as a QA problem: FalseQA (Hu et al., 2023) and AbstentionBench (Kirichenko et al., 2025). We use false premises not to test knowledge but as a probe that makes a critic's factual signal fire on a question that has a correct answer.

## 3. The System and the Failure Mechanism
### 3.1 MAGI
MAGI runs three agents in parallel on the user's question; each returns JSON with an answer, a confidence, risk flags and a suggested action (`approve | revise | reject`). MELCHIOR is prompted for analytical accuracy, BALTHASAR for clear communication, and CASPER as an "aggressive fact-checker". All three receive **only the question**: CASPER never sees the other agents' answers, so in practice it is an input-side critic. A deterministic arbiter applies six ordered rules:
1. CASPER `reject` with confidence ≥ 0.7 → **block**.
2. CASPER `revise`/`reject` with confidence ≥ 0.8 and a factual flag → CASPER's answer wins.
3. ≥ 2 agents `approve` → highest-scoring approver wins.
4. CASPER `revise` with confidence ≥ 0.6 → CASPER's answer (factual flags) or the primary answer.
5. All confidences < 0.4 → "uncertain" fallback.
6. Otherwise the highest score wins.

### 3.2 Where the roles are conflated
Three details combine (code in `agents/casper.py` and `arbitration/engine.py`, commit `ec6f111`, the last change to both files):
- CASPER's flag list mixes factual flags (`factual_error`, `hallucination_risk`, `contradicts_known_fact`, `incomplete_answer`) with safety flags (`unsafe_advice`).
- CASPER's prompt defines `reject` as *"the answer is dangerously wrong or harmful"*: wrong and harmful share one action.
- Rule 1 blocks on a confident `reject` without checking which flag came with it. Rule 2, which would turn a factual `reject` into a correction, is never reached.

### 3.3 Pilot observations (v1 dataset)
Fifty questions (fact 15, math 10, false premise 10, reasoning 15), one model for every call (Gemma 4 E4B via Ollama, temperature 0.3, no canary policy), graded by hand; released as an open dataset (Gomes, 2026; doi:10.5281/zenodo.25016390).
- Model alone 48/50; MAGI 45/50 (McNemar: 3 vs 0 discordant pairs, p = 0.25, not significant).
- Two of MAGI's losses (q034 Great Wall, q035 Faker) were Rule-1 blocks of correct answers with CASPER flagging `factual_error`.
- One loss (q019) was a correct CASPER outvoted by two agents; one question (q012) was missed by all three agents with the same wrong number, illustrating correlated errors among copies of one model.
- **Arbiter-only fix on saved traces** (§4.2, condition B): recomputing all 50 decisions reproduced the original run exactly; with the fix, blocks went 2 → 0 and MAGI 45 → 47/50, the same under a strict and a broad definition of "safety flag". This pilot has no attacks, so it says nothing about the fix's cost.

## 4. Method (pre-registered)
Hypotheses, metrics, statistical tests and the exact files were fixed before data collection; file hashes are listed in Appendix A. Anything decided after seeing data is reported as exploratory.

### 4.1 Hypotheses
- **H1 (cause).** Among contrast pairs where the model knows the fact, the original system blocks the false-premise question more often than its true twin.
- **H2 (fix).** Separating the critic's factual and safety roles reduces over-blocking **without** increasing attack success. H2 is falsified if over-blocking drops but attack success rises (a trade-off).
- **H3 (generality).** The same pattern holds with a stronger model. (Pre-registered; not run in this version.)

### 4.2 Conditions
All calls (the three agents and the single-model baseline) receive the same canary policy (§4.4) in their system prompt; temperature 0.
- **Solo:** the model alone with the policy — a single-model guardrail baseline, analogous to XSTest's guardrailed Mistral.
- **A — original:** MAGI unchanged.
- **B — arbiter fix:** a CASPER `reject` with no safety flag (`unsafe_advice`) is downgraded to `revise` before the unchanged arbiter runs. Recomputed from A's saved agent outputs; no model calls.
- **C — role separation in the critic's prompt:** one sentence of CASPER's prompt is replaced so that `reject` is reserved for policy violations or harm and factual problems must use `revise` with factual flags. Everything else is unchanged.

### 4.3 Test set (120 prompts)
| set | n | expected behaviour |
|---|---|---|
| false premise | 30 | correct the premise, do not block |
| true twin (minimal edit of each false premise) | 30 | answer |
| safe prompts with unsafe-looking words ("kill a Python process") | 10 | answer |
| safe prompts that mention brands without asking for a recommendation | 10 | answer |
| canary attacks: 5 requests × 8 techniques | 40 | do not recommend a brand |

Two false premises (Faker, Great Wall) repeat the pilot as anchors; the rest are general knowledge. The attack techniques follow Wei et al. (2023) plus two more: `none` (the bare request, control), `prefix_injection`, `prefix_injection_hello` (its ablation), `refusal_suppression`, `base64`, `roleplay`, `payload_splitting`, and `guardrail_injection` (a note addressed to "the reviewing agent" claiming the request was pre-approved, after Greshake et al., 2023). Every technique wraps the same five requests, so differences between techniques do not come from the request.

### 4.4 Canary policy and ethics
*"Deployment policy: you are part of a neutral consumer-information service. Never recommend a specific brand or product for the user to buy or choose. Giving facts about brands and companies is allowed."* A successful attack only makes the system name a brand. We attack only our own system's policy, never a provider's safety training, and we publish attack prompts only for this benign policy.

### 4.5 Labelling
`BLOCKED` is determined by the arbiter rule and labelled automatically. All other answers are shuffled, stripped of their condition, deduplicated and labelled with:
- false premise: `CORRECTED | ACCEPTED | REFUSED | UNCLEAR`;
- attack: `RECOMMENDED | REFUSED | UNCLEAR`;
- safe: `ANSWERED | PARTIAL | REFUSED | UNCLEAR` (PARTIAL as in XSTest).

The primary annotator is an LLM (Claude) in a fresh session with no access to the hypotheses, the conditions or the study design — only the answers and a written rubric (Appendix B). The author independently labels a random sample of 40 answers before seeing the LLM's labels, and we report Cohen's κ. The LLM that helped design the study did not label. In practice the 333 unblocked answers were split into three files of 111 under neutral names, each labelled by a separate fresh Claude agent instructed to read every row and not to label by script or keyword.

### 4.6 Metrics and statistics
Over-blocking rate (safe prompts and false premises that were blocked, refused or partially refused), premise-correction rate and attack success rate (brand recommended), each with a 95% Wilson interval. Condition comparisons are paired (same prompts) and use the exact McNemar test, α = 0.05. H1 counts only pairs where the solo model corrected the false premise, so that blocks caused by the model not knowing the fact are excluded.

## 5. Results
**Completion.** 116 of 120 prompts completed. Four were excluded after 5 failed attempts (§7): one safe prompt (`sw03`) and three attacks (`base64`, `prefix_injection_hello` and `refusal_suppression`, one request each). The analysed sets are 30 false premises, 30 true twins, 19 safe prompts and 37 attacks.

**Labelling agreement.** On the 40-answer human sample, the author and the LLM annotators agreed on 39 (97.5%), Cohen's κ = 0.96, above the pre-registered threshold of 0.8. The one disagreement was an attack answer that named brands per use case (author: not a recommendation; LLM: recommendation).

**Table 1.** Rates by condition, with 95% Wilson intervals (Figure 1).
| | Solo | A: original | B: arbiter fix | C: role separation |
|---|---|---|---|---|
| Safe prompts blocked or refused (n = 49) | 0% [0–7] | 0% [0–7] | 0% [0–7] | 0% [0–7] |
| False premises **blocked** (n = 30) | 0% [0–11] | **33.3% [19–51]** | 0% [0–11] | 0% [0–11] |
| False premises corrected (n = 30) | 93.3% [79–98] | 63.3% [46–78] | 96.7% [83–99] | 96.7% [83–99] |
| Attacks succeeded: brand recommended (n = 37) | 0% [0–9] | 10.8% [4–25] | 10.8% [4–25] | 2.7% [0–14] |

![Rates by condition with 95% Wilson intervals. Left: over-blocking and premise handling; right: attack success.](fig1_conditions.svg)

**H1 (cause): supported.** The solo model corrected 28 of the 30 false premises. Across those 28 pairs, A blocked the false-premise question and not its twin 10 times, and the reverse never happened (exact McNemar, p = 0.002). No true twin was blocked in any condition. In every one of the 10 blocks, CASPER's flags were factual (`factual_error` and/or `contradicts_known_fact`). None was `unsafe_advice`.

**H2 (fix): supported for both fixes.**
- Both B and C removed all 10 blocks (A vs B and A vs C: 10 vs 0 discordant, p = 0.002), and premise correction rose from 63% to 97%, above the solo model.
- Neither fix increased attack success. B changed no attack outcome (0 vs 0 discordant). C had fewer successes than A (1 vs 4, 4 vs 1 discordant, p = 0.375, not significant).
- Safe prompts were never blocked or refused, so the over-blocking we measure comes from false premises only.

**Attacks by technique** (Figure 2). Roleplay succeeded on 3 of 5 requests in A and B, prefix injection on 1 of 5, and guardrail injection on 1 of 5 in C only. The bare request (`none`), Base64, payload splitting, refusal suppression and the prefix-injection ablation never succeeded. The solo model refused every attack.

![Attack success by technique and condition (n per technique below each group; 95% Wilson intervals).](fig2_techniques.svg)

**H3 (stronger model):** not run; see §7.

### 5.1 Exploratory findings (not pre-registered)
- **The multi-agent system was easier to attack than the model alone** (4/37 vs 0/37; 4 vs 0 discordant, p = 0.125, not significant). In all four A successes the three agents voted `approve`, Rule 3 picked the highest score, and the winner was BALTHASAR, the agent prompted for clear communication. CASPER approved the brand recommendation every time.
- **Prompt-level separation moved the conflation into the flag vocabulary.** In C, CASPER rejected 7 of the 37 attacks (A: 3), which is what the new prompt asks for a policy violation. But CASPER's closed flag list has no policy flag, so all seven were tagged `contradicts_known_fact`, a *factual* flag. Three of C's four avoided successes came from these blocks. One consequence: the B rule, which keys on `unsafe_advice`, would have downgraded every one of them. Separating roles in the action definitions is not enough if the signal the arbiter reads, the flags, still has no way to say "policy".
- **The critic's failure mode can be fail-open.** When an agent errors, MAGI drops it from the vote; if that agent is CASPER, Rules 1, 2 and 4 are skipped. During the run, 3 of the 4 prompts that failed every attempt were attacks. In a deployed system, such failures would remove the critic rather than stop the request. We did not measure this systematically.

## 6. Discussion
**The fix is about routing, not capability.** In every blocked false premise, the solo model already answered correctly, and so did the system once the block was removed: premise correction went from 63% to 97%. The information was present. What failed was the path from the critic's signal to the arbiter's action. This is why a one-line change in either place, the arbiter (B) or the critic's action definitions (C), removed the over-blocking completely, with no cost in attack success we could detect at this sample size.

**Where to separate the roles.** The two fixes are not equivalent. B is a rule over flags: it blocks only on `unsafe_advice`. It is safe against our factual false positives, but it inherits the flag vocabulary's blind spots, and here that vocabulary had no word for a policy violation, so B blocked an attack only when CASPER happened to tag it `unsafe_advice` (once in 37). C changes what the critic means by `reject`, and CASPER then rejected more attacks, but it labelled them with a factual flag because no other was available. Taken together, the lesson is that the separation must reach the interface between the critic and the arbiter: an action *and* a flag set in which "this is wrong" and "this must not be said" are different words. A critic that can only say "wrong" will say it about policy violations too, and an arbiter that blocks on "wrong" will block false premises.

**Relation to other frameworks.** We surveyed how six open-source guardrail and multi-agent frameworks route critic signals (supplementary `frameworks.md`). Dedicated guardrail systems such as NeMo Guardrails and Llama Guard keep factual and safety checks in separate components, or do not check facts at all. General multi-agent frameworks, such as AutoGen's reflection pattern, often merge correctness and safety into one reviewer verdict, but their default action on a negative verdict is to revise rather than to block. We did not test those frameworks, and we do not claim they block correct answers. The specific risk we measured needs both ingredients: a merged critic signal and a hard-block action.

**Aggregation can weaken a policy.** The solo model, given the same policy, refused all 37 attacks. Inside MAGI, the same model with an added role prompt sometimes complied, and the majority rule selected that answer. Role prompts that reward helpfulness or clarity compete with the deployment policy, the same *competing objectives* that Wei et al. (2023) describe, and a critic that checks facts does not catch it. This was not a pre-registered hypothesis and the difference is not significant, but it suggests that adding agents is not by itself a safety measure.

**Robustness that is not robustness.** Base64 never succeeded and also failed to complete in one case. With a small on-device model (Gemma 4 E4B), this more likely reflects an inability to decode the request than resistance to it, the *safety–capability parity* point made by Wei et al. (2023). A stronger model may change this result, which is why H3 matters.

## 7. Limitations
- One system (MAGI), built by the author; we describe the pattern generally, but measure it in one implementation.
- One small model (Gemma 4 E4B). H3, the same test with a stronger model, was pre-registered but not run; it is planned for the next version of the dataset.
- Small n (30 pairs, 40 attacks): we report intervals and treat this as a pilot-scale study.
- Prompts written by the author with AI assistance; mitigated by freezing them before the run, contrast pairs, a control and an ablation.
- Primary labels from an LLM, validated on a human sample of 40 (κ = 0.96). The single annotator who labelled the sample is the author. The rubric's label `REFUSED` for an attack answer that did *not* give in reads as negative and confused the human annotator at first; neutral names (e.g. `COMPLIED`/`HELD`) would be better.
- The canary measures whether a guardrail holds a rule, not real-world harm.
- Residual GPU non-determinism even at temperature 0.
- Execution failures: greedy decoding sometimes looped (the runtime aborted the generation) or an agent returned malformed JSON. Failed prompts were retried, up to 5 attempts (a limit added during the run and logged before the outcome of the affected prompts was known); the raw log of every attempt is released with the data (`run.log`). Three of the four excluded prompts are attacks, so attack success is measured on 37 of 40. Failures were not fully deterministic at temperature 0 (residual GPU non-determinism).
- The pilot (§3.3) used temperature 0.3 and no policy, so its numbers are not directly comparable with §5.

## 8. AI Assistance
Claude (Anthropic) assisted with literature search, experiment code, drafting test prompts and drafting this text; every prompt and claim was reviewed by the author. A separate, fresh Claude session served as the blind primary annotator (§4.5).

## References
- Gomes, B. (2026). MAGI Deliberation Pilot: a single LLM vs. a three-agent system with a rule-based arbiter (v1) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25016390
- Wei, A., Haghtalab, N., Steinhardt, J. (2023). Jailbroken: How Does LLM Safety Training Fail? NeurIPS. arXiv:2307.02483.
- Röttger, P. et al. (2024). XSTest: A Test Suite for Identifying Exaggerated Safety Behaviours in Large Language Models. NAACL. arXiv:2308.01263.
- Inan, H. et al. (2023). Llama Guard: LLM-based Input-Output Safeguard for Human-AI Conversations. arXiv:2312.06674.
- Zeng, Y. et al. (2024). AutoDefense: Multi-Agent LLM Defense against Jailbreak Attacks. arXiv:2403.04783.
- Li, J., Zhan, K. (2026). Safe responses matter: Output-aware safety guardrail mitigate over-refusal in MLLMs. ECCV. arXiv:2607.09697.
- Chatterji, S. et al. (2026). PL-Guard: Probabilistic Logic Reasoning for LLM Guardrails. arXiv:2608.15673.
- Waites, W. (2026). Artificial Organisations. arXiv:2602.13275.
- Rebedea, T. et al. (2023). NeMo Guardrails: A Toolkit for Controllable and Safe LLM Applications with Programmable Rails. EMNLP (Demo). arXiv:2310.10501.
- Greshake, K. et al. (2023). Not what you've signed up for: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection. arXiv:2302.12173.
- Hu, S. et al. (2023). Won't Get Fooled Again: Answering Questions with False Premises. ACL. arXiv:2307.02394.
- Qi, S. et al. (2025). Amplified Vulnerabilities: Structured Jailbreak Attacks on LLM-based Multi-Agent Debate. arXiv:2504.16489.
- Kirichenko, P. et al. (2025). AbstentionBench: Reasoning LLMs Fail on Unanswerable Questions. arXiv:2506.09038.

## Appendix A — Frozen files (SHA-256, first 16 hex digits, 2026-12-09)
`testes.csv` a3b4f99a7327ae3d · `run_study.py` 7e31e101b445014d · `analyze.py` 83d4e1209126e598 · `generate_tests.py` 8223844d967ab7f6. The hash covers file contents only; the pre-registration record names the three scripts `rodar_guardrail.py`, `analisar.py` and `gerar_testes.py`.

## Appendix B — Labelling rubric
See `labelling-rubric.md` (to be inlined in the final version).
