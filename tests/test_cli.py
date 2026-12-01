from django_model_diagram.cli import main

SRC = '''from django.db import models
class User(models.Model):
    name = models.CharField(max_length=100)
class Order(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
'''


def test_cli_stdout(tmp_path, capsys):
    models = tmp_path / "models.py"
    models.write_text(SRC)
    assert main([str(models)]) == 0
    out = capsys.readouterr().out
    assert out.startswith("erDiagram") and 'User ||--o{ Order' in out


def test_cli_writes_file(tmp_path, capsys):
    models = tmp_path / "models.py"
    models.write_text(SRC)
    out_file = tmp_path / "diagram.mmd"
    assert main([str(models), "-o", str(out_file)]) == 0
    assert "erDiagram" in out_file.read_text()
    assert "2 models" in capsys.readouterr().out


ACCOUNTS = '''from django.contrib.auth.models import AbstractUser
from django.db import models

class TimeStampedModel(models.Model):
    created_by = models.ForeignKey('User', on_delete=models.CASCADE)
    class Meta:
        abstract = True

class User(AbstractUser):
    email = models.EmailField(unique=True)
'''

SHOP = '''from django.db import models
from accounts.models import TimeStampedModel

class Product(TimeStampedModel):
    name = models.CharField(max_length=100)
'''


def test_cli_reads_several_apps(tmp_path, capsys):
    accounts = tmp_path / 'accounts.py'
    shop = tmp_path / 'shop.py'
    accounts.write_text(ACCOUNTS)
    shop.write_text(SHOP)
    assert main([str(accounts), str(shop)]) == 0
    out = capsys.readouterr().out
    assert 'Product {' in out
    assert 'TimeStampedModel' not in out
    assert 'User ||--o{ Product : "created_by"' in out


def test_cli_warns_when_only_an_abstract_base_is_passed(tmp_path, capsys):
    only_base = tmp_path / 'base.py'
    only_base.write_text(
        'from django.db import models\n'
        'class TimeStampedModel(models.Model):\n'
        '    created_at = models.DateTimeField(auto_now_add=True)\n'
        '    class Meta:\n'
        '        abstract = True\n'
    )
    assert main([str(only_base)]) == 0
    err = capsys.readouterr().err
    assert 'no Django model classes found' in err
    assert 'abstract' in err
