"""Check the real menu, saved data, and recovery from invalid input."""

from contextlib import redirect_stdout
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from src.inventory import Inventory
from src.main import run_menu
from src.reports import sales_summary
from src.storage import load_store


PROJECT_ROOT = Path(__file__).resolve().parent.parent


class MenuTests(unittest.TestCase):
    def test_menu_workflow_and_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "store.json"
            choices = [
                "", "x",
                "2", "demo-1", "Demo Pencil", "Stationery", "1.25", "3", "1",
                "3", " DEMO-1 ",
                "7", "demo-1", "2",
                "8", "demo-1", "2",
                "8", "DEMO-1", "99",
                "4", " pEn ",
                "5", "DEMO-1", "Updated Pencil", "Supplies", "2.00", "3",
                "1", "9", "10", "11", "12",
                "6", "DEMO-1",
                "8", "DEMO-1", "1",
                "7", "DEMO-1", "1",
                "9", "13", "14", "0",
            ]
            result = subprocess.run(
                [sys.executable, "-m", "src.main", "--data", str(path)],
                input="\n".join(choices) + "\n", text=True, capture_output=True,
                cwd=PROJECT_ROOT, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, "")
            self.assertIn("Not enough stock", result.stdout)
            self.assertIn("Cannot sell an inactive product", result.stdout)
            self.assertIn("Cannot restock an inactive product", result.stdout)
            self.assertIn("Loaded saved data.", result.stdout)
            store = load_store(path)
            product = store.get_product("DEMO-1")
            self.assertEqual(product.quantity, 3)
            self.assertEqual(product.unit_price, 2.0)
            self.assertFalse(product.active)
            self.assertEqual(len(store.transactions), 2)
            self.assertEqual(store.sales[0]["unit_price"], 1.25)
            self.assertEqual(store.sales[0]["category"], "Stationery")
            self.assertEqual(sales_summary(store)["revenue"], 2.5)

            restarted = subprocess.run(
                [sys.executable, "-m", "src.main", "--data", str(path)],
                input="1\n11\n0\n", text=True, capture_output=True,
                cwd=PROJECT_ROOT, timeout=10)
            self.assertEqual(restarted.returncode, 0, restarted.stderr)
            self.assertEqual(restarted.stderr, "")
            self.assertIn("Updated Pencil | Supplies | $2.00 | Qty: 3", restarted.stdout)
            self.assertIn("Revenue: $2.50", restarted.stdout)
            self.assertIn("Units sold: 2", restarted.stdout)

    def test_invalid_menu_input_keeps_store_empty(self):
        choices = [
            "2", "BAD-1", "Bad Price", "Stationery", "abc",
            "2", "BAD-2", "Bad Quantity", "Stationery", "1.50", "2.5",
            "2", "BAD-3", "", "Stationery", "1.50", "3", "1",
            "7", "UNKNOWN", "1", "99", "0",
        ]
        store = Inventory()
        output = io.StringIO()
        with tempfile.TemporaryDirectory() as directory:
            with patch("builtins.input", side_effect=choices), redirect_stdout(output):
                returned = run_menu(store, Path(directory) / "store.json")
        self.assertIs(returned, store)
        self.assertEqual(store.products, {})
        self.assertEqual(store.transactions, [])
        self.assertIn("Enter a price", output.getvalue())
        self.assertIn("Enter a whole number", output.getvalue())
        self.assertIn("Name cannot be blank", output.getvalue())

    def test_failed_reload_keeps_current_inventory(self):
        for damaged_data in ("{broken", '{"schema_version": 1, "products": [{}], "transactions": []}'):
            with self.subTest(data=damaged_data), tempfile.TemporaryDirectory() as directory:
                store = Inventory()
                store.add_product("P-1", "Pen", "Stationery", 1.5, 5, 1)
                store.record_sale("P-1", 1)
                before = store.get_product("P-1").to_dict()
                history = [row.copy() for row in store.transactions]
                path = Path(directory) / "store.json"
                path.write_text(damaged_data, encoding="utf-8")
                with patch("builtins.input", side_effect=["14", "1", "0"]), redirect_stdout(io.StringIO()):
                    returned = run_menu(store, path)
                self.assertIs(returned, store)
                self.assertEqual(store.get_product("P-1").to_dict(), before)
                self.assertEqual(store.transactions, history)
                self.assertEqual(path.read_text(encoding="utf-8"), damaged_data)


if __name__ == "__main__":
    unittest.main()
