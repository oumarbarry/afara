import argparse
import shutil
import subprocess
import sys
from importlib.resources import files
from pathlib import Path

from afara.engines import ENGINES, AfaraError, translate

SERVE = ["--", "afara", "serve"]


def _skill_targets(home, which):
    out = []
    if which("claude"):
        out.append(home / ".claude/skills/afara/SKILL.md")
    if which("codex") or which("opencode"):
        out.append(home / ".agents/skills/afara/SKILL.md")  # shared skills folder read by Codex and OpenCode
    return out


def _mcp(which, verb):
    """MCP registration commands per agent. ponytail: OpenCode gets the skill only, it falls back to the CLI."""
    cmds = []
    if which("claude"):
        cmds.append(["claude", "mcp", verb, "-s", "user", "afara"] + (SERVE if verb == "add" else []))
    if which("codex"):
        cmds.append(["codex", "mcp", verb, "afara"] + (SERVE if verb == "add" else []))
    return cmds


def install(home=Path.home(), run=subprocess.run, which=shutil.which, warm=True):
    if warm:  # first call downloads NLLB (2.46 GB); do it now, not inside an MCP call that would time out
        print("Downloading and warming NLLB-200 600M (first time only)...")
        print("  check:", translate("Habari ya asubuhi", "swh_Latn", "eng_Latn"))
    for remove, add in zip(_mcp(which, "remove"), _mcp(which, "add")):
        run(remove, capture_output=True)
        run(add, check=True)
        print("MCP server added:", " ".join(add))
    skill = files("afara").joinpath("SKILL.md").read_text()
    for path in _skill_targets(home, which):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(skill)
        print("Skill written:", path)
    if not (which("claude") or which("codex") or which("opencode")):
        print("No agent found (claude, codex, opencode). `afara translate` still works.")


def uninstall(home=Path.home(), run=subprocess.run, which=shutil.which):
    for cmd in _mcp(which, "remove"):
        run(cmd, capture_output=True)
        print("Removed:", " ".join(cmd))
    for path in (home / ".claude/skills/afara", home / ".agents/skills/afara"):
        if path.exists():
            shutil.rmtree(path)
            print("Removed:", path)


def main(argv=None):
    sys.stdout.reconfigure(line_buffering=True)  # keep our lines in order with subprocess output
    p = argparse.ArgumentParser(prog="afara", description="A language layer for coding agents.")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("translate", "compare"):
        s = sub.add_parser(name)
        s.add_argument("text")
        s.add_argument("--from", dest="src", required=True, help="FLORES-200 code, e.g. swh_Latn")
        s.add_argument("--to", dest="tgt", required=True, help="FLORES-200 code, e.g. eng_Latn")
        if name == "translate":
            s.add_argument("--engine", default="nllb", choices=list(ENGINES))
    for name in ("serve", "install", "uninstall"):
        sub.add_parser(name)
    a = p.parse_args(argv)
    try:
        if a.cmd == "translate":
            print(translate(a.text, a.src, a.tgt, a.engine))
        elif a.cmd == "compare":
            for name in ENGINES:
                try:
                    out = translate(a.text, a.src, a.tgt, name)
                    print(f"{name}: {out[:160] + ' [...]' if len(out) > 160 else out}")
                except AfaraError as e:
                    print(f"{name}: unavailable ({e})")
        elif a.cmd == "serve":
            from afara.server import serve

            serve()
        elif a.cmd == "install":
            install()
        else:
            uninstall()
    except AfaraError as e:
        print(f"afara: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
