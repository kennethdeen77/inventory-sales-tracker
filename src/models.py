"""Product rules and the shared transaction interface."""

import math
from datetime import datetime


def clean_text(value, field_name):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} cannot be blank.")
    return value.strip()


def normalize_sku(sku):
    return clean_text(sku, "SKU").upper()


def validate_price(value):
    if type(value) not in (int, float):
        raise ValueError("Price must be a positive number.")
    try:
        price = float(value)
    except OverflowError:
        raise ValueError("Price is too large.") from None
    if not math.isfinite(price) or price <= 0:
        raise ValueError("Price must be a positive, finite number.")
    price = round(price, 2)
    if price <= 0:
        raise ValueError("Price must be at least $0.01.")
    return price


def validate_quantity(value, field_name="Quantity", minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError(f"{field_name} must be a whole number of at least {minimum}.")
    return value


class Product:
    def __init__(self, sku, name, category, unit_price, quantity=0,
                 low_stock_threshold=5, active=True):
        self.sku = normalize_sku(sku)
        self.name = clean_text(name, "Name")
        self.category = clean_text(category, "Category")
        self.unit_price = validate_price(unit_price)
        self.quantity = validate_quantity(quantity)
        self.low_stock_threshold = validate_quantity(
            low_stock_threshold, "Low-stock threshold")
        if type(active) is not bool:
            raise ValueError("Active status must be true or false.")
        self.active = active

    def is_low_stock(self):
        return self.active and self.quantity <= self.low_stock_threshold

    def restock(self, quantity):
        quantity = validate_quantity(quantity, "Restock quantity", 1)
        if not self.active:
            raise ValueError("Cannot restock an inactive product.")
        self.quantity += quantity

    def sell(self, quantity):
        quantity = validate_quantity(quantity, "Sale quantity", 1)
        if not self.active:
            raise ValueError("Cannot sell an inactive product.")
        if quantity > self.quantity:
            raise ValueError("Not enough stock for this sale.")
        self.quantity -= quantity

    def update(self, name, category, unit_price, low_stock_threshold):
        # Validate all new values before changing any stored field.
        new_name = clean_text(name, "Name")
        new_category = clean_text(category, "Category")
        new_price = validate_price(unit_price)
        new_threshold = validate_quantity(
            low_stock_threshold, "Low-stock threshold")
        self.name = new_name
        self.category = new_category
        self.unit_price = new_price
        self.low_stock_threshold = new_threshold

    def to_dict(self):
        return {
            "sku": self.sku,
            "name": self.name,
            "category": self.category,
            "unit_price": self.unit_price,
            "quantity": self.quantity,
            "low_stock_threshold": self.low_stock_threshold,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, row):
        fields = {"sku", "name", "category", "unit_price", "quantity",
                  "low_stock_threshold", "active"}
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError("A product row has missing or unexpected fields.")
        return cls(row["sku"], row["name"], row["category"], row["unit_price"],
                   row["quantity"], row["low_stock_threshold"], row["active"])


class Transaction:
    transaction_type = "transaction"

    def __init__(self, transaction_id, sku, product_name, category,
                 quantity, unit_price, timestamp):
        self.id = clean_text(transaction_id, "Transaction ID")
        if (not self.id.startswith("T") or not self.id[1:].isdigit()
                or int(self.id[1:]) < 1):
            raise ValueError("Transaction ID must be T followed by a positive number.")
        self.sku = normalize_sku(sku)
        self.product_name = clean_text(product_name, "Product name")
        self.category = clean_text(category, "Category")
        self.quantity = validate_quantity(quantity, "Transaction quantity", 1)
        self.unit_price = validate_price(unit_price)
        self.timestamp = clean_text(timestamp, "Timestamp")
        try:
            parsed_time = datetime.fromisoformat(self.timestamp)
        except ValueError:
            raise ValueError("Timestamp must be a valid ISO date and time.") from None
        if (parsed_time.tzinfo is not None
                or parsed_time.isoformat(timespec="seconds") != self.timestamp):
            raise ValueError("Timestamp must use local time, such as 2026-01-01T12:00:00.")
        # Reject an overflowing total before a transaction can change stock.
        try:
            self.subtotal = round(self.unit_price * self.quantity, 2)
        except OverflowError:
            raise ValueError("Transaction total is too large.") from None
        if not math.isfinite(self.subtotal):
            raise ValueError("Transaction total must be finite.")

    def to_dict(self):
        return {
            "id": self.id,
            "type": self.transaction_type,
            "sku": self.sku,
            "product_name": self.product_name,
            "category": self.category,
            "quantity": self.quantity,
            "unit_price": self.unit_price,
            "subtotal": self.subtotal,
            "timestamp": self.timestamp,
        }

    def describe(self):
        return f"{self.id} | {self.sku} | Qty: {self.quantity} | {self.timestamp}"


class Sale(Transaction):
    transaction_type = "sale"

    def describe(self):
        return (f"{self.id} | SALE | {self.sku} | {self.product_name} | "
                f"Qty: {self.quantity} | Unit: ${self.unit_price:.2f} | "
                f"Total: ${self.subtotal:.2f} | {self.timestamp}")


class Restock(Transaction):
    transaction_type = "restock"

    def describe(self):
        return (f"{self.id} | RESTOCK | {self.sku} | {self.product_name} | "
                f"Qty: {self.quantity} | Unit: ${self.unit_price:.2f} | "
                f"Stock value: ${self.subtotal:.2f} | {self.timestamp}")


def transaction_from_dict(row):
    fields = {"id", "type", "sku", "product_name", "category", "quantity",
              "unit_price", "subtotal", "timestamp"}
    if not isinstance(row, dict) or set(row) != fields:
        raise ValueError("A transaction row has missing or unexpected fields.")
    if row["type"] == "sale":
        transaction_class = Sale
    elif row["type"] == "restock":
        transaction_class = Restock
    else:
        raise ValueError("Transaction type must be sale or restock.")
    transaction = transaction_class(
        row["id"], row["sku"], row["product_name"], row["category"],
        row["quantity"], row["unit_price"], row["timestamp"])
    if type(row["subtotal"]) not in (int, float) or row["subtotal"] != transaction.subtotal:
        raise ValueError("Transaction subtotal does not match price times quantity.")
    return transaction
