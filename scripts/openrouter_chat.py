#!/usr/bin/env python3
"""Send one prompt to an OpenRouter model and print its response."""

import argparse
import os
import sys

DEFAULT_MODEL = "anthropic/claude-opus-5.5"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"OpenRouter model slug (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "prompt",
        nargs="?",
        default="Reply with a brief greeting.",
        help="Prompt to send (default: a brief greeting)",
    )
    args = parser.parse_args()

    api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not api_key:
        print(
            "OPENROUTER_API_KEY is not set. Create a key at https://openrouter.ai/keys "
            "and set it in your environment.",
            file=sys.stderr,
        )
        return 2

    try:
        from openrouter import OpenRouter
        from openrouter.errors import OpenRouterError
        import httpx
    except ImportError:
        print(
            "The OpenRouter SDK is not installed. Run: "
            "python -m pip install -r requirements-openrouter.txt",
            file=sys.stderr,
        )
        return 2

    try:
        with OpenRouter(api_key=api_key) as client:
            response = client.responses.send(
                model=args.model,
                input=args.prompt,
                stream=False,
            )
    except OpenRouterError as exc:
        detail = exc.message.replace(api_key, "[redacted]").strip()
        print(
            f"OpenRouter API returned HTTP {exc.status_code}: "
            f"{detail or 'no additional error details'}",
            file=sys.stderr,
        )
        return 1
    except httpx.HTTPError as exc:
        detail = str(exc).replace(api_key, "[redacted]").strip()
        print(
            f"OpenRouter network request failed ({type(exc).__name__}): "
            f"{detail or 'check the model slug, network connection, and API key.'}",
            file=sys.stderr,
        )
        return 1

    if not hasattr(response, "output"):
        print("OpenRouter returned an unexpected streaming response.", file=sys.stderr)
        return 1
    if response.status != "completed":
        message = getattr(getattr(response, "error", None), "message", None)
        print(
            f"OpenRouter response ended as {response.status}: "
            f"{message or 'no additional error details'}",
            file=sys.stderr,
        )
        return 1

    text = "\n".join(
        part.text
        for item in response.output
        if item.type == "message"
        for part in item.content
        if part.type == "output_text"
    )
    if not text:
        print(f"OpenRouter returned no text (response {response.id}).", file=sys.stderr)
        return 1

    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
