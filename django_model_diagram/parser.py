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
    """The related model name: positional `User`/`"User"`, or `to=` keyword."""
    args = list(call.args)
    if args:
        arg = args[0]
        if isinstance(arg, ast.Name):
            return arg.id
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            return arg.value
    for kw in call.keywords:
        if kw.arg == "to":
            if isinstance(kw.value, ast.Name):
                return kw.value.id
            if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                return kw.value.value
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
            if not isinstance(stmt, ast.Assign) or len(stmt.targets) != 1:
                continue
            target = stmt.targets[0]
            if not isinstance(target, ast.Name) or not isinstance(stmt.value, ast.Call):
                continue
            call = stmt.value
            ftype = _field_type(call)
            if not ftype:
                continue
            relation = RELATION_FIELDS.get(ftype)
            fields.append({
                "name": target.id,
                "type": ftype,
                "relation": relation,
                "related_model": _first_str_arg(call) if relation else "",
            })
        models.append({"name": node.name, "fields": fields})
    return models
