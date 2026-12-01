"""Command-line interface: generate a Mermaid ER diagram from Django models."""
from __future__ import annotations

import argparse
import os
import sys

from .mermaid import render_mermaid
from .parser import parse_sources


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
    parser.add_argument(
        "paths",
        nargs="+",
        metavar="path",
        help="One or more models.py files (or app directories containing one).",
    )
    parser.add_argument("-o", "--output", help="Write to a file instead of stdout.")
    args = parser.parse_args(argv)

    models = parse_sources([_read_models(path) for path in args.paths])
    if not models:
        print("warning: no Django model classes found", file=sys.stderr)
        print(
            "hint: abstract base classes define no table; pass the files that define their concrete subclasses too.",
            file=sys.stderr,
        )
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
