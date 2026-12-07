"""Smoke test: checks that the credentials in .env reach Claude, Voyage and MongoDB.

Run with: uv run smoke_test.py
Never prints keys or the MongoDB URI; secret values are masked in error messages.
"""

import os
import sys

from dotenv import load_dotenv

load_dotenv()

SECRET_VARS = ("ANTHROPIC_API_KEY", "VOYAGE_API_KEY", "MONGODB_URI")


def redact(text: str) -> str:
    """Replace any secret value from the environment with ***."""
    for var in SECRET_VARS:
        value = os.environ.get(var)
        if value:
            text = text.replace(value, "***")
    return text


def require(var: str) -> str:
    value = os.environ.get(var, "").strip()
    if not value:
        raise RuntimeError(f"{var} not set in .env")
    return value


def check_claude() -> str:
    import anthropic

    # Explicit key: test the .env, not any other credential the SDK could find.
    client = anthropic.Anthropic(api_key=require("ANTHROPIC_API_KEY"))
    response = client.messages.create(
        model="claude-haiku-5-5",
        max_tokens=64,
        output_config={"effort": "low"},
        messages=[{"role": "user", "content": "Reply with the single word: pong"}],
    )
    return f"model={response.model} stop_reason={response.stop_reason}"


def check_voyage() -> str:
    import voyageai

    client = voyageai.Client(api_key=require("VOYAGE_API_KEY"))
    result = client.embed(
        ["arc42 is a template for software architecture documentation."],
        model="voyage-4-lite",
        input_type="document",
    )
    return f"dimension={len(result.embeddings[0])}"


def check_mongodb() -> str:
    from pymongo import MongoClient

    client = MongoClient(require("MONGODB_URI"), serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        return f"server version={client.server_info()['version']}"
    finally:
        client.close()


def main() -> int:
    checks = [("Claude", check_claude), ("Voyage", check_voyage), ("MongoDB", check_mongodb)]
    failures = 0
    for name, check in checks:
        try:
            print(f"OK   {name}: {check()}")
        except Exception as exc:  # each check is independent; report and continue
            failures += 1
            print(f"FAIL {name}: {type(exc).__name__}: {redact(str(exc))}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
