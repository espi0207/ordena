"""Repaso del 23 de diciembre: lo que ya estaba guardado, disfraces nuevos y archivos sin extensión."""

import zipfile

import pytest

from ordena.organizer import DUPLICATES, SUSPICIOUS, apply_plan, build_plan, undo_last


def moves(root):
    return {m.source: m for m in build_plan(root).moves}


def test_downloading_again_something_already_sorted(tmp_path):
    (tmp_path / "Documentos").mkdir()
    (tmp_path / "Documentos" / "factura.pdf").write_bytes(b"%PDF-1.7 la misma")
    (tmp_path / "factura.pdf").write_bytes(b"%PDF-1.7 la misma")
    (tmp_path / "otra.pdf").write_bytes(b"%PDF-1.7 distinta")
    plan = moves(tmp_path)
    assert plan["factura.pdf"].folder == DUPLICATES
    assert plan["factura.pdf"].note == "igual que Documentos/factura.pdf"
    assert plan["otra.pdf"].folder == "Documentos"
    assert set(plan) == {"factura.pdf", "otra.pdf"}  # lo ya ordenado no se toca


def test_the_sorted_one_wins_even_with_a_copy_name(tmp_path):
    (tmp_path / "Fotos" / "2024").mkdir(parents=True)
    (tmp_path / "Fotos" / "2024" / "playa (1).jpg").write_bytes(b"\xff\xd8\xff foto")
    (tmp_path / "playa.jpg").write_bytes(b"\xff\xd8\xff foto")
    assert moves(tmp_path)["playa.jpg"].folder == DUPLICATES


def test_your_own_folders_are_not_searched(tmp_path):
    (tmp_path / "Trabajo").mkdir()
    (tmp_path / "Trabajo" / "a.pdf").write_bytes(b"%PDF- igual")
    (tmp_path / "a.pdf").write_bytes(b"%PDF- igual")
    assert moves(tmp_path)["a.pdf"].folder == "Documentos"


def test_sorting_twice_and_undoing(tmp_path):
    (tmp_path / "a.pdf").write_bytes(b"%PDF- igual")
    apply_plan(build_plan(tmp_path))
    (tmp_path / "a.pdf").write_bytes(b"%PDF- igual")
    assert apply_plan(build_plan(tmp_path)) == (1, [])
    assert (tmp_path / DUPLICATES / "a.pdf").exists() and (tmp_path / "Documentos" / "a.pdf").exists()
    assert undo_last(tmp_path) == (1, [])
    assert (tmp_path / "a.pdf").exists()


@pytest.mark.parametrize(
    "name, content",
    [
        ("factura.pdf.html", b"<html>"),
        ("fotos.jpg.iso", b"x"),
        ("factura.pdf.desktop", b"[Desktop Entry]"),
        ("factura.pdf", b"\x7fELF\x02\x01"),
        ("foto.jpg", b"\xcf\xfa\xed\xfe\x07"),
    ],
)
def test_more_disguises(tmp_path, name, content):
    (tmp_path / name).write_bytes(content)
    assert moves(tmp_path)[name].folder == SUSPICIOUS


@pytest.mark.parametrize("name", ["pagina.html", "ubuntu-26.04.iso", "programa.AppImage", "www.ejemplo.com.html"])
def test_normal_names_are_not_suspicious(tmp_path, name):
    (tmp_path / name).write_bytes(b"x")
    assert moves(tmp_path)[name].folder != SUSPICIOUS


def test_office_file_without_extension(tmp_path):
    with zipfile.ZipFile(tmp_path / "trabajo", "w") as archive:
        archive.writestr("[Content_Types].xml", "x")
        archive.writestr("word/document.xml", "x")
    (tmp_path / "roto").write_bytes(b"PK\x03\x04 no es un zip")
    plan = moves(tmp_path)
    assert plan["trabajo"].folder == "Documentos" and "Word" in plan["trabajo"].note
    assert plan["roto"].folder == "Comprimidos"
