# /// script
# requires-python = ">=3.11"
# dependencies = ["sacrebleu>=2.4"]
# ///
"""Measure InkubaLM as a translation bridge on Lelapa's own Zindi dev set.

Needs a llama-server running the model on 127.0.0.1:8080.
Usage: uv run bench.py [n_sentences]
"""
import json, sys, time, urllib.request
from pathlib import Path
import sacrebleu

N = int(sys.argv[1]) if len(sys.argv) > 1 else 50
SERVER = "http://127.0.0.1:8080/completion"
DATA = "https://datasets-server.huggingface.co/rows?dataset=lelapa/Zindi_eng_african_without_test_target&config={cfg}&split=dev&offset={off}&length={n}"
NAMES = {"hau": "Hausa", "swa": "Swahili", "eng": "English"}
SHOTS = 3  # rows N..N+2 are few-shot examples, never scored


def rows(cfg, off, n):
    with urllib.request.urlopen(DATA.format(cfg=cfg, off=off, n=n)) as r:
        return [x["row"] for x in json.load(r)["rows"]]


def complete(prompt):
    body = json.dumps({"prompt": prompt, "n_predict": 128, "temperature": 0, "repeat_penalty": 1.2, "stop": ["\n"], "cache_prompt": True}).encode()
    req = urllib.request.Request(SERVER, body, {"Content-Type": "application/json"})
    t = time.perf_counter()
    with urllib.request.urlopen(req) as r:
        out = json.load(r)
    return out["content"].strip(), time.perf_counter() - t, out.get("timings", {})


def run(lang, direction, style):
    data, shots = rows(f"eng-{lang}", 0, N), rows(f"eng-{lang}", N, SHOTS)
    src_l, tgt_l = ("eng", lang) if direction == "to" else (lang, "eng")
    pick = lambda r, l: r["inputs"] if l == "eng" else r["targets"]
    s, t = NAMES[src_l], NAMES[tgt_l]
    head = "".join(f"{s}: {pick(r, src_l)}\n{t}: {pick(r, tgt_l)}\n\n" for r in shots) if style == "fewshot" else ""
    hyps, refs, secs, tps, samples = [], [], [], [], []
    for r in data:
        src = pick(r, src_l)
        prompt = head + (f"{s}: {src}\n{t}:" if style == "fewshot" else f"Translate the following from {s} into {t}.\n{src}\n")
        hyp, dt, tm = complete(prompt)
        hyps.append(hyp.lower()); refs.append(pick(r, tgt_l)); secs.append(dt)
        if tm.get("predicted_per_second"):
            tps.append(tm["predicted_per_second"])
        if len(samples) < 5:
            samples.append({"src": src, "ref": refs[-1], "hyp": hyp})
    return {
        "pair": f"{src_l}->{tgt_l}", "style": style, "n": len(hyps),
        "bleu": round(sacrebleu.corpus_bleu(hyps, [refs]).score, 2),
        "chrf": round(sacrebleu.corpus_chrf(hyps, [refs]).score, 2),
        "sec_per_sentence": round(sum(secs) / len(secs), 3),
        "tokens_per_sec": round(sum(tps) / len(tps), 1) if tps else None,
        "samples": samples,
    }


if __name__ == "__main__":
    results = [run(l, d, st) for l in ("hau", "swa") for d in ("from", "to") for st in ("fewshot", "zeroshot")]
    Path(__file__).with_name("results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2))
    print(f"{'pair':<10}{'style':<10}{'BLEU':>7}{'chrF':>7}{'s/sent':>8}{'tok/s':>8}")
    for r in results:
        print(f"{r['pair']:<10}{r['style']:<10}{r['bleu']:>7}{r['chrf']:>7}{r['sec_per_sentence']:>8}{r['tokens_per_sec'] or '-':>8}")
