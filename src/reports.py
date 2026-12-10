"""Readable inventory and sales reports for the small store."""

from .models import transaction_from_dict


def inventory_line(product):
    status = "Active" if product.active else "Inactive"
    return (f"{product.sku} | {product.name} | {product.category} | "
            f"${product.unit_price:.2f} | Qty: {product.quantity} | "
            f"Low: {product.low_stock_threshold} | {status}")


def inventory_report(store):
    lines = ["CURRENT INVENTORY"]
    for sku in sorted(store.products):
        lines.append(inventory_line(store.products[sku]))
    if len(lines) == 1:
        lines.append("No products yet.")
    return "\n".join(lines)


def low_stock_report(store):
    lines = ["LOW STOCK (active products at or below their threshold)"]
    for sku in sorted(store.products):
        product = store.products[sku]
        if product.is_low_stock():
            lines.append(inventory_line(product))
    if len(lines) == 1:
        lines.append("No low-stock products.")
    return "\n".join(lines)


def chronological_rows(records):
    return sorted(records, key=lambda row: (row["timestamp"], int(row["id"][1:])))


def sales_report(store):
    lines = ["SALES HISTORY"]
    for row in chronological_rows(store.sales):
        lines.append(transaction_from_dict(row).describe())
    if len(lines) == 1:
        lines.append("No sales yet.")
    return "\n".join(lines)


def transaction_report(store):
    lines = ["ALL TRANSACTIONS"]
    for row in chronological_rows(store.transactions):
        # Both subclasses answer the same describe() call in their own way.
        transaction = transaction_from_dict(row)
        lines.append(transaction.describe())
    if len(lines) == 1:
        lines.append("No transactions yet.")
    return "\n".join(lines)


def recursive_quantity_total(records):
    # Base cases: an empty list totals zero; one record supplies its quantity.
    if len(records) == 0:
        return 0
    if len(records) == 1:
        return records[0]["quantity"]
    # Recursive case: add the totals of two smaller halves of the list.
    middle = len(records) // 2
    return (recursive_quantity_total(records[:middle])
            + recursive_quantity_total(records[middle:]))


def sales_summary(store):
    revenue = 0.0
    units_sold = 0
    by_product = {}
    by_category = {}
    for row in store.sales:
        revenue = round(revenue + row["subtotal"], 2)
        units_sold += row["quantity"]
        for group, key in ((by_product, row["sku"]),
                           (by_category, row["category"])):
            if key not in group:
                group[key] = {"units": 0, "revenue": 0.0}
            group[key]["units"] += row["quantity"]
            group[key]["revenue"] = round(
                group[key]["revenue"] + row["subtotal"], 2)

    best_seller = None
    # Sorted SKUs make the alphabetically first SKU win a tie in units sold.
    for sku in sorted(by_product):
        if (best_seller is None
                or by_product[sku]["units"] > by_product[best_seller]["units"]):
            best_seller = sku
    return {"revenue": revenue, "units_sold": units_sold,
            "by_product": by_product, "by_category": by_category,
            "best_seller": best_seller}


def summary_report(store):
    summary = sales_summary(store)
    lines = ["SALES TOTALS",
             f"Revenue: ${summary['revenue']:.2f}",
             f"Units sold: {summary['units_sold']}",
             f"Recursive units check: {recursive_quantity_total(store.sales)}",
             "\nBY PRODUCT"]
    for sku in sorted(summary["by_product"]):
        row = summary["by_product"][sku]
        lines.append(f"{sku} | Units: {row['units']} | Revenue: ${row['revenue']:.2f}")
    if not summary["by_product"]:
        lines.append("No sales yet.")
    lines.append("\nBY CATEGORY (category recorded at the time of sale)")
    for category in sorted(summary["by_category"]):
        row = summary["by_category"][category]
        lines.append(f"{category} | Units: {row['units']} | Revenue: ${row['revenue']:.2f}")
    if not summary["by_category"]:
        lines.append("No sales yet.")
    winner = summary["best_seller"] or "None"
    lines.append(f"\nBest seller: {winner}")
    lines.append("Rank by units sold; alphabetical SKU breaks ties.")
    return "\n".join(lines)
