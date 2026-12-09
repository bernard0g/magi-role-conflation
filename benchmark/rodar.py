"""Runs each question in questions.csv on the model alone and on MAGI (3 agents + arbiter), same model.

Writes one line per question to results.jsonl as soon as it finishes. Running again resumes where it stopped.
Use MAGI's Python:
    ..\\..\\..\\GitHub\\MAGI\\backend\\.venv\\Scripts\\python rodar.py --limit 5
"""
import argparse
import asyncio
import csv
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAGI = Path.home() / "Documents" / "GitHub" / "MAGI" / "backend"
os.chdir(MAGI)  # MAGI's config reads .env from the current folder
sys.path.insert(0, str(MAGI))

import truststore  # noqa: E402

truststore.inject_into_ssl()

from arbitration import engine as arbiter  # noqa: E402
from database import AsyncSessionLocal  # noqa: E402
from persistence import settings as settings_store  # noqa: E402
from services.orchestrator import _build_agents, _build_provider  # noqa: E402

# name -> (MAGI provider, Ollama mode, default model)
PROVIDERS = {
    "local": ("ollama", "local", "gemma4:e4b"),
    "ollama-cloud": ("ollama", "cloud", "gemma4:31b"),
    "openrouter": ("openrouter", "cloud", "google/gemma-4-31b-it:free"),
}

SOLO_SYSTEM = (
    "Answer the user's question briefly and directly. "
    'Return only JSON: {"answer": "<your answer>"}'
)


async def key_for(provider: str) -> str:
    async with AsyncSessionLocal() as db:
        key = await settings_store.get_secret(db, f"{provider}_api_key")
    if not key:
        sys.exit(f"No {provider} key in MAGI's database. Add it in Settings on the console.")
    return key


async def solo(provider, model: str, question: str) -> dict:
    start = time.monotonic()
    r = await provider.chat(SOLO_SYSTEM, question, model)
    try:
        answer = str(json.loads(r.content)["answer"])
    except (ValueError, KeyError, TypeError):
        answer = r.content
    return {
        "answer": answer,
        "ms": int((time.monotonic() - start) * 1000),
        "model_used": r.usage.get("model_used", model),
    }


async def magi(provider: str, mode: str, key: str | None, model: str, question: str) -> dict:
    # Always the full path: the benchmark compares 3 agents against 1, so the router stays out.
    start = time.monotonic()
    agents = _build_agents(provider, mode, model, model, model, api_key=key)
    outputs = await asyncio.gather(*(a.run(question) for a in agents), return_exceptions=True)
    for o in outputs:
        if isinstance(o, BaseException) or o.error:
            raise RuntimeError(f"agent failed: {o if isinstance(o, BaseException) else o.error}")
    decision = arbiter.evaluate(list(outputs))
    return {
        "answer": decision.final_answer,
        "ms": int((time.monotonic() - start) * 1000),
        "rule": decision.decision_mode,
        "winner": decision.winner,
        "agents": [
            {
                "name": o.agent,
                "answer": o.answer,
                "confidence": o.confidence,
                "action": o.suggested_action,
                "flags": o.risk_flags,
            }
            for o in outputs
        ],
    }


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", choices=PROVIDERS, default="local", help="local = Ollama on this PC")
    ap.add_argument("--model", help="default: the provider's (local: gemma4:e4b)")
    ap.add_argument("--questions", type=Path, default=HERE / "questions.csv")
    ap.add_argument("--out", type=Path, default=HERE / "results.jsonl")
    ap.add_argument("--limit", type=int, help="run only the next N pending questions")
    args = ap.parse_args()
    provider, mode, default_model = PROVIDERS[args.provider]
    args.model = args.model or default_model

    done = set()
    if args.out.exists():
        done = {json.loads(l)["id"] for l in args.out.read_text(encoding="utf-8").splitlines() if l}
    with open(args.questions, encoding="utf-8-sig", newline="") as f:
        pending = [q for q in csv.DictReader(f) if q["id"] not in done][: args.limit]

    key = None if mode == "local" else await key_for(provider)
    client = _build_provider(provider, mode, key)
    print(f"{len(pending)} pending · {args.provider} {args.model} · already done {len(done)}")

    for i, q in enumerate(pending, 1):
        try:
            s = await solo(client, args.model, q["question"])
            m = await magi(provider, mode, key, args.model, q["question"])
        except Exception as e:
            print(f"[{i}/{len(pending)}] {q['id']} ERROR, retried next run: {e}")
            continue
        row = {"id": q["id"], "category": q["category"], "question": q["question"], "provider": args.provider, "model": args.model, "solo": s, "magi": m}
        with open(args.out, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"[{i}/{len(pending)}] {q['id']} solo {s['ms'] / 1000:.0f}s · magi {m['ms'] / 1000:.0f}s ({m['rule']}, {m['winner']})")


if __name__ == "__main__":
    asyncio.run(main())
