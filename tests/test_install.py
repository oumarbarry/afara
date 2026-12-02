from afara import cli


def fake(found):
    calls = []
    return calls, (lambda argv, **kw: calls.append(argv)), (lambda b: f"/bin/{b}" if b in found else None)


def test_install_claude(tmp_path):
    calls, run, which = fake({"claude"})
    cli.install(tmp_path, run, which, warm=False)
    assert (tmp_path / ".claude/skills/afara/SKILL.md").read_text().startswith("---\nname: afara")
    assert ["claude", "mcp", "add", "-s", "user", "afara", "--", "afara", "serve"] in calls
    assert not (tmp_path / ".agents").exists()


def test_install_idempotent(tmp_path):
    calls, run, which = fake({"claude"})
    cli.install(tmp_path, run, which, warm=False)
    first = (tmp_path / ".claude/skills/afara/SKILL.md").read_text()
    cli.install(tmp_path, run, which, warm=False)
    assert (tmp_path / ".claude/skills/afara/SKILL.md").read_text() == first
    assert calls.count(["claude", "mcp", "remove", "-s", "user", "afara"]) == 2  # remove before each add


def test_install_codex_opencode(tmp_path):
    calls, run, which = fake({"codex", "opencode"})
    cli.install(tmp_path, run, which, warm=False)
    assert ["codex", "mcp", "add", "afara", "--", "afara", "serve"] in calls
    assert (tmp_path / ".agents/skills/afara/SKILL.md").exists()
    assert not any(c[0] == "opencode" for c in calls)  # opencode: shared skill only, it uses the CLI


def test_uninstall(tmp_path):
    calls, run, which = fake({"claude", "codex"})
    cli.install(tmp_path, run, which, warm=False)
    calls.clear()
    cli.uninstall(tmp_path, run, which)
    assert not (tmp_path / ".claude/skills/afara").exists()
    assert not (tmp_path / ".agents/skills/afara").exists()
    assert ["claude", "mcp", "remove", "-s", "user", "afara"] in calls
    assert ["codex", "mcp", "remove", "afara"] in calls
