# Demo sentences (Swahili)

Written by Claude for the demo, **not checked by a native speaker**. The English column is NLLB's back-translation, run on 01/12/2026.

| # | Swahili | NLLB back to English |
|---|---|---|
| 1 | Andika kazi ya Python inayohesabu wastani wa orodha ya namba. | Write a Python function that averages a list of numbers. |
| 2 | Kwa nini msimbo wangu unashindwa wakati orodha ni tupu? | Why is my code failing when the list is empty? |
| 3 | Ongeza majaribio kwa kazi hii. | Add experimentation to this task. (meant: "add tests to this function") |

Use 1 and 2 live. Sentence 3 shows a real ambiguity: "majaribio" means both tests and experiments.

## Errors seen while testing (real outputs, 01/12/2026)

- `Habari ya asubuhi` (good morning) -> "Morning news".
- "It fails when the list is empty." -> "Hufanya kazi wakati orodha ni tupu.", which means "it works when the list is empty". Meaning flipped.
- InkubaLM on sentences 1 and 2: repeats the prompt in a loop (see `./demo.sh`).

## Live check in Claude Code

Not done yet: the `claude` CLI on this Mac needs a fresh login (OAuth session expired on 01/12). The MCP server itself was checked with `mcp_check.py`: first call 6 s while the model loads, then 0.3 to 0.4 s per sentence.
