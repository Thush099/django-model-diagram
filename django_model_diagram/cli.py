"""Command-line interface: generate a Mermaid ER diagram from Django models."""

from __future__ import annotations

import argparse
import logging
import os
import sys

from .mermaid import render_mermaid
from .parser import parse_sources


def _models_path(path: str) -> str:
    """Resolve an app directory to its models.py, leaving files untouched."""
    return os.path.join(path, "models.py") if os.path.isdir(path) else path


def _read_models(path: str) -> str:
    path = _models_path(path)
    try:
        with open(path, encoding="utf-8-sig") as handle:
            return handle.read()
    except FileNotFoundError:
        raise SystemExit(f"models file not found: {path}")
    except IsADirectoryError:
        raise SystemExit(f"not a models file: {path}")
    except UnicodeDecodeError as exc:
        raise SystemExit(
            f"models file is not valid UTF-8: {path} ({exc.reason} at byte {exc.start})"
        )
    except OSError as exc:
        detail = exc.strerror or str(exc)
        raise SystemExit(f"could not read {path}: {detail}")


def _write_mermaid(path: str, mermaid: str) -> None:
    try:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(mermaid + "\n")
    except OSError as exc:
        detail = exc.strerror or str(exc)
        raise SystemExit(f"could not write {path}: {detail}")


logger = logging.getLogger("django_model_diagram")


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

    resolved = [_models_path(path) for path in args.paths]
    try:
        models = parse_sources([_read_models(path) for path in resolved], resolved)
    except SyntaxError as exc:
        location = exc.filename or "<unknown>"
        if exc.lineno:
            location += f":{exc.lineno}"
        raise SystemExit(f"could not parse {location}: {exc.msg}")
    if not models:
        print("warning: no Django model classes found", file=sys.stderr)
        print(
            "hint: abstract base classes define no table; pass the files that define their concrete subclasses too.",
            file=sys.stderr,
        )
    mermaid = render_mermaid(models)

    if args.output:
        _write_mermaid(args.output, mermaid)
        print(f"wrote {args.output} ({len(models)} models)")
    else:
        print(mermaid)
    return 0


if __name__ == "__main__":
    sys.exit(main())
