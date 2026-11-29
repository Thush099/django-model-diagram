"""Render parsed Django models as a Mermaid erDiagram."""
from __future__ import annotations

# Mermaid cardinality per relationship. Left side is the "one"/source end.
# many_to_one: the related model has one, this model has many.
CARDINALITY = {
    "many_to_one": ("||", "o{"),
    "one_to_one": ("||", "||"),
    "many_to_many": ("}o", "o{"),
}


def render_mermaid(models: list) -> str:
    lines = ["erDiagram"]
    # Relationships first, then entity shapes.
    for m in models:
        for f in m["fields"]:
            if not f["relation"] or not f["related_model"]:
                continue
            left, right = CARDINALITY[f["relation"]]
            if f["relation"] == "many_to_one":
                lines.append(f'    {f["related_model"]} {left}--{right} {m["name"]} : "{f["name"]}"')
            else:
                lines.append(f'    {m["name"]} {left}--{right} {f["related_model"]} : "{f["name"]}"')
    for m in models:
        lines.append(f'    {m["name"]} {{')
        for f in m["fields"]:
            lines.append(f'        {f["type"]} {f["name"]}')
        lines.append("    }")
    return "\n".join(lines)
