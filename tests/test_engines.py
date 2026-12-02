import io
import json

import pytest

from afara import engines
from afara.engines import AfaraError, translate


@pytest.fixture
def upper(monkeypatch):
    monkeypatch.setitem(engines.ENGINES, "nllb", lambda text, src, tgt: text.upper())


def test_code_blocks_untouched(upper):
    src = "Habari\n```py\nprint('x')\n```\nAsante"
    assert translate(src, "swh_Latn", "eng_Latn") == "HABARI\n```py\nprint('x')\n```\nASANTE"


def test_inline_code_untouched(upper):
    out = translate("tumia `foo()` sasa", "swh_Latn", "eng_Latn")
    assert "`foo()`" in out and out.startswith("TUMIA")


def test_blank_lines_kept(upper):
    assert translate("a\n\nb", "swh_Latn", "eng_Latn") == "A\n\nB"


def test_unknown_engine():
    with pytest.raises(AfaraError, match="nllb, vulavula, inkubalm"):
        translate("x", "swh_Latn", "eng_Latn", "nope")


def test_unknown_code():
    with pytest.raises(AfaraError, match="swh_Latn"):
        translate("x", "swahili", "eng_Latn")


def test_vulavula_request(monkeypatch):
    seen = {}

    def fake_urlopen(req, timeout=None):
        seen["url"], seen["token"], seen["body"] = req.full_url, req.get_header("X-client-token"), json.loads(req.data)
        return io.BytesIO(b'{"translation": [{"translated_text": "hi"}]}')

    monkeypatch.setenv("VULAVULA_TOKEN", "t0k")
    monkeypatch.setattr(engines.urllib.request, "urlopen", fake_urlopen)
    assert translate("habari", "swh_Latn", "eng_Latn", "vulavula") == "hi"
    assert seen == {
        "url": "https://api.lelapa.ai/v1/translate/process",
        "token": "t0k",
        "body": {"input_text": "habari", "source_lang": "swh_Latn", "target_lang": "eng_Latn"},
    }


def test_vulavula_no_token(monkeypatch):
    monkeypatch.delenv("VULAVULA_TOKEN", raising=False)
    with pytest.raises(AfaraError, match="VULAVULA_TOKEN"):
        translate("habari", "swh_Latn", "eng_Latn", "vulavula")
