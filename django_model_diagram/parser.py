"""Parse Django models.py source into model/field/relation metadata (pure AST, no Django)."""
from __future__ import annotations

import ast

# Field types that express a relationship, and how they map to ER cardinality.
RELATION_FIELDS = {
    "ForeignKey": "many_to_one",
    "OneToOneField": "one_to_one",
    "ManyToManyField": "many_to_many",
}

# Class bases that make a class a Django model (incl. abstract user bases).
MODEL_BASES = {"Model", "AbstractUser", "AbstractBaseUser", "PermissionsMixin"}


def _first_str_arg(call: ast.Call) -> str:
    """The related model name: positional `User`/`"User"`, `to=`, or
    `settings.AUTH_USER_MODEL` (mapped to its conventional entity)."""
    args = list(call.args)
    candidates = args + [kw.value for kw in call.keywords if kw.arg == "to"]
    for arg in candidates:
        if isinstance(arg, ast.Name):
            return arg.id
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            # Dotted labels like "auth.User" are not valid Mermaid entity names;
            # the class segment is what the diagram shows.
            return arg.value.rsplit(".", 1)[-1].split("+")[-1]
        if isinstance(arg, ast.Attribute) and arg.attr == "AUTH_USER_MODEL":
            return "AUTH_USER_MODEL"
    return ""


def _field_type(call: ast.Call) -> str:
    func = call.func
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return ""


def parse_models(source: str) -> list:
    """Return [{name, fields: [{name, type, relation, related_model}]}] for each model class."""
    tree = ast.parse(source)
    models = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        base_names = {b.id for b in node.bases if isinstance(b, ast.Name)} | {
            b.attr for b in node.bases if isinstance(b, ast.Attribute)
        }
        if not (base_names & MODEL_BASES):
            continue
        fields = []
        for stmt in node.body:
            targets = None
            if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
                targets = [stmt.targets[0]]
            elif isinstance(stmt, ast.AnnAssign) and stmt.value is not None:
                targets = [stmt.target]
            if not targets or not isinstance(targets[0], ast.Name):
                continue
            if not isinstance(stmt.value, ast.Call):
                continue
            call = stmt.value
            ftype = _field_type(call)
            if not ftype:
                continue
            relation = RELATION_FIELDS.get(ftype)
            fields.append({
                "name": targets[0].id,
                "type": ftype,
                "relation": relation,
                "related_model": _first_str_arg(call) if relation else "",
            })
        models.append({"name": node.name, "fields": fields})

    # settings.AUTH_USER_MODEL points at the project's user model; if this file
    # (or scan) defines a `User` class, draw the edge to it instead of a
    # dangling placeholder entity.
    names = {m["name"] for m in models}
    user_entity = "User" if "User" in names else "AUTH_USER_MODEL"
    for m in models:
        for f in m["fields"]:
            if f["related_model"] == "AUTH_USER_MODEL":
                f["related_model"] = user_entity
    return models
