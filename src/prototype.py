"""Trace one restock and one sale using three fictional product records."""


def show_product(product):
    status = "Active" if product["active"] else "Inactive"
    print(f"{product['sku']} | {product['name']} | {product['category']} | "
          f"${product['unit_price']:.2f} | Qty: {product['quantity']} | "
          f"Low: {product['low_stock_threshold']} | {status}")


def main():
    products = [
        {"sku": "PEN-001", "name": "Blue Pen", "category": "Stationery",
         "unit_price": 1.50, "quantity": 20, "low_stock_threshold": 5,
         "active": True},
        {"sku": "NOTE-001", "name": "Notebook", "category": "Stationery",
         "unit_price": 3.00, "quantity": 10, "low_stock_threshold": 3,
         "active": True},
        {"sku": "WATER-001", "name": "Water Bottle", "category": "Drinks",
         "unit_price": 1.25, "quantity": 12, "low_stock_threshold": 4,
         "active": True},
    ]

    print("STARTING INVENTORY")
    for product in products:
        show_product(product)

    # Use known valid quantities to make the stock changes easy to follow.
    product = products[0]
    restock_quantity = 5
    product["quantity"] += restock_quantity
    print(f"\nRestock {product['sku']}: added {restock_quantity}; "
          f"quantity now {product['quantity']}.")

    sale_quantity = 4
    subtotal = product["unit_price"] * sale_quantity
    product["quantity"] -= sale_quantity
    print(f"Sale {product['sku']}: {sale_quantity} x "
          f"${product['unit_price']:.2f} = ${subtotal:.2f}")
    print(f"Quantity remaining: {product['quantity']}")
    show_product(product)


if __name__ == "__main__":
    main()
