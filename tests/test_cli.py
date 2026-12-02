import pytest

from afara import cli, engines
from afara.engines import AfaraError


def boom(text, src, tgt):
    raise AfaraError("no key")


def test_compare_survives_missing_engine(monkeypatch, capsys):
    monkeypatch.setitem(engines.ENGINES, "nllb", lambda t, s, g: "Good morning")
    monkeypatch.setitem(engines.ENGINES, "vulavula", boom)
    monkeypatch.setitem(engines.ENGINES, "inkubalm", boom)
    cli.main(["compare", "Habari ya asubuhi", "--from", "swh_Latn", "--to", "eng_Latn"])
    out = capsys.readouterr().out
    assert "nllb: Good morning" in out
    assert "vulavula: unavailable (no key)" in out


def test_error_exit_code(capsys):
    with pytest.raises(SystemExit) as e:
        cli.main(["translate", "x", "--from", "swahili", "--to", "eng_Latn"])
    assert e.value.code == 2
    err = capsys.readouterr().err
    assert "swh_Latn" in err and "Traceback" not in err
