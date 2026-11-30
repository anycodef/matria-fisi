"""MatrIA FISI: asistente de matrícula multiagente."""

__version__ = "0.1.0"


def main() -> None:
    """Arranca la API (``uv run matria``)."""
    import os

    import uvicorn

    uvicorn.run(
        "matria.api:app",
        host=os.getenv("MATRIA_HOST", "127.0.0.1"),
        port=int(os.getenv("MATRIA_PORT", "8000")),
        reload=False,
    )
