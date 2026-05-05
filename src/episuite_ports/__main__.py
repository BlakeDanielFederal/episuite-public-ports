"""`python -m episuite_ports` — start the FastAPI service via uvicorn."""

from __future__ import annotations

import os

import uvicorn


def main() -> None:
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8003"))
    uvicorn.run(
        "episuite_ports.api:app",
        host=host,
        port=port,
        reload=False,
    )


if __name__ == "__main__":
    main()
