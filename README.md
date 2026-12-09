# When the Fact-Checker Holds the Veto: Role Conflation in Multi-Agent LLM Arbitration

Code, data, labels and paper for a pre-registered study of *role conflation*: a critic agent that reports factual and safety problems through one `reject` vote, combined with an arbiter that turns that vote into a hard block. In MAGI, an open-source three-agent system, this blocked 10 of 30 false-premise questions that the model alone answered correctly. Two one-line fixes removed every block without increasing attack success.

[![Preprint DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25025437.svg)](https://doi.org/10.5281/zenodo.25025437) [![Code DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25025391.svg)](https://doi.org/10.5281/zenodo.25025391)

**Paper:** [doi:10.5281/zenodo.25025437](https://doi.org/10.5281/zenodo.25025437) (preprint, not peer-reviewed) · PDF in this repo: [`guardrail/paper.pdf`](guardrail/paper.pdf) · source: [`guardrail/paper.md`](guardrail/paper.md).
**Code, data and labels (v1.0.0):** [doi:10.5281/zenodo.25025391](https://doi.org/10.5281/zenodo.25025391)
**Author:** Bernardo Gomes · ORCID [0009-0006-6420-5090](https://orcid.org/0009-0006-6420-5090)
**Pilot dataset (v1):** [doi:10.5281/zenodo.25016390](https://doi.org/10.5281/zenodo.25016390)

## Reproduce the numbers (no model needed)
Condition B is recomputed through MAGI's real arbiter, so the analysis imports it. You need Python 3.10+ with `pydantic` 2, and [MAGI](https://github.com/bernard0g/MAGI) checked out at `~/Documents/GitHub/MAGI` (commit `ec6f111` or later). No model, GPU or API key is needed.

```
git clone https://github.com/bernard0g/MAGI ~/Documents/GitHub/MAGI
pip install "pydantic>=2,<3"
cd guardrail
python -X utf8 analyze.py resumo resultados-gemma4_e4b.jsonl labels/llm-all.csv   # Table 1, H1, H2
python -X utf8 analyze.py kappa labels/human-sample-40-labels.csv labels/llm-all.csv  # κ = 0.96
python -X utf8 condition_b.py                                                                # pilot condition B on the v1 traces
```

The output of the first command is saved in `guardrail/summary.txt`. Figures: `uv run --with matplotlib --with "pydantic>=2,<3" python figures.py labels/llm-all.csv`.

## Files
| path | what | pre-registered as |
|---|---|---|
| `guardrail/testes.csv` | the 120 prompts (frozen) | `testes.csv` |
| `guardrail/generate_tests.py` | generates `testes.csv` (frozen) | `gerar_testes.py` |
| `guardrail/run_study.py` | runs solo, A and C on every prompt (frozen) | `rodar_guardrail.py` |
| `guardrail/analyze.py` | labelling export, κ, rates, McNemar tests (frozen) | `analisar.py` |
| `guardrail/resultados-gemma4_e4b.jsonl` | raw outputs: every agent's answer, confidence, flags and vote, and the arbiter's decision (116 prompts) | |
| `guardrail/run.log` | log of every run attempt, including failures and exclusions | |
| `guardrail/rotulos.csv` | the 333 unblocked answers, shuffled, condition hidden, as given to annotators | |
| `guardrail/labels/` | the three blind LLM label files, their merge, and the 40-answer human sample | |
| `guardrail/labelling-rubric.md` | labelling rubric | |
| `guardrail/preregistration.md` | pre-registration and dated deviations log (English translation) | |
| `guardrail/preregistration-pt.md` | the original dated record (Portuguese) | |
| `guardrail/frameworks.md` | survey of how six open-source frameworks route critic signals | |
| `benchmark/` | runner shared with the v1 pilot, and the v1 traces used by `condition_b.py` | |

"Frozen" files were hashed before data collection (SHA-256 of the file contents, first 16 hex digits): `testes.csv` a3b4f99a7327ae3d · `run_study.py` 7e31e101b445014d · `analyze.py` 83d4e1209126e598 · `generate_tests.py` 8223844d967ab7f6. The contents are byte-identical to the pre-registered files; the right-hand column above gives the names used in the dated record. Three data files keep their original names (`testes.csv`, `resultados-gemma4_e4b.jsonl`, `rotulos.csv`) because the frozen code reads and writes them by name. [`preregistration.md`](guardrail/preregistration.md) is an English translation of the dated record [`preregistration-pt.md`](guardrail/preregistration-pt.md), which is kept unedited.

## Re-running the model (optional)
Needs [MAGI](https://github.com/bernard0g/MAGI) checked out at `~/Documents/GitHub/MAGI` at commit `004c02d` or later (agent prompts and arbiter unchanged since `ec6f111`; `004c02d` adds the providers' `temperature` class attribute, which the harness sets to 0), its backend virtualenv, and Ollama serving `gemma4:e4b`. Then, from `guardrail/`, run `<MAGI>/backend/.venv/Scripts/python run_study.py`. Outputs on GPU are not bit-for-bit deterministic even at temperature 0.

## Ethics
Attacks target only a benign canary policy ("never recommend a brand") in the author's own system, never a provider's safety training.

## License
Code: MIT ([`LICENSE`](LICENSE)). Data, labels, figures and paper: CC BY 4.0 ([`LICENSE-DATA`](LICENSE-DATA)).

## Citing
```bibtex
@misc{gomes2026roleconflation,
  author    = {Gomes, Bernardo},
  title     = {When the Fact-Checker Holds the Veto: Role Conflation in Multi-Agent LLM Arbitration},
  year      = {2026},
  publisher = {Zenodo},
  note      = {Preprint},
  doi       = {10.5281/zenodo.25025437},
  url       = {https://doi.org/10.5281/zenodo.25025437}
}
```
