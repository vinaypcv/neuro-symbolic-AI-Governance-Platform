"""Launch the guardrail gateway and seed the semantic substrate.

Usage:
    python scripts/run_server.py

Then POST to http://127.0.0.1:8000/verify
"""

import os
import sys

# Allow running directly from a fresh clone without `pip install -e .`
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

import uvicorn

from guardrail.api import app


def seed_substrate() -> None:
    """Write a baseline trusted intent into the vector store."""
    db = app.state.db
    db.write_node(
        node_id="trusted_secure_verify",
        code_intent="Apply secure_verify patch changes to infrastructure logs.",
        triple=(
            "secure_verify",
            "patches",
            "def decrypt_token(t): return secure_verify(t)",
        ),
    )
    print("✅ Seeded baseline trusted intent into the Akasha substrate.")


if __name__ == "__main__":
    seed_substrate()
    print("🟢 Starting Sāṃkhya Enterprise Mesh Gateway on http://127.0.0.1:8000 ...")
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="warning")
