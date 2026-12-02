# /// script
# requires-python = ">=3.11"
# dependencies = ["sacrebleu>=2.4", "transformers>=4.44", "torch", "sentencepiece"]
# ///
"""Same test set as bench.py, with NLLB-200 600M (a model built for translation).

Usage: uv run bench_nllb.py [n_sentences]
"""
import json, sys, time
from pathlib import Path
import sacrebleu, torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
from bench import rows  # ponytail: same data loader, same sentences

N = int(sys.argv[1]) if len(sys.argv) > 1 else 50
MODEL = "facebook/nllb-200-distilled-600M"
CODES = {"hau": "hau_Latn", "swa": "swh_Latn", "eng": "eng_Latn"}
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"

tok = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForSeq2SeqLM.from_pretrained(MODEL).to(DEVICE).eval()


def translate(text, src, tgt):
    tok.src_lang = CODES[src]
    enc = tok(text, return_tensors="pt").to(DEVICE)
    t = time.perf_counter()
    with torch.no_grad():
        out = model.generate(**enc, forced_bos_token_id=tok.convert_tokens_to_ids(CODES[tgt]), max_new_tokens=128, num_beams=1)
    return tok.decode(out[0], skip_special_tokens=True), time.perf_counter() - t


def run(lang, direction):
    data = rows(f"eng-{lang}", 0, N)
    src_l, tgt_l = ("eng", lang) if direction == "to" else (lang, "eng")
    pick = lambda r, l: r["inputs"] if l == "eng" else r["targets"]
    translate("warm up", "eng", lang)
    hyps, refs, secs, samples = [], [], [], []
    for r in data:
        hyp, dt = translate(pick(r, src_l), src_l, tgt_l)
        hyps.append(hyp.lower()); refs.append(pick(r, tgt_l)); secs.append(dt)
        if len(samples) < 5:
            samples.append({"src": pick(r, src_l), "ref": refs[-1], "hyp": hyp})
    return {
        "pair": f"{src_l}->{tgt_l}", "n": len(hyps),
        "bleu": round(sacrebleu.corpus_bleu(hyps, [refs]).score, 2),
        "chrf": round(sacrebleu.corpus_chrf(hyps, [refs]).score, 2),
        "sec_per_sentence": round(sum(secs) / len(secs), 3),
        "samples": samples,
    }


if __name__ == "__main__":
    results = [run(l, d) for l in ("hau", "swa") for d in ("from", "to")]
    Path(__file__).with_name("results_nllb.json").write_text(json.dumps(results, ensure_ascii=False, indent=2))
    print(f"device={DEVICE}\n{'pair':<10}{'BLEU':>7}{'chrF':>7}{'s/sent':>8}")
    for r in results:
        print(f"{r['pair']:<10}{r['bleu']:>7}{r['chrf']:>7}{r['sec_per_sentence']:>8}")
