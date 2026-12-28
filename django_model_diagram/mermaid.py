"""Render parsed Django models as a Mermaid erDiagram."""

from __future__ import annotations

# Mermaid cardinality per relationship. Left side is the "one"/source end.
# many_to_one: the related model has one, this model has many.
CARDINALITY = {
    "many_to_one": ("||", "o{"),
    "one_to_one": ("||", "||"),
    "many_to_many": ("}o", "o{"),
}

# Mermaid treats these as ER grammar keywords, even when used as entity names.
# Quoting is Mermaid's escape hatch and does not change the rendered label.
# The set includes block keywords (`end`, `class`, ...), directives (`accDescr`),
# declarations (`classDef`, `erDiagram`), and cardinality words (`one`, `many`, `to`).
_RESERVED_ENTITY_NAMES = {
    "accdescr",
    "class",
    "classdef",
    "end",
    "erdiagram",
    "many",
    "one",
    "style",
    "subgraph",
    "to",
}


def _entity(name: str) -> str:
    if name.lower() in _RESERVED_ENTITY_NAMES:
        return f'"{name}"'
    return name


# Mermaid's ER lexer turns a column or relationship called `pk`, `fk` or `uk`
# (in any case) into a key marker before the grammar sees it, so the diagram
# fails to render and quoting does not help. Mirror the identifier rule the
# lexer uses to append the smallest valid suffix.
_ATTRIBUTE_KEYWORDS = {"pk", "fk", "uk"}


def _attribute(name: str) -> str:
    if name.lower() in _ATTRIBUTE_KEYWORDS:
        return f"{name}_"
    return name


def render_mermaid(models: list) -> str:
    lines = ["erDiagram"]
    # Relationships first, then entity shapes.
    for m in models:
        for f in m["fields"]:
            if not f["relation"] or not f["related_model"]:
                continue
            left, right = CARDINALITY[f["relation"]]
            current = _entity(m["name"])
            related = _entity(f["related_model"])
            if f["relation"] == "many_to_one":
                lines.append(f'    {related} {left}--{right} {current} : "{f["name"]}"')
            else:
                lines.append(f'    {current} {left}--{right} {related} : "{f["name"]}"')
    for m in models:
        lines.append(f"    {_entity(m['name'])} {{")
        for f in m["fields"]:
            lines.append(f"        {f['type']} {_attribute(f['name'])}")
        lines.append("    }")
    return "\n".join(lines)
