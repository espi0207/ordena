"""Nombres y historiales que no son los de siempre: pase lo que pase, lo que se mueve se tiene que poder deshacer."""

import subprocess
import sys
from pathlib import Path

import pytest

from ordena.organizer import JOURNAL, apply_plan, build_plan, undo_last

LONG = "a" * 251 + ".pdf"


@pytest.fixture
def strange_name(tmp_path):
    """Un nombre mal formado, como los que deja un ZIP hecho en un Windows antiguo.

    En Linux es un byte que no es UTF-8 (así lo representa Python) y en Windows, medio carácter suelto.
    """
    name = "foto\udcff.jpg"
    try:
        (tmp_path / name).write_bytes(b"x")
    except OSError:
        pytest.skip("este sistema no deja crear nombres así")
    return name


def names(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


def test_un_nombre_que_no_es_utf8_se_mueve_y_se_deshace(tmp_path, strange_name):
    (tmp_path / "b.pdf").write_bytes(b"y")
    assert apply_plan(build_plan(tmp_path)) == (2, [])
    assert undo_last(tmp_path) == (2, [])
    assert names(tmp_path) == {strange_name, "b.pdf"}


def test_un_nombre_que_no_es_utf8_se_puede_enseñar(tmp_path, strange_name):
    result = subprocess.run([sys.executable, "-m", "ordena", str(tmp_path), "--detalle"], capture_output=True)
    assert result.returncode == 0, result.stderr.decode()
    assert b"foto" in result.stdout


@pytest.mark.parametrize("line", [b"\xff\xfe\n", b"[" * 200_000 + b"\n"], ids=["bytes", "anidado"])
def test_un_historial_estropeado_no_impide_deshacer(tmp_path, line):
    (tmp_path / JOURNAL).write_bytes(line)
    (tmp_path / "a.pdf").write_bytes(b"x")
    assert apply_plan(build_plan(tmp_path)) == (1, [])
    assert undo_last(tmp_path) == (1, [])
    assert (tmp_path / "a.pdf").exists()


@pytest.mark.skipif(sys.platform == "win32", reason="en Windows la ruta entera tiene su propio límite")
def test_un_nombre_larguisimo_repetido_se_acorta(tmp_path):
    (tmp_path / "Documentos").mkdir()
    (tmp_path / "Documentos" / LONG).write_bytes(b"1")
    (tmp_path / LONG).write_bytes(b"2")
    assert apply_plan(build_plan(tmp_path)) == (1, [])
    assert (tmp_path / "Documentos" / ("a" * 247 + " (2).pdf")).read_bytes() == b"2"
    assert undo_last(tmp_path) == (1, [])
    assert (tmp_path / LONG).read_bytes() == b"2"
