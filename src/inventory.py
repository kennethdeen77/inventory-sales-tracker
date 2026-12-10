"""Manage products and record transactions without partial changes."""

from datetime import datetime

from .models import Product, Sale, Restock, clean_text, normalize_sku


class Inventory:
    def __init__(self, products=None, transactions=None):
        self.products = {} if products is None else products
        self.transactions = [] if transactions is None else transactions

    @property
    def sales(self):
        return [row for row in self.transactions if row["type"] == "sale"]

    def add_product(self, sku, name, category, unit_price, quantity=0,
                    low_stock_threshold=5):
        sku = normalize_sku(sku)
        if sku in self.products:
            raise ValueError("That SKU already exists.")
        product = Product(sku, name, category, unit_price, quantity,
                          low_stock_threshold)
        self.products[sku] = product
        return product

    def get_product(self, sku):
        sku = normalize_sku(sku)
        if sku not in self.products:
            raise KeyError(f"Product {sku} was not found.")
        return self.products[sku]

    def search_products(self, query):
        query = clean_text(query, "Search text").casefold()
        matches = []
        for sku in sorted(self.products):
            product = self.products[sku]
            if query in product.name.casefold():
                matches.append(product)
        return matches

    def update_product(self, sku, name, category, unit_price, low_stock_threshold):
        product = self.get_product(sku)
        product.update(name, category, unit_price, low_stock_threshold)
        return product

    def deactivate_product(self, sku):
        product = self.get_product(sku)
        product.active = False
        return product

    def next_transaction_id(self):
        largest = 0
        for row in self.transactions:
            number = int(row["id"][1:])
            if number > largest:
                largest = number
        return f"T{largest + 1:04d}"

    def restock(self, sku, quantity):
        product = self.get_product(sku)
        transaction = Restock(
            self.next_transaction_id(), product.sku, product.name,
            product.category, quantity, product.unit_price,
            datetime.now().isoformat(timespec="seconds"))
        record = transaction.to_dict()
        product.restock(quantity)
        self.transactions.append(record)
        return record.copy()

    def record_sale(self, sku, quantity):
        product = self.get_product(sku)
        # Create and validate the receipt before reducing stock.
        transaction = Sale(
            self.next_transaction_id(), product.sku, product.name,
            product.category, quantity, product.unit_price,
            datetime.now().isoformat(timespec="seconds"))
        record = transaction.to_dict()
        product.sell(quantity)
        self.transactions.append(record)
        return record.copy()
