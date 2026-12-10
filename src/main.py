"""Run the Inventory and Sales Tracker from the project folder."""

import argparse
import json
from pathlib import Path

from .inventory import Inventory
from .models import transaction_from_dict
from .reports import (inventory_line, inventory_report, low_stock_report,
                      sales_report, summary_report, transaction_report)
from .storage import load_store, save_store


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA = PROJECT_ROOT / "data" / "store.json"
SAMPLE_DATA = PROJECT_ROOT / "data" / "sample_store.json"


def show_menu():
    print("\nCAMPUS CORNER - INVENTORY AND SALES TRACKER")
    print("1. View inventory")
    print("2. Add product")
    print("3. Find by SKU")
    print("4. Search product names")
    print("5. Update product")
    print("6. Deactivate product")
    print("7. Restock")
    print("8. Record sale")
    print("9. Low-stock report")
    print("10. Sales history")
    print("11. Sales totals")
    print("12. All transactions")
    print("13. Save")
    print("14. Reload saved data")
    print("0. Quit")


def ask_integer(prompt):
    try:
        return int(input(prompt).strip())
    except ValueError:
        raise ValueError("Enter a whole number, such as 3.") from None


def ask_price(prompt):
    try:
        return float(input(prompt).strip())
    except ValueError:
        raise ValueError("Enter a price, such as 2.50.") from None


def add_product(store):
    sku = input("SKU: ")
    name = input("Name: ")
    category = input("Category: ")
    price = ask_price("Unit price: ")
    quantity = ask_integer("Starting quantity: ")
    threshold = ask_integer("Low-stock threshold: ")
    product = store.add_product(sku, name, category, price, quantity, threshold)
    print("Added:", inventory_line(product))


def find_product(store):
    print(inventory_line(store.get_product(input("SKU: "))))


def search_products(store):
    matches = store.search_products(input("Part of the product name: "))
    for product in matches:
        print(inventory_line(product))
    if not matches:
        print("No matching products.")


def update_product(store):
    product = store.get_product(input("SKU to update: "))
    print("Current:", inventory_line(product))
    print("Press Enter to keep a current value.")
    name = input("New name: ").strip() or product.name
    category = input("New category: ").strip() or product.category
    price_text = input("New unit price: ").strip()
    threshold_text = input("New low-stock threshold: ").strip()
    try:
        price = float(price_text) if price_text else product.unit_price
        threshold = int(threshold_text) if threshold_text else product.low_stock_threshold
    except ValueError:
        raise ValueError("Price must be numeric and threshold must be a whole number.") from None
    updated = store.update_product(product.sku, name, category, price, threshold)
    print("Updated:", inventory_line(updated))


def deactivate_product(store):
    product = store.deactivate_product(input("SKU to deactivate: "))
    print("Deactivated:", product.sku)


def restock_product(store):
    sku = input("SKU to restock: ")
    quantity = ask_integer("Quantity to add: ")
    record = store.restock(sku, quantity)
    print(transaction_from_dict(record).describe())
    print("Quantity now:", store.get_product(sku).quantity)


def sell_product(store):
    sku = input("SKU to sell: ")
    quantity = ask_integer("Quantity to sell: ")
    record = store.record_sale(sku, quantity)
    print(transaction_from_dict(record).describe())
    print("Quantity remaining:", store.get_product(sku).quantity)


def start_store(path, use_sample):
    try:
        if use_sample and not path.exists() and SAMPLE_DATA.exists():
            print("Loaded the synthetic sample store.")
            return load_store(SAMPLE_DATA)
        return load_store(path)
    except (ValueError, OSError) as error:
        print(f"Could not load data: {error}")
        print("Starting empty. The existing file has not been changed.")
        return Inventory()


def run_menu(store, path):
    dirty = False
    actions = {"2": add_product, "3": find_product, "4": search_products,
               "5": update_product, "6": deactivate_product,
               "7": restock_product, "8": sell_product}
    reports = {"1": inventory_report, "9": low_stock_report,
               "10": sales_report, "11": summary_report,
               "12": transaction_report}
    while True:
        show_menu()
        choice = input("Choose an option: ").strip()
        try:
            if choice == "0":
                if dirty:
                    answer = input("Save changes before quitting? (y/n/cancel): ").strip().lower()
                    if answer == "y":
                        save_store(store, path)
                        print("Saved.")
                    elif answer != "n":
                        continue
                print("Goodbye.")
                return store
            if choice in actions:
                actions[choice](store)
                if choice in ("2", "5", "6", "7", "8"):
                    dirty = True
            elif choice in reports:
                print("\n" + reports[choice](store))
            elif choice == "13":
                save_store(store, path)
                dirty = False
                print("Saved.")
            elif choice == "14":
                if dirty and input("Discard unsaved changes and reload? (y/n): ").strip().lower() != "y":
                    continue
                if not path.exists():
                    print("No saved file yet. Current data was kept.")
                    continue
                # Assign only after the whole saved file has loaded successfully.
                loaded = load_store(path)
                store = loaded
                dirty = False
                print("Loaded saved data.")
            else:
                print("Choose a listed number from 0 to 14.")
        except json.JSONDecodeError:
            print("Error: The saved file is not valid JSON. Current data was kept.")
        except KeyError as error:
            print("Error:", error.args[0])
        except (ValueError, OSError) as error:
            print("Error:", error)


def main():
    parser = argparse.ArgumentParser(description="Inventory and Sales Tracker")
    parser.add_argument("--data", type=Path, help="Optional path to a JSON store file")
    args = parser.parse_args()
    path = args.data if args.data is not None else DEFAULT_DATA
    store = start_store(path, args.data is None)
    try:
        run_menu(store, path)
    except (EOFError, KeyboardInterrupt):
        print("\nStopped. Unsaved changes were not written.")


if __name__ == "__main__":
    main()
