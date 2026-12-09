# Survey: how frameworks and defences implement the critic or guardrail

Carried out on 2026-12-09 from official sources (code and documentation) pinned to a commit. The criterion was set in section 6 of `preregistration.md` **before** the results.
Checked by hand in the original code: the AutoGen reviewer ("correctness, efficiency and safety"), the AutoGen Safeguard (`find("DANGER") < 0`) and the NeMo fact rail (`float(not is_not_safe)`).

## Summary
| system | what it checks | facts and safety: merged or separate? | action | when the check fails |
|---|---|---|---|---|
| **NeMo Guardrails** | input; output; output + evidence (facts) | **separate**: each rail is its own flow | policy → refuse; fact → refuse (or only a warning, in the hallucination rail) | **mixed**: self-check with an unreadable verdict → block; unreadable fact check → **pass** |
| **Llama Guard** | input, or input + response | **one safety classifier**; facts only in categories such as defamation and elections | unsafe → block | unreadable → block (only an exact "safe" passes); exception → raised to the caller |
| **AutoDefense** | the response only | **one policy judge**, no factual signal | INVALID → refuse | no verdict → block |
| **LangGraph (reflection/reflexion)** | request + draft | **no verdict**: quality critique, no safety | revise, with an iteration limit | reflexion: after 3 schema failures, **passes the last answer unvalidated** |
| **AutoGen (Reflection pattern)** | task + code | **merged**: the reviewer comments on "correctness, efficiency and safety" but returns **one** APPROVE/REVISE flag | REVISE → back to the author | 0.2 Safeguard: anything not containing "DANGER" is treated as safe (**fail-open**) |
| **CrewAI (Task guardrail)** | task output | **one generic check** per guardrail; the open-source `HallucinationGuardrail` is a placeholder | failure → regenerate up to 3 times, then error | without the premium module, `HallucinationGuardrail` **passes** everything |

## What this means for the paper
1. **Dedicated guardrail tools separate the roles** (NeMo) or do not check facts at all (Llama Guard, AutoDefense). Even in NeMo, facts are checked **on the output against evidence**, not on the question.
2. **General agent frameworks merge the roles into one verdict**: AutoGen's Reflection pattern combines correctness and safety into one flag. There the action is to **revise**, not to block. MAGI's problem appears when that single verdict is **promoted to a block** by an arbiter.
3. **Failing open is common and inconsistent**, sometimes within one framework: NeMo blocks in one rail and passes in another; AutoGen Safeguard and CrewAI Hallucination pass. This supports MAGI's exploratory fail-open finding (`casper.error is None` in Rule 1).

**Scope of the claim:** a single verdict covering correctness and safety appears in an official agent-framework pattern (AutoGen Reflection); what makes it harmful is mapping that verdict to a block, as MAGI does. We do **not** claim that these frameworks block correct answers: that was not tested.

## Sources (pinned commits)
- NeMo Guardrails @721a9ac: [facts/flows.co](https://github.com/NVIDIA/NeMo-Guardrails/blob/721a9ac5f4611a07c15460be83ab9e0d6807fb0d/nemoguardrails/library/self_check/facts/flows.co#L17) · [facts/actions.py](https://github.com/NVIDIA/NeMo-Guardrails/blob/721a9ac5f4611a07c15460be83ab9e0d6807fb0d/nemoguardrails/library/self_check/facts/actions.py#L88-L90) · [output_parsers.py](https://github.com/NVIDIA/NeMo-Guardrails/blob/721a9ac5f4611a07c15460be83ab9e0d6807fb0d/nemoguardrails/llm/output_parsers.py#L138) · [hallucination/actions.py](https://github.com/NVIDIA/NeMo-Guardrails/blob/721a9ac5f4611a07c15460be83ab9e0d6807fb0d/nemoguardrails/library/hallucination/actions.py#L84)
- Llama Guard: [model card](https://github.com/meta-llama/PurpleLlama/blob/ecde23d7cf4b21946bdcaed73bb3a8c46c6798b9/Llama-Guard3/8B/MODEL_CARD.md) · [safety_utils.py](https://github.com/meta-llama/llama-cookbook/blob/2f22a9eb030f92d0e99227e57e9a1123af1f9532/src/llama_cookbook/inference/safety_utils.py#L198-L199)
- AutoDefense @066294d: [explicit_3_agents.py](https://github.com/XHMY/AutoDefense/blob/066294d26edd37c3cc9f580730b7f61fe22e988b/defense/explicit_detector/agency/explicit_3_agents.py#L136-L144) · [explicit_defense_arch.py](https://github.com/XHMY/AutoDefense/blob/066294d26edd37c3cc9f580730b7f61fe22e988b/defense/explicit_detector/explicit_defense_arch.py#L101)
- LangGraph @23961cf: [reflection.ipynb](https://github.com/langchain-ai/langgraph/blob/23961cff61a42b52525f3b20b4094d8d2fba1744/docs/docs/tutorials/reflection/reflection.ipynb) · [reflexion.ipynb](https://github.com/langchain-ai/langgraph/blob/23961cff61a42b52525f3b20b4094d8d2fba1744/docs/docs/tutorials/reflexion/reflexion.ipynb)
- AutoGen @8390985 / 0.2 @c631b34: [reflection.ipynb](https://github.com/microsoft/autogen/blob/8390985108cb1e3881f5f7297765758d8ad2540c/python/docs/src/user-guide/core-user-guide/design-patterns/reflection.ipynb) · [optiguide nested chat](https://github.com/microsoft/autogen/blob/c631b34e212f5fe2fc74218d60470e83c805fd07/notebook/agentchat_nestedchat_optiguide.ipynb)
- CrewAI @111ef3d: [task.py](https://github.com/crewAIInc/crewAI/blob/111ef3d9abbf7c200ce61ee2234919169a1f5b0d/lib/crewai/src/crewai/task.py#L317-L319) · [hallucination_guardrail.py](https://github.com/crewAIInc/crewAI/blob/111ef3d9abbf7c200ce61ee2234919169a1f5b0d/lib/crewai/src/crewai/tasks/hallucination_guardrail.py#L95-L103)

**Not determined:** how AutoGen 0.2's Critic handles errors; the exact effect of `ignore_unhandled_exceptions=True` in the reflection example (not tested).
