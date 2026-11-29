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
