from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def load_validator():
    path = ROOT / "scripts/validate_publication.py"
    spec = importlib.util.spec_from_file_location("publication_validator", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PublicationSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.validator = load_validator()

    def test_allows_exact_public_n8n_container_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "compose.yaml").write_text(
                "volumes:\n  - n8n-data:/" + "home/node/.n8n\n", encoding="utf-8"
            )

            self.assertEqual([], self.validator.find_violations(root, []))

    def test_rejects_a_workstation_home_path(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "notes.txt").write_text(
                "source: /" + "home/example-user/private-repository\n", encoding="utf-8"
            )

            violations = self.validator.find_violations(root, [])

            self.assertEqual(1, len(violations))
            self.assertIn("Unix workstation path", violations[0])


if __name__ == "__main__":
    unittest.main()
