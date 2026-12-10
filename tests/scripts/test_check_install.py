"""Tests de scripts/check_install.py."""

import subprocess

from scripts.check_install import (
    check_package,
    check_paths,
    check_python,
    check_raw_not_tracked,
    parse_requirements,
    run_checks,
)


def test_parse_requirements_keeps_pinned_lines_only():
    text = "# commentaire\npandas==3.1.2\n\nfoo>=1.0\nPyYAML == 6.0.4  # yaml\n"
    assert parse_requirements(text) == [("pandas", "3.1.2"), ("PyYAML", "6.0.4")]


def test_python_too_old_fails():
    assert not check_python((3, 10, 12)).ok
    assert check_python((3, 11, 0)).ok


def test_package_missing_or_wrong_version():
    assert not check_package("paquet-qui-n-existe-pas", "1.0").ok
    assert not check_package("pytest", "0.0.0").ok


def test_paths_reported_missing(tmp_path):
    checks = check_paths(tmp_path)
    assert checks and not any(c.ok for c in checks)


def test_raw_tracked_file_is_detected(tmp_path):
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    (tmp_path / "data" / "raw").mkdir(parents=True)
    (tmp_path / "data" / "raw" / "secret.csv").write_text("x")
    assert check_raw_not_tracked(tmp_path).ok
    git("add", "-f", "data/raw/secret.csv")
    assert not check_raw_not_tracked(tmp_path).ok


def test_tracked_edf_documents_are_detected(tmp_path):
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "notice EDF.docx").write_text("x")
    (tmp_path / "reference.xlsx").write_text("x")
    git("add", "-f", "docs/notice EDF.docx", "reference.xlsx")
    check = check_raw_not_tracked(tmp_path)
    assert not check.ok
    assert "docs/notice EDF.docx" in check.detail and "reference.xlsx" in check.detail


def test_repository_passes_without_tests():
    """Dans l'environnement de test, les dépendances figées sont installées."""
    failed = [c for c in run_checks(with_tests=False) if not c.ok]
    assert failed == []
