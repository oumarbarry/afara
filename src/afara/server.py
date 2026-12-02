from typing import Annotated, Literal

from mcp.server.mcpserver import MCPServer
from pydantic import Field

from afara.engines import AfaraError, translate as _translate

server = MCPServer(
    "afara",
    instructions="Translate between African languages and English with a local model. See the afara skill for when to use it.",
)


@server.tool()
def translate(
    text: Annotated[str, Field(description="Text to translate. Code blocks and inline code are kept as they are.")],
    source: Annotated[str, Field(description="FLORES-200 code of the text, e.g. swh_Latn, hau_Latn, yor_Latn, zul_Latn, eng_Latn.")],
    target: Annotated[str, Field(description="FLORES-200 code to translate into, e.g. eng_Latn.")],
    engine: Literal["nllb", "vulavula", "inkubalm"] = "nllb",
) -> str:
    """Translate text between languages. Default engine nllb runs locally."""
    try:
        return _translate(text, source, target, engine)
    except AfaraError as e:
        return f"afara error: {e}"


def serve():
    import threading

    from afara.engines import load_nllb

    threading.Thread(target=load_nllb, daemon=True).start()  # load while the agent starts up
    server.run("stdio")
