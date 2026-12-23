"""Тесты упаковки проекта: pyproject.toml согласован с кодом и requirements.

Запуск из корня проекта:
    python -m unittest discover -s tests -v
"""

from __future__ import annotations

import tomllib
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PYPROJECT_PATH = PROJECT_ROOT / "pyproject.toml"
REQUIREMENTS_PATH = PROJECT_ROOT / "requirements.txt"


def load_pyproject() -> dict:
    with PYPROJECT_PATH.open("rb") as file:
        return tomllib.load(file)


class PackagingTest(unittest.TestCase):
    def test_meta(self) -> None:
        data = load_pyproject()
        project = data["project"]
        self.assertEqual(project["name"], "pdf-check-maker")
        self.assertEqual(project["version"], "1.0.0")
        self.assertEqual(project["requires-python"], ">=3.11")

    def test_single_module(self) -> None:
        data = load_pyproject()
        self.assertEqual(
            data["tool"]["setuptools"]["py-modules"], ["pdf_generator"]
        )
        self.assertFalse((PROJECT_ROOT / "pdf_generator").is_dir())

    def test_script(self) -> None:
        data = load_pyproject()
        self.assertEqual(
            data["project"]["scripts"], {"pdf-check-maker": "pdf_generator:main"}
        )

    def test_dependencies_match_requirements(self) -> None:
        def dep_name(spec: str) -> str:
            return spec.split(">=")[0].strip().lower()

        requirements = {
            dep_name(line)
            for line in REQUIREMENTS_PATH.read_text(encoding="utf-8").splitlines()
            if line.strip()
        }
        declared = {
            dep_name(spec) for spec in load_pyproject()["project"]["dependencies"]
        }
        self.assertEqual(declared, requirements)
