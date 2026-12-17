# django-model-diagram

**Generate Mermaid ER diagrams from your Django models** — and they render right on
GitHub, in your README, or in any Mermaid-aware tool. No Graphviz, no image files, no
heavy dependencies: just point it at `models.py` and paste the output.

Built for the [Django](https://github.com/django/django) community: a focused,
zero-dependency alternative to `django-extensions graph_models` for the common case of
"show me how my models relate."

## Why

Understanding a Django project's data model means tracing `ForeignKey`,
`ManyToManyField`, and `OneToOneField` across files. `django-extensions` can draw a
graph, but it needs Graphviz installed and emits images that don't live in your code
review. Mermaid diagrams are plain text, version-controlled, and render automatically
in GitHub markdown — perfect for keeping next to your models.

## Install

`django-model-diagram` is not published on PyPI yet, so `pip install django-model-diagram`
will not work. Install it from the repository instead:

```bash
pip install "django-model-diagram @ git+https://github.com/Thush099/django-model-diagram.git"
```

Or work from a clone (this is also the development setup):

```bash
git clone https://github.com/Thush099/django-model-diagram.git
cd django-model-diagram
pip install -e ".[dev]"
```

No Django required — it parses `models.py` with the standard library's `ast`, so it runs
anywhere and never imports your project.

## Usage

```bash
django-model-diagram myapp/models.py
```

```mermaid
erDiagram
    User ||--o{ Order : "user"
    Order }o--o{ Product : "products"
    User {
        CharField name
        EmailField email
    }
    Order {
        ForeignKey user
        ManyToManyField products
        DecimalField total
    }
    Product {
        CharField name
    }
```

Paste that into any markdown file (or a `.mmd` file) and GitHub renders the diagram.
Model names that collide with Mermaid keywords (such as `End`, `Class`, or `Style`) are
quoted automatically, so those diagrams stay valid.

Django allows field names Mermaid treats as ER grammar keywords: a column or relationship
called `pk`, `fk`, or `uk` is drawn as `pk_`, `fk_`, or `uk_` (relationship labels keep the
real field name). Without that, Mermaid would refuse to render the whole diagram.

If an input is unreadable or contains invalid Python, or the output path cannot be
written, the CLI reports one error line and exits 1 instead of printing a traceback.

### Write to a file

```bash
mkdir -p docs
django-model-diagram myapp/models.py -o docs/schema.mmd
```

### Point at an app directory

```bash
django-model-diagram myapp/          # finds myapp/models.py automatically
```

### Several apps at once

Pass one path per app. Bases are resolved across all of them, so an abstract
`TimeStampedModel` defined in `common/` still shows up in every app that inherits it:

```bash
mkdir -p docs
django-model-diagram shop/models.py accounts/models.py -o docs/schema.mmd
```

## What it reads

- Every class that subclasses `models.Model` (or `AbstractUser` / `AbstractBaseUser`).
- Models that inherit from another model in the scanned files, including an abstract
  base like `TimeStampedModel`. Abstract models define no table, so they are not drawn
  as entities; their fields (and their relations) are folded into the concrete models
  that inherit them.
- Managers such as `objects = UserManager()` or `objects = QuerySet.as_manager()`
  are attributes, not columns, and are skipped.
- All field assignments (`name = models.CharField(...)`), including type-annotated ones
  (`name: str = models.CharField(...)`).
- Relationships: `ForeignKey` (one-to-many), `ManyToManyField` (many-to-many), and
  `OneToOneField` (one-to-one), self-relationships like `ForeignKey("self")`, string
  references like `ForeignKey("User")`,
  dotted labels like `ForeignKey("auth.User")` (drawn as `User`), `to=` keyword
  arguments, and `settings.AUTH_USER_MODEL` (drawn as the scanned `User` model, or an
  `AUTH_USER_MODEL` placeholder when no `User` class is in the scan).

## Keep it in your README

Add a step to regenerate the diagram when your models change:

```bash
mkdir -p docs
django-model-diagram myapp/models.py -o docs/schema.mmd
```

…or embed the output directly in `README.md` inside a ` ```mermaid ` code fence, and
GitHub renders it live.

## Development

```bash
pip install -e ".[dev]"
pytest -q
```

## License

MIT.
