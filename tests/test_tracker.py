"""Normal, boundary, and failure checks for the inventory tracker."""

import copy
import json
from pathlib import Path
import tempfile
import unittest

from src.inventory import Inventory
from src.models import Product, Sale, Restock, Transaction, transaction_from_dict
from src.reports import (
    inventory_line, low_stock_report, recursive_quantity_total,
    sales_report, sales_summary, transaction_report,
)
from src.storage import load_store, save_store


def snapshot(store):
    """Take a separate copy so rejected changes cannot hide in the comparison."""
    return {
        "products": {sku: product.to_dict()
                     for sku, product in store.products.items()},
        "transactions": copy.deepcopy(store.transactions),
    }


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.store = Inventory()
        self.product = self.store.add_product(
            "P100", "Notebook", "Stationery", 2.50, 10, 3)

    def test_01_add_and_find_normalized_sku(self):
        """Spaces and lowercase normalize; the price displays with two decimals."""
        product = self.store.add_product("  p200  ", "Blue Pen", "Stationery", 1.25)
        self.assertEqual(product.sku, "P200")
        self.assertIs(self.store.get_product(" p200 "), product)
        self.assertEqual(product.quantity, 0)
        self.assertIn("P200", inventory_line(product))
        self.assertIn("1.25", inventory_line(product))
        self.assertIn("2.50", inventory_line(self.product))

    def test_02_duplicate_sku_is_rejected(self):
        """A differently cased duplicate must leave every existing record unchanged."""
        before = snapshot(self.store)
        with self.assertRaises(ValueError):
            self.store.add_product(" p100 ", "Other name", "Other", 9.00, 50)
        self.assertEqual(snapshot(self.store), before)

    def test_03_blank_product_fields_are_rejected(self):
        """Blank SKU, name, and category are invalid, including whitespace only."""
        before = snapshot(self.store)
        for field in ("sku", "name", "category"):
            with self.subTest(field=field):
                values = dict(sku="P200", name="Pen", category="Stationery", unit_price=1.25)
                values[field] = "   "
                with self.assertRaises(ValueError):
                    self.store.add_product(**values)
                self.assertEqual(snapshot(self.store), before)

    def test_04_prices_must_be_positive_and_finite(self):
        """Zero, negatives, NaN, infinity, and malformed prices cannot be added."""
        for price in (0, -1, float("nan"), float("inf"), -float("inf"), True, "abc"):
            with self.subTest(price=price):
                with self.assertRaises(ValueError):
                    Product("P200", "Pen", "Stationery", price)

    def test_05_initial_stock_and_threshold_require_nonnegative_integers(self):
        """Product quantities and thresholds reject negatives, fractions, and text."""
        for field in ("quantity", "low_stock_threshold"):
            for value in (-1, 1.5, True, "two"):
                with self.subTest(field=field, value=value):
                    values = {field: value}
                    with self.assertRaises(ValueError):
                        Product("P200", "Pen", "Stationery", 1.25, **values)
        zero = Product("ZERO", "Empty product", "Example", 1.00, 0, 0)
        self.assertEqual(zero.quantity, 0)
        self.assertEqual(zero.low_stock_threshold, 0)

    def test_06_valid_restock_adds_stock_and_history(self):
        """Restocking four notebooks changes 10 to 14 and records one restock."""
        row = self.store.restock("P100", 4)
        self.assertEqual(self.product.quantity, 14)
        self.assertEqual(len(self.store.transactions), 1)
        self.assertEqual(row["type"], "restock")
        self.assertEqual(row["quantity"], 4)
        self.assertEqual(row["subtotal"], 10.00)
        self.assertEqual(self.store.sales, [])

    def test_07_valid_sale_has_correct_receipt_and_stock(self):
        """Three notebooks at $2.50 give $7.50 and leave seven notebooks."""
        row = self.store.record_sale("P100", 3)
        self.assertEqual(self.product.quantity, 7)
        self.assertEqual(len(self.store.sales), 1)
        self.assertEqual(row["type"], "sale")
        self.assertEqual(row["sku"], "P100")
        self.assertEqual(row["quantity"], 3)
        self.assertEqual(row["unit_price"], 2.50)
        self.assertEqual(row["subtotal"], 7.50)
        self.assertTrue(row["id"])
        self.assertTrue(row["timestamp"])

    def test_08_oversell_changes_neither_stock_nor_history(self):
        """An attempted sale of eleven from ten stock is rejected atomically."""
        before = snapshot(self.store)
        with self.assertRaises(ValueError):
            self.store.record_sale("P100", 11)
        self.assertEqual(snapshot(self.store), before)

    def test_09_invalid_transaction_quantities_change_nothing(self):
        """Zero, negative, fractional, boolean, and text transaction quantities fail."""
        before = snapshot(self.store)
        for action in (self.store.restock, self.store.record_sale):
            for quantity in (0, -2, 1.5, True, "three"):
                with self.subTest(action=action.__name__, quantity=quantity):
                    with self.assertRaises(ValueError):
                        action("P100", quantity)
                    self.assertEqual(snapshot(self.store), before)

    def test_10_selling_exactly_available_stock_reaches_zero(self):
        """Selling all ten is allowed and records $25.00 without negative stock."""
        row = self.store.record_sale("P100", 10)
        self.assertEqual(self.product.quantity, 0)
        self.assertEqual(row["subtotal"], 25.00)
        self.assertTrue(self.product.is_low_stock())

    def test_11_update_keeps_original_sale_information(self):
        """Changing a product must not rewrite its old sale price or category."""
        self.store.record_sale("P100", 2)
        history = copy.deepcopy(self.store.sales)
        self.store.update_product("P100", "New Notebook", "Gifts", 4.00, 2)
        self.assertEqual(self.product.name, "New Notebook")
        self.assertEqual(self.product.unit_price, 4.00)
        self.assertEqual(self.product.category, "Gifts")
        self.assertEqual(self.product.quantity, 8)
        self.assertEqual(self.store.sales, history)
        self.assertEqual(history[0]["product_name"], "Notebook")
        self.assertEqual(history[0]["category"], "Stationery")
        self.assertEqual(history[0]["subtotal"], 5.00)
        summary = sales_summary(self.store)
        self.assertEqual(summary["revenue"], 5.00)
        self.assertEqual(summary["by_category"]["Stationery"]["revenue"], 5.00)

    def test_12_invalid_update_is_atomic(self):
        """A bad last field must not partially apply earlier valid changes."""
        before = snapshot(self.store)
        with self.assertRaises(ValueError):
            self.store.update_product("P100", "Changed", "Changed category", 7.00, -1)
        self.assertEqual(snapshot(self.store), before)

    def test_13_deactivation_keeps_history_and_blocks_transactions(self):
        """Deactivation preserves the record and its sales, and prevents new changes."""
        self.store.record_sale("P100", 1)
        self.store.deactivate_product("P100")
        before = snapshot(self.store)
        self.assertFalse(self.product.active)
        self.assertEqual(len(self.store.sales), 1)
        for action in (self.store.restock, self.store.record_sale):
            with self.subTest(action=action.__name__):
                with self.assertRaises(ValueError):
                    action("P100", 1)
        with self.assertRaises(ValueError):
            self.store.add_product("P100", "Replacement", "Other", 1.00)
        self.assertEqual(snapshot(self.store), before)

    def test_14_partial_search_is_case_insensitive(self):
        """A trimmed partial query finds names regardless of letter case."""
        self.store.add_product("P200", "Pocket Notebook", "Stationery", 1.50)
        self.store.add_product("P300", "Water", "Drinks", 1.00)
        results = self.store.search_products("  NoTe  ")
        self.assertEqual({product.sku for product in results}, {"P100", "P200"})
        self.assertEqual(self.store.search_products("missing item"), [])
        with self.assertRaises(ValueError):
            self.store.search_products("   ")

    def test_15_low_stock_includes_threshold_but_excludes_inactive(self):
        """Stock at the threshold is low; stock above it or inactive stock is not."""
        at = self.store.add_product("AT", "At threshold", "Example", 1.00, 3, 3)
        above = self.store.add_product("ABOVE", "Above threshold", "Example", 1.00, 4, 3)
        inactive = self.store.add_product("OFF", "Inactive item", "Example", 1.00, 0, 3)
        self.store.deactivate_product("OFF")
        self.assertTrue(at.is_low_stock())
        self.assertFalse(above.is_low_stock())
        self.assertFalse(inactive.is_low_stock())
        report = low_stock_report(self.store)
        self.assertIn("At threshold", report)
        self.assertNotIn("Above threshold", report)
        self.assertNotIn("Inactive item", report)

    def test_16_reports_total_five_products_and_three_sales(self):
        """Three known sales give six units and $11.75; restocks add no revenue."""
        self.store.add_product("P200", "Pen", "Stationery", 1.25, 20)
        self.store.add_product("P300", "Juice", "Drinks", 3.00, 8)
        self.store.add_product("P400", "Water", "Drinks", 1.00, 12)
        self.store.add_product("P500", "Chips", "Snacks", 2.00, 5)
        self.store.record_sale("P100", 2)
        self.store.record_sale("P200", 3)
        self.store.record_sale("P300", 1)
        self.store.restock("P100", 4)
        result = sales_summary(self.store)
        self.assertEqual(len(self.store.products), 5)
        self.assertEqual(len(self.store.sales), 3)
        self.assertEqual(result["units_sold"], 6)
        self.assertEqual(result["revenue"], 11.75)
        self.assertEqual(result["by_product"]["P100"], {"units": 2, "revenue": 5.00})
        self.assertEqual(result["by_product"]["P200"], {"units": 3, "revenue": 3.75})
        self.assertEqual(result["by_category"]["Stationery"], {"units": 5, "revenue": 8.75})
        self.assertEqual(result["by_category"]["Drinks"], {"units": 1, "revenue": 3.00})
        self.assertEqual(result["best_seller"], "P200")

    def test_17_best_seller_tie_uses_ascending_sku(self):
        """Equal units use ascending SKU, not price, insertion order, or revenue."""
        store = Inventory()
        self.assertIsNone(sales_summary(store)["best_seller"])
        self.assertEqual(sales_summary(store)["revenue"], 0)
        self.assertEqual(sales_summary(store)["units_sold"], 0)
        store.add_product("Z100", "Expensive item", "Example", 10.00, 2)
        store.add_product("A100", "Cheap item", "Example", 1.00, 2)
        store.record_sale("Z100", 2)
        store.record_sale("A100", 2)
        self.assertEqual(sales_summary(store)["best_seller"], "A100")

    def test_18_sale_and_restock_use_shared_transaction_interface(self):
        """The same describe call displays the distinct sale and restock behavior."""
        sale = self.store.record_sale("P100", 2)
        restock = self.store.restock("P100", 4)
        objects = [transaction_from_dict(row) for row in (sale, restock)]
        self.assertIsInstance(objects[0], Sale)
        self.assertIsInstance(objects[1], Restock)
        for transaction in objects:
            self.assertIsInstance(transaction, Transaction)
        descriptions = [transaction.describe() for transaction in objects]
        self.assertIn("SALE", descriptions[0])
        self.assertIn("5.00", descriptions[0])
        self.assertIn("RESTOCK", descriptions[1])
        report = transaction_report(self.store)
        for description in descriptions:
            self.assertIn(description, report)

    def test_19_recursive_units_match_report_and_empty_input(self):
        """A recursive total returns zero when empty and six for quantities 2, 1, 3."""
        self.assertEqual(recursive_quantity_total([]), 0)
        for quantity in (2, 1, 3):
            self.store.record_sale("P100", quantity)
        self.assertEqual(recursive_quantity_total(self.store.sales), 6)
        self.assertEqual(recursive_quantity_total(self.store.sales),
                         sales_summary(self.store)["units_sold"])

    def test_20_save_and_reload_preserve_complete_state(self):
        """Reload keeps product fields, inactive status, transaction rows, and totals."""
        self.store.add_product("P200", "Pen", "Stationery", 1.25, 5)
        self.store.record_sale("P100", 2)
        self.store.restock("P200", 3)
        self.store.deactivate_product("P100")
        before = snapshot(self.store)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "store.json"
            save_store(self.store, path)
            loaded = load_store(path)
        self.assertEqual(snapshot(loaded), before)
        self.assertEqual(sales_summary(loaded)["revenue"], 5.00)
        self.assertEqual(sales_summary(loaded)["units_sold"], 2)
        old_ids = {row["id"] for row in loaded.transactions}
        new_row = loaded.restock("P200", 1)
        self.assertNotIn(new_row["id"], old_ids)

    def test_21_missing_file_starts_empty(self):
        """A missing data file safely returns an empty store."""
        with tempfile.TemporaryDirectory() as folder:
            store = load_store(Path(folder) / "missing.json")
        self.assertEqual(store.products, {})
        self.assertEqual(store.transactions, [])

    def test_22_malformed_json_does_not_replace_current_store(self):
        """A load error leaves the previously valid in-memory store available."""
        before = snapshot(self.store)
        original = self.store
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "broken.json"
            path.write_text("{ broken JSON", encoding="utf-8")
            with self.assertRaises(ValueError):
                self.store = load_store(path)
        self.assertIs(self.store, original)
        self.assertEqual(snapshot(self.store), before)

    def test_23_invalid_data_rows_are_rejected_before_replacement(self):
        """Bad rows, duplicates, and inconsistent receipts cannot replace valid memory."""
        self.store.record_sale("P100", 1)
        before = snapshot(self.store)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "store.json"
            save_store(self.store, path)
            valid = json.loads(path.read_text(encoding="utf-8"))
            invalid_versions = []
            negative = copy.deepcopy(valid)
            negative["products"][0]["quantity"] = -1
            invalid_versions.append(("negative stock", negative))
            missing = copy.deepcopy(valid)
            del missing["products"][0]["name"]
            invalid_versions.append(("missing name", missing))
            duplicate = copy.deepcopy(valid)
            duplicate["products"].append(copy.deepcopy(duplicate["products"][0]))
            invalid_versions.append(("duplicate SKU", duplicate))
            wrong_total = copy.deepcopy(valid)
            wrong_total["transactions"][0]["subtotal"] = 999.00
            invalid_versions.append(("incorrect subtotal", wrong_total))
            unknown = copy.deepcopy(valid)
            unknown["transactions"][0]["sku"] = "UNKNOWN"
            invalid_versions.append(("unknown SKU", unknown))
            wrong_type = copy.deepcopy(valid)
            wrong_type["transactions"][0]["type"] = "unknown"
            invalid_versions.append(("unknown transaction type", wrong_type))
            duplicate_id = copy.deepcopy(valid)
            duplicate_id["transactions"].append(copy.deepcopy(duplicate_id["transactions"][0]))
            invalid_versions.append(("duplicate transaction ID", duplicate_id))
            for label, data in invalid_versions:
                with self.subTest(case=label):
                    path.write_text(json.dumps(data), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        self.store = load_store(path)
                    self.assertEqual(snapshot(self.store), before)

    def test_24_history_reports_are_chronological(self):
        """Reports sort timestamps; the sales report omits restocks."""
        self.store.record_sale("P100", 1)
        self.store.restock("P100", 2)
        self.store.record_sale("P100", 3)
        self.store.transactions[0]["timestamp"] = "2026-01-03T12:00:00"
        self.store.transactions[1]["timestamp"] = "2026-01-01T12:00:00"
        self.store.transactions[2]["timestamp"] = "2026-01-02T12:00:00"
        first, second, third = [row["id"] for row in self.store.transactions]
        report = transaction_report(self.store)
        self.assertLess(report.index(second), report.index(third))
        self.assertLess(report.index(third), report.index(first))
        sales = sales_report(self.store)
        self.assertNotIn(second, sales)
        self.assertLess(sales.index(third), sales.index(first))


if __name__ == "__main__":
    unittest.main()
