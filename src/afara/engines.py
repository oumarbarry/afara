"""Three translation engines behind one function. Codes are FLORES-200 style (swh_Latn, hau_Latn, eng_Latn)."""
import json
import os
import re
import threading
import urllib.error
import urllib.request

CODE = re.compile(r"^[a-z]{3}_[A-Z][a-z]{3}$")
INLINE = re.compile(r"(`[^`\n]+`)")
NLLB_MODEL = "facebook/nllb-200-distilled-600M"
VULAVULA_URL = "https://api.lelapa.ai/v1/translate/process"
INKUBA_NAMES = {"eng_Latn": "English", "fra_Latn": "French", "hau_Latn": "Hausa", "yor_Latn": "Yoruba",
                "swh_Latn": "Swahili", "zul_Latn": "isiZulu", "xho_Latn": "isiXhosa"}


class AfaraError(Exception):
    pass


_nllb = None  # (tokenizer, model, device), loaded once per process
_nllb_lock = threading.Lock()  # the MCP server preloads in a thread while a call may arrive


def load_nllb():
    global _nllb
    with _nllb_lock:
        if _nllb is None:
            _nllb = _load()
    return _nllb


def _load():
    os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
    import torch
    from huggingface_hub.utils import logging as hub_logging
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
    from transformers.utils import logging as tf_logging

    hub_logging.set_verbosity_error(); tf_logging.set_verbosity_error()  # no token nag: the model is public

    device = "mps" if torch.backends.mps.is_available() else "cpu"
    try:  # cached copy first: no network round trip once downloaded
        tok = AutoTokenizer.from_pretrained(NLLB_MODEL, local_files_only=True)
        model = AutoModelForSeq2SeqLM.from_pretrained(NLLB_MODEL, local_files_only=True)
    except OSError:
        tok, model = AutoTokenizer.from_pretrained(NLLB_MODEL), AutoModelForSeq2SeqLM.from_pretrained(NLLB_MODEL)
    return tok, model.to(device).eval(), device


def nllb(text, src, tgt):
    import torch

    tok, model, device = load_nllb()
    src_id, tgt_id = tok.convert_tokens_to_ids([src, tgt])
    for code, i in ((src, src_id), (tgt, tgt_id)):
        if i == tok.unk_token_id:
            raise AfaraError(f"NLLB does not know {code}. See the FLORES-200 list (swh_Latn, hau_Latn, yor_Latn...).")
    tok.src_lang = src
    enc = tok(text, return_tensors="pt").to(device)
    with torch.no_grad():
        out = model.generate(**enc, forced_bos_token_id=tgt_id, max_new_tokens=2 * enc.input_ids.shape[1] + 16, num_beams=1)
    return tok.decode(out[0], skip_special_tokens=True)


def _post(url, body, headers):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", **headers})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.URLError as e:
        raise AfaraError(f"{url} unreachable: {e}") from e


def vulavula(text, src, tgt):
    token = os.environ.get("VULAVULA_TOKEN")
    if not token:
        raise AfaraError("Set VULAVULA_TOKEN (a Lelapa Vulavula API key) to use this engine.")
    out = _post(VULAVULA_URL, {"input_text": text, "source_lang": src, "target_lang": tgt}, {"X-CLIENT-TOKEN": token})
    return out["translation"][0]["translated_text"]


def inkubalm(text, src, tgt):
    """Experimental: InkubaLM is a base model, measured BLEU < 0.5 on translation (see bench/)."""
    if src not in INKUBA_NAMES or tgt not in INKUBA_NAMES:
        raise AfaraError(f"InkubaLM knows: {', '.join(INKUBA_NAMES)}.")
    url = os.environ.get("AFARA_LLAMA_URL", "http://127.0.0.1:8080") + "/completion"
    prompt = f"Translate the following from {INKUBA_NAMES[src]} into {INKUBA_NAMES[tgt]}.\n{text}\n"
    body = {"prompt": prompt, "n_predict": 128, "temperature": 0, "repeat_penalty": 1.2, "stop": ["\n"]}
    return _post(url, body, {})["content"].strip()


ENGINES = {"nllb": nllb, "vulavula": vulavula, "inkubalm": inkubalm}


def _line(engine, line, src, tgt):
    # ponytail: inline code splits the line and each prose piece is translated alone,
    # so code survives exactly; costs some grammar. Placeholders if quality matters.
    parts = INLINE.split(line)
    return "".join(p if i % 2 or not p.strip() else _keep_space(p, engine(p.strip(), src, tgt)) for i, p in enumerate(parts))


def _keep_space(orig, new):
    return orig[: len(orig) - len(orig.lstrip())] + new + orig[len(orig.rstrip()):]


def translate(text: str, source: str, target: str, engine: str = "nllb") -> str:
    """Translate prose line by line; fenced code blocks, inline code and blank lines stay as they are."""
    if engine not in ENGINES:
        raise AfaraError(f"Unknown engine {engine!r}. Choose one of: {', '.join(ENGINES)}.")
    for code in (source, target):
        if not CODE.match(code):
            raise AfaraError(f"Bad language code {code!r}. Use FLORES-200 codes like swh_Latn, hau_Latn, eng_Latn.")
    fn, out, fenced = ENGINES[engine], [], False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
            out.append(line)
        elif fenced or not line.strip():
            out.append(line)
        else:
            out.append(_line(fn, line, source, target))
    return "\n".join(out)
