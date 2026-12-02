---
name: afara
description: Language bridge for users who write to you in an African language (Swahili, Hausa, Yoruba, isiZulu, isiXhosa, Sesotho, Amharic and other NLLB-200 languages). Use it whenever the user's message is in one of these languages, or when they type /afara.
---

The user writes in a language you may handle less well than English. afara translates with a small local model built for translation, so you work from a reliable English version and the user reads your answer in their own language.

1. Pick the FLORES-200 code of the user's language: `swh_Latn` Swahili, `hau_Latn` Hausa, `yor_Latn` Yoruba, `zul_Latn` isiZulu, `xho_Latn` isiXhosa, `sot_Latn` Sesotho, `amh_Ethi` Amharic, `kin_Latn` Kinyarwanda. Unsure? Ask.
2. Translate the user's message to English with the `translate` tool of the `afara` MCP server (`source` = their code, `target` = `eng_Latn`). If the tool is not available, run `afara translate "<text>" --from <code> --to eng_Latn`.
3. Show it in one line: `afara (<code> -> eng_Latn): <English text>`.
4. Do the task in English as usual. If the English version looks wrong next to the original, say so and ask.
5. Write your final answer in English, then translate the whole answer back with the same tool (`source` = `eng_Latn`, `target` = their code). Code blocks and inline code come back untouched, so pass the answer as it is.
6. Show the translated answer first, then the English one under a line `English:`. Both stay visible.

The default engine is `nllb`. Use `engine` = `vulavula` (Lelapa's API) or `inkubalm` (experimental) only when the user asks for it.
