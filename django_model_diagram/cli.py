"""Command-line interface: generate a Mermaid ER diagram from Django models."""
from __future__ import annotations

import argparse
import os
import sys

from .mermaid import render_mermaid
from .parser import parse_models


def _read_models(path: str) -> str:
    if os.path.isdir(path):
        path = os.path.join(path, "models.py")
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except FileNotFoundError:
        raise SystemExit(f"models file not found: {path}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="django-model-diagram",
        description="Generate a Mermaid ER diagram from Django models (renders on GitHub).",
    )
    parser.add_argument("path", help="A models.py file, or a directory containing one.")
    parser.add_argument("-o", "--output", help="Write to a file instead of stdout.")
    args = parser.parse_args(argv)

    models = parse_models(_read_models(args.path))
    if not models:
        print("warning: no Django model classes found", file=sys.stderr)
    mermaid = render_mermaid(models)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(mermaid + "\n")
        print(f"wrote {args.output} ({len(models)} models)")
    else:
        print(mermaid)
    return 0


if __name__ == "__main__":
    sys.exit(main())
