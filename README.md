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

```bash
pip install django-model-diagram
# or from source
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

### Write to a file

```bash
django-model-diagram myapp/models.py -o docs/schema.mmd
```

### Point at an app directory

```bash
django-model-diagram myapp/          # finds myapp/models.py automatically
```

## What it reads

- Every class that subclasses `models.Model` (or `AbstractUser` / `AbstractBaseUser`).
- All field assignments (`name = models.CharField(...)`).
- Relationships: `ForeignKey` (one-to-many), `ManyToManyField` (many-to-many), and
  `OneToOneField` (one-to-one), including string references like `ForeignKey("User")`
  and `to=` keyword arguments.

## Keep it in your README

Add a step to regenerate the diagram when your models change:

```bash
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
