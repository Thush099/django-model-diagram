from django_model_diagram.parser import parse_models

SOURCE = '''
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
'''


def test_parse_models_and_relations():
    models = {m["name"]: m for m in parse_models(SOURCE)}
    assert set(models) == {"User", "Order", "Product"}
    order = models["Order"]
    rels = {f["name"]: f for f in order["fields"] if f["relation"]}
    assert rels["user"]["relation"] == "many_to_one" and rels["user"]["related_model"] == "User"
    assert rels["products"]["relation"] == "many_to_many" and rels["products"]["related_model"] == "Product"
    assert {f["name"] for f in models["User"]["fields"]} == {"name", "email"}


def test_parse_ignores_non_models():
    models = parse_models("class NotAModel:\n    x = 1\n")
    assert models == []


AUTH_SOURCE = '''
from django.db import models
from django.conf import settings

class Article(models.Model):
    title: str = models.CharField(max_length=200)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    reviewer = models.ForeignKey("auth.User", on_delete=models.SET_NULL, null=True)
    editor = models.ForeignKey(to="blog.User", on_delete=models.PROTECT)

class User(models.Model):
    name: str = models.CharField(max_length=50)
'''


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
    src = ('from django.db import models\n'
           'class A(models.Model):\n'
           '    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)\n')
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
