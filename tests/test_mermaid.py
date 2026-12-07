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


def test_mermaid_keyword_model_names_are_quoted():
    src = (
        'from django.db import models\n'
        'class End(models.Model):\n'
        '    pass\n'
        'class Style(models.Model):\n'
        '    end = models.ForeignKey("End", on_delete=models.CASCADE)\n'
        'class Class(models.Model):\n'
        '    pass\n'
        'class Subgraph(models.Model):\n'
        '    pass\n'
    )
    out = render_mermaid(parse_models(src))
    assert '"End" ||--o{ "Style" : "end"' in out
    assert '"End" {' in out
    assert '"Style" {' in out
    assert '"Class" {' in out
    assert '"Subgraph" {' in out
    assert '\n    End {' not in out and '\n    Style {' not in out


def test_other_mermaid_keyword_model_names_are_quoted():
    src = (
        'from django.db import models\n'
        'class One(models.Model):\n'
        '    name = models.CharField(max_length=10)\n'
        'class Many(models.Model):\n'
        '    one = models.ForeignKey(One, on_delete=models.CASCADE)\n'
        'class To(models.Model):\n'
        '    many = models.ManyToManyField(Many)\n'
        'class ClassDef(models.Model):\n'
        '    pass\n'
        'class AccDescr(models.Model):\n'
        '    pass\n'
        'class erDiagram(models.Model):\n'
        '    pass\n'
    )
    out = render_mermaid(parse_models(src))
    assert '"One" ||--o{ "Many" : "one"' in out
    assert '"To" }o--o{ "Many" : "many"' in out
    for name in ("One", "Many", "To", "ClassDef", "AccDescr", "erDiagram"):
        assert f'"{name}" {{' in out
        assert f'\n    {name} {{' not in out


def test_attribute_keyword_field_names_stay_parseable():
    # Mermaid's ER lexer reads a bare `pk`/`fk`/`uk` column name as a key marker
    # and rejects the diagram, so the renderer must not emit one.
    src = (
        'from django.db import models\n'
        'class Animal(models.Model):\n'
        '    pk = models.CharField(max_length=2)\n'
        '    fk = models.FloatField()\n'
        '    UK = models.CharField(max_length=2)\n'
        '    pk_id = models.IntegerField()\n'
    )
    out = render_mermaid(parse_models(src))
    assert "CharField pk_" in out and "FloatField fk_" in out
    assert "CharField UK_" in out
    assert "IntegerField pk_id" in out
    for keyword in ("pk", "fk", "uk", "UK"):
        assert f" {keyword}\n" not in out


def test_attribute_keyword_relationship_stays_parseable():
    src = (
        'from django.db import models\n'
        'class Owner(models.Model):\n'
        '    name = models.CharField(max_length=10)\n'
        'class Animal(models.Model):\n'
        '    pk = models.ForeignKey(Owner, on_delete=models.CASCADE)\n'
    )
    out = render_mermaid(parse_models(src))
    # The label is free text, so it keeps the real field name.
    assert 'Owner ||--o{ Animal : "pk"' in out
    assert "ForeignKey pk_" in out


def test_reserved_entity_names_are_quoted_consistently():
    src = (
        'from django.db import models\n'
        'class End(models.Model):\n'
        '    pass\n'
        'class Ref(models.Model):\n'
        '    target = models.ForeignKey(End, on_delete=models.CASCADE)\n'
    )
    out = render_mermaid(parse_models(src))
    # A bare `End` is a parse error in Mermaid; both the edge and the shape
    # must use the quoted spelling so they refer to the same entity.
    assert '"End" ||--o{ Ref : "target"' in out
    assert '\n    "End" {' in out
