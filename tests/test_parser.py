import pytest

from django_model_diagram.parser import parse_models

SOURCE = """
from django.db import models

class User(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)

class Order(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    products = models.ManyToManyField("Product")
    total = models.DecimalField(max_digits=10, decimal_places=2)

class Product(models.Model):
    name = models.CharField(max_length=100)
"""


def test_parse_models_and_relations():
    models = {m["name"]: m for m in parse_models(SOURCE)}
    assert set(models) == {"User", "Order", "Product"}
    order = models["Order"]
    rels = {f["name"]: f for f in order["fields"] if f["relation"]}
    assert rels["user"]["relation"] == "many_to_one" and rels["user"]["related_model"] == "User"
    assert (
        rels["products"]["relation"] == "many_to_many"
        and rels["products"]["related_model"] == "Product"
    )
    assert {f["name"] for f in models["User"]["fields"]} == {"name", "email"}


def test_parse_ignores_non_models():
    models = parse_models("class NotAModel:\n    x = 1\n")
    assert models == []


def test_null_byte_source_is_a_syntax_error_with_filename():
    # Python 3.10 raises ValueError here, while newer versions raise SyntaxError.
    with pytest.raises(SyntaxError) as exc:
        parse_models("class Broken(models.Model):\x00\n")
    assert exc.value.filename == "<unknown>"
    assert "null bytes" in exc.value.msg


AUTH_SOURCE = """
from django.db import models
from django.conf import settings

class Article(models.Model):
    title: str = models.CharField(max_length=200)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    reviewer = models.ForeignKey("auth.User", on_delete=models.SET_NULL, null=True)
    editor = models.ForeignKey(to="blog.User", on_delete=models.PROTECT)

class User(models.Model):
    name: str = models.CharField(max_length=50)
"""


def test_annotated_field_assignments_are_parsed():
    models = {m["name"]: m for m in parse_models(AUTH_SOURCE)}
    fields = {f["name"]: f for f in models["Article"]["fields"]}
    assert fields["title"]["type"] == "CharField"
    assert {f["name"] for f in models["User"]["fields"]} == {"name"}


def test_settings_auth_user_model_resolves_to_user_class():
    models = {m["name"]: m for m in parse_models(AUTH_SOURCE)}
    fields = {f["name"]: f for f in models["Article"]["fields"]}
    assert fields["author"]["related_model"] == "User"


def test_settings_auth_user_model_falls_back_to_placeholder():
    src = (
        "from django.db import models\n"
        "class A(models.Model):\n"
        "    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)\n"
    )
    fields = parse_models(src)[0]["fields"]
    assert fields[0]["related_model"] == "AUTH_USER_MODEL"


def test_dotted_string_refs_use_class_segment():
    models = {m["name"]: m for m in parse_models(AUTH_SOURCE)}
    fields = {f["name"]: f for f in models["Article"]["fields"]}
    assert fields["reviewer"]["related_model"] == "User"
    assert fields["editor"]["related_model"] == "User"


def test_rendered_diagram_has_no_dotted_entities():
    from django_model_diagram.mermaid import render_mermaid

    out = render_mermaid(parse_models(AUTH_SOURCE))
    assert "auth.User" not in out and "AUTH_USER_MODEL" not in out
    assert 'User ||--o{ Article : "author"' in out


TIMESTAMPED = """
from django.db import models

class TimeStampedModel(models.Model):
    created_by = models.ForeignKey('User', on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True
"""

SHOP = """
from django.db import models
from accounts.models import TimeStampedModel

class Product(TimeStampedModel):
    name = models.CharField(max_length=100)

class OrderManager(models.Manager):
    pass

class Order(TimeStampedModel):
    product = models.ManyToManyField(Product)
    objects = OrderManager()
"""


def test_unknown_base_class_is_not_a_model():
    models = parse_models("class Whatever(SomeMixin):\n    x = models.CharField(max_length=1)\n")
    assert models == []


def test_abstract_base_across_files_is_resolved():
    from django_model_diagram.parser import parse_sources

    models = {m["name"]: m for m in parse_sources([TIMESTAMPED, SHOP])}
    # The abstract base has no table, so it is not an entity.
    assert set(models) == {"Product", "Order"}
    product = {f["name"]: f for f in models["Product"]["fields"]}
    assert set(product) == {"name", "created_by", "created_at"}
    assert product["created_by"]["related_model"] == "User"
    assert product["created_by"]["relation"] == "many_to_one"


def test_child_of_abstract_base_in_same_file():
    src = (
        TIMESTAMPED + "\nclass Post(TimeStampedModel):\n"
        "    title = models.CharField(max_length=50)\n"
    )
    models = {m["name"]: m for m in parse_models(src)}
    assert set(models) == {"Post"}
    assert {f["name"] for f in models["Post"]["fields"]} == {"title", "created_by", "created_at"}


def test_annotated_abstract_base_is_folded_into_child():
    src = (
        "from django.db import models\n"
        "class TimeStampedModel(models.Model):\n"
        "    created_at = models.DateTimeField(auto_now_add=True)\n"
        "    class Meta:\n"
        "        abstract: bool = True\n"
        "\n"
        "class Post(TimeStampedModel):\n"
        "    title = models.CharField(max_length=50)\n"
    )
    models = {m["name"]: m for m in parse_models(src)}
    assert set(models) == {"Post"}
    assert {f["name"] for f in models["Post"]["fields"]} == {"title", "created_at"}


def test_own_field_wins_over_inherited():
    src = (
        TIMESTAMPED + "\nclass Post(TimeStampedModel):\n"
        "    created_at = models.DateTimeField(null=True)\n"
    )
    fields = parse_models(src)[0]["fields"]
    assert [f for f in fields if f["name"] == "created_at"][0]["type"] == "DateTimeField"
    assert len([f for f in fields if f["name"] == "created_at"]) == 1


def test_concrete_base_is_kept_and_not_inlined():
    src = (
        "from django.db import models\n"
        "class Place(models.Model):\n"
        "    name = models.CharField(max_length=50)\n"
        "class Restaurant(Place):\n"
        "    serves_pizza = models.BooleanField(default=False)\n"
    )
    models = {m["name"]: m for m in parse_models(src)}
    assert set(models) == {"Place", "Restaurant"}
    assert [f["name"] for f in models["Restaurant"]["fields"]] == ["serves_pizza"]


def test_manager_is_not_rendered_as_a_field():
    from django_model_diagram.mermaid import render_mermaid
    from django_model_diagram.parser import parse_sources

    out = render_mermaid(parse_sources([TIMESTAMPED, SHOP]))
    assert "objects" not in out and "Manager" not in out
    assert "Product {" in out and "Order {" in out


def test_duplicate_model_names_keep_the_first_definition():
    from django_model_diagram.mermaid import render_mermaid
    from django_model_diagram.parser import parse_sources

    first = (
        "from django.db import models\n"
        "class Item(models.Model):\n"
        "    a = models.CharField(max_length=1)\n"
    )
    second = (
        "from django.db import models\nclass Item(models.Model):\n    b = models.IntegerField()\n"
    )
    models = parse_sources([first, second])
    assert [m["name"] for m in models] == ["Item"]
    assert [f["name"] for f in models[0]["fields"]] == ["a"]
    assert render_mermaid(models).count("Item {") == 1


def test_self_reference_renders_as_self_relationship():
    from django_model_diagram.mermaid import render_mermaid

    src = (
        "from django.db import models\n"
        "class Node(models.Model):\n"
        '    parent = models.ForeignKey("self", on_delete=models.CASCADE)\n'
    )
    out = render_mermaid(parse_models(src))
    assert 'Node ||--o{ Node : "parent"' in out
    assert "self ||" not in out


def test_as_manager_is_not_rendered_as_a_field():
    from django_model_diagram.mermaid import render_mermaid

    src = (
        "from django.db import models\n"
        "class Thing(models.Model):\n"
        "    objects = SomeQuerySet.as_manager()\n"
        "    live = LiveManager()\n"
    )
    out = render_mermaid(parse_models(src))
    assert "as_manager" not in out
    assert "objects" not in out and "live" not in out
    assert "Thing {" in out
