from __future__ import annotations

import importlib.util
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

try:
    from openpyxl import Workbook
except ImportError:
    Workbook = None

ROOT = Path(__file__).resolve().parents[1]

def generator():
    spec = importlib.util.spec_from_file_location("build_workbook_local", ROOT / "scripts" / "build_workbook_local.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

@unittest.skipUnless(Workbook, "install openpyxl to test the optional XLSX builder")
class PrivateWorkbookTest(unittest.TestCase):
    def test_private_copy_preserves_rows_and_values(self):
        build = generator()
        with TemporaryDirectory() as root:
            root = Path(root)
            src = root / "input.xlsx"
            workbook = Workbook()
            front = workbook.active
            front.title = "Inicio"
            front.append(["Título", None])
            front.append([None, "English and português"])
            rows = workbook.create_sheet("Lancamentos")
            rows.append(["valor_exibido", "status", "notas"])
            rows.append([0, "observed", "literal <A&B>"])
            rows.append([None, "not_read", None])
            rows.append([None, None, None])
            rows.append(["0/4", "observed", "=1+1"])
            workbook.save(src)
            output = root / "private"
            counts = build.create(src, output)
            self.assertEqual(counts, {"Inicio": 2, "Lancamentos": 3})
            script = (output / "workbook-data.js").read_text(encoding="utf-8")
            data = json.loads(script.partition(" = ")[2].rstrip().removesuffix(";"))
            self.assertEqual(data["Lancamentos"]["rows"], [
                [2, 0, "observed", "literal <A&B>"],
                [3, None, "not_read", None],
                [5, "0/4", "observed", "=1+1"],
            ])
            self.assertEqual(data["Inicio"]["rows"], [[1, "Título", None], [2, None, "English and português"]])
            landing = (output / "index.html").read_text(encoding="utf-8")
            self.assertIn('<html lang="en">', landing)
            self.assertIn('id="language"', landing)
            self.assertNotIn("type=\"file\"", landing)
            self.assertIn('connect-src \'none\'', landing)
            self.assertTrue((output / "painel-aberto.html").is_file())
            with self.assertRaises(ValueError):
                build.create(src, output)
            (root / ".git").mkdir()
            (root / ".git" / "HEAD").touch()
            with self.assertRaises(ValueError):
                build.create(src, root / "again")
            self.assertFalse((root / "again").exists())

if __name__ == "__main__":
    unittest.main()
