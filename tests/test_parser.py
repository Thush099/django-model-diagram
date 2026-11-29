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
