from django_model_diagram.mermaid import render_mermaid
from django_model_diagram.parser import parse_models

SOURCE = '''
from django.db import models

class User(models.Model):
    name = models.CharField(max_length=100)

class Order(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
'''


def test_render_mermaid_outputs_erdiagram():
    out = render_mermaid(parse_models(SOURCE))
    assert out.startswith("erDiagram")
    assert 'User ||--o{ Order : "user"' in out
    assert "User {" in out and "CharField name" in out


def test_render_mermaid_many_to_many():
    src = 'from django.db import models\nclass A(models.Model):\n    b = models.ManyToManyField("B")\nclass B(models.Model):\n    pass\n'
    out = render_mermaid(parse_models(src))
    assert 'A }o--o{ B : "b"' in out
