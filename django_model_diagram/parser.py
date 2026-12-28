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


def _class_fields(node: ast.ClassDef) -> list:
    """Field assignments on one class, in source order."""
    fields = []
    for stmt in node.body:
        targets = None
        value: ast.expr | None = None
        if isinstance(stmt, ast.Assign) and len(stmt.targets) == 1:
            targets = [stmt.targets[0]]
            value = stmt.value
        elif isinstance(stmt, ast.AnnAssign) and stmt.value is not None:
            targets = [stmt.target]
            value = stmt.value
        if not targets or not isinstance(targets[0], ast.Name):
            continue
        if not isinstance(value, ast.Call):
            continue
        call = value
        ftype = _field_type(call)
        if not ftype:
            continue
        # Managers (`objects = UserManager()`, `objects = QuerySet.as_manager()`)
        # are attributes, not columns.
        if ftype.endswith("Manager") or ftype == "as_manager":
            continue
        relation = RELATION_FIELDS.get(ftype)
        fields.append(
            {
                "name": targets[0].id,
                "type": ftype,
                "relation": relation,
                "related_model": _first_str_arg(call) if relation else "",
            }
        )
    return fields


def _base_names(node: ast.ClassDef) -> list:
    names = []
    for base in node.bases:
        if isinstance(base, ast.Name):
            names.append(base.id)
        elif isinstance(base, ast.Attribute):
            names.append(base.attr)
    return names


def _is_abstract(node: ast.ClassDef) -> bool:
    """True for `class Meta: abstract = True` (annotated or plain assignment)."""
    for stmt in node.body:
        if not isinstance(stmt, ast.ClassDef) or stmt.name != "Meta":
            continue
        for inner in stmt.body:
            if isinstance(inner, ast.Assign) and len(inner.targets) == 1:
                target = inner.targets[0]
            elif isinstance(inner, ast.AnnAssign) and inner.value is not None:
                target = inner.target
            else:
                continue
            if (
                isinstance(target, ast.Name)
                and target.id == "abstract"
                and isinstance(inner.value, ast.Constant)
            ):
                return bool(inner.value.value)
    return False


def parse_sources(sources: list[str], filenames: list[str] | None = None) -> list:
    """Parse several models.py files as one project.

    Projects routinely put an abstract base (``TimeStampedModel``) in a shared
    module and inherit it from other apps' models, so base classes are resolved
    across every file given. Classes are matched by name; the first definition of
    a name wins. Optional filenames make syntax errors point at the right file.
    """
    if filenames is not None and len(filenames) != len(sources):
        raise ValueError("filenames must match sources")
    classes: list[ast.ClassDef] = []
    for index, source in enumerate(sources):
        filename = filenames[index] if filenames is not None else "<unknown>"
        if "\x00" in source:
            # Python 3.10 raises ValueError here; newer versions raise a
            # filename-less SyntaxError. Normalise both so the CLI can report
            # the file and exit cleanly.
            raise SyntaxError(
                "source code string cannot contain null bytes",
                (filename, 1, 1, None),
            )
        try:
            tree = ast.parse(source, filename=filename)
        except ValueError as exc:
            raise SyntaxError(str(exc), (filename, 1, 1, None)) from exc
        classes.extend(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef))
    by_name: dict[str, ast.ClassDef] = {}
    for node in classes:
        by_name.setdefault(node.name, node)

    # Model classes: direct Model subclasses plus subclasses of a model defined in
    # this file, so `class Product(TimeStampedModel)` is not silently dropped.
    model_names = {node.name for node in classes if set(_base_names(node)) & MODEL_BASES}
    changed = True
    while changed:
        changed = False
        for node in classes:
            if node.name in model_names:
                continue
            if set(_base_names(node)) & model_names:
                model_names.add(node.name)
                changed = True

    # Abstract models have no table, so they are not entities; their fields are
    # folded into the concrete models that inherit them.
    abstract = {name for name in model_names if _is_abstract(by_name[name])}
    own = {name: _class_fields(by_name[name]) for name in model_names}

    def collect(name: str, seen: frozenset = frozenset()) -> list:
        fields = [dict(f) for f in own[name]]
        have = {f["name"] for f in fields}
        for base_name in _base_names(by_name[name]):
            if base_name not in abstract or base_name in seen:
                continue
            for field in collect(base_name, seen | {name}):
                if field["name"] not in have:
                    fields.append(field)
                    have.add(field["name"])
        return fields

    models = []
    seen_models = set()
    for node in classes:
        if node.name not in model_names or node.name in abstract:
            continue
        if node.name in seen_models:
            continue
        seen_models.add(node.name)
        models.append({"name": node.name, "fields": collect(node.name)})

    # `ForeignKey("self")` means the declaring model, including one inherited
    # from an abstract base. Resolve it now that the entity names are known.
    for m in models:
        for f in m["fields"]:
            if f["related_model"] == "self":
                f["related_model"] = m["name"]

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


def parse_models(source: str) -> list:
    """Return [{name, fields: [{name, type, relation, related_model}]}] for one file."""
    return parse_sources([source])
