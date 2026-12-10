"""Save and load one complete inventory snapshot in JSON."""

import json
import os
from pathlib import Path
import tempfile

from .inventory import Inventory
from .models import Product, transaction_from_dict


def inventory_from_dict(data):
    fields = {"schema_version", "products", "transactions"}
    if not isinstance(data, dict) or set(data) != fields:
        raise ValueError("The data file has missing or unexpected top-level fields.")
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise ValueError("Unsupported data-file version.")
    if not isinstance(data["products"], list) or not isinstance(data["transactions"], list):
        raise ValueError("Products and transactions must be JSON lists.")

    products = {}
    for row in data["products"]:
        product = Product.from_dict(row)
        if product.sku in products:
            raise ValueError("The data file contains a duplicate SKU.")
        products[product.sku] = product

    transactions = []
    used_ids = set()
    for row in data["transactions"]:
        transaction = transaction_from_dict(row)
        if transaction.id in used_ids:
            raise ValueError("The data file contains a duplicate transaction ID.")
        if transaction.sku not in products:
            raise ValueError("A transaction refers to an unknown product SKU.")
        used_ids.add(transaction.id)
        transactions.append(transaction.to_dict())

    # Only return after every row is valid. The caller's current data is untouched.
    return Inventory(products, transactions)


def load_store(path):
    path = Path(path)
    try:
        with path.open("r", encoding="utf-8") as source:
            data = json.load(source)
    except FileNotFoundError:
        return Inventory()
    return inventory_from_dict(data)


def save_store(store, path):
    path = Path(path)
    data = {
        "schema_version": 1,
        "products": [product.to_dict() for product in store.products.values()],
        "transactions": store.transactions,
    }
    inventory_from_dict(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None
    try:
        # Keep stock and history in the same snapshot, then replace it in one step.
        with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=path.parent,
                prefix=path.name + ".", suffix=".tmp", delete=False) as output:
            temporary_path = Path(output.name)
            json.dump(data, output, indent=2, allow_nan=False)
            output.write("\n")
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
