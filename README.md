# Inventory and Sales Tracker

COSC 240-001 final project

A command-line Python program for **Campus Corner**, a fictional store selling school supplies, drinks, and snacks. All product and transaction examples are synthetic.

## Setup and run

Use Python 3.10 or newer. The program uses only the Python standard library; no extra packages are needed. Open a terminal in this folder, which contains `src`, `tests`, and `data`.

```bash
python -m src.main
```

On Windows, `py` can replace `python`. On macOS or Linux, use `python3` if needed. Run the application as a module from the project folder so the imports work.

On the first run, the menu loads the supplied sample store. Option **13** saves changes to `data/store.json`. Later runs load that saved file. The original `data/sample_store.json` remains available as a clean example.

Run the tests:

```bash
python -m unittest discover -s tests -v
```

Run the small calculation prototype with three fictional product records:

```bash
python -m src.prototype
```

It displays the three starting products, restocks five pens, sells four pens for **$6.00**, and shows **21 pens remaining**. This fixed example does not change the saved store.

To start a separate empty practice store, choose a JSON filename that does not exist:

```bash
python -m src.main --data data/practice_store.json
```

## Menu actions

| Option | Action |
| --- | --- |
| 1 | View all products, including inactive products |
| 2 | Add a product |
| 3 | Find a product by SKU |
| 4 | Search part of a product name |
| 5 | Update name, category, price, or low-stock threshold |
| 6 | Deactivate a product |
| 7 | Restock a product |
| 8 | Record a sale |
| 9 | Show low-stock products |
| 10 | Show sales in time order |
| 11 | Show revenue, units sold, product/category totals, and best seller |
| 12 | Show both sales and restocks in time order |
| 13 | Save |
| 14 | Reload the saved file |
| 0 | Quit; offer to save unsaved changes |

## Project charter

**Problem:** A small store needs to know what it has, what it sold, and which items need restocking.

**Scope:** Manage products and stock, record transactions, show reports, and save/reload local JSON. Each product has a SKU, name, category, unit price, quantity, low-stock threshold, and active status.

**Individual work plan:** Review the product rules, understand the transaction methods, check the menu, run the tests, compare the reports with hand calculations, and practice the demonstration. Record actual changes and tests in the personal development log.

**Definition of done:** All listed actions work; rejected actions leave data unchanged; saved data reloads correctly; the test suite passes; the report and slides explain the design; the public repository and final version are identified; the student can demonstrate and explain the program.

## Business rules

- SKUs are stripped of outside spaces and converted to uppercase. A SKU stays reserved after deactivation.
- SKU, name, and category must contain text. Name searches ignore case and outside spaces.
- Prices must be positive and finite. They are rounded to two decimal places and must remain at least $0.01.
- Stock and low-stock thresholds must be nonnegative whole numbers. Sale and restock quantities must be positive whole numbers.
- A sale cannot exceed available stock. Validation happens before stock or history changes.
- Inactive products remain visible in inventory and history, but cannot be sold or restocked. This version does not reactivate them.
- Low stock means an **active** product has quantity less than or equal to its threshold.
- Product updates do not change its SKU or quantity. Use a sale or restock to change stock.
- Every transaction keeps its original product name, category, unit price, quantity, subtotal, identifier, and timestamp. Later edits do not rewrite old sales.
- Revenue counts sales only. Category totals use the category recorded when the sale happened.
- The best seller has the most units sold. If products tie, the alphabetically first SKU wins. No sales means no best seller.

## State trace and exact output

The synthetic pen example starts with 20 pens at $1.50 each. The prototype runs the restock and valid sale below; the final menu and tests also check the rejected oversell.

| Action | Quantity before | Change | Quantity after | Sale subtotal |
| --- | ---: | ---: | ---: | ---: |
| Restock | 20 | +5 | 25 | Not a sale |
| Sell | 25 | -4 | 21 | $6.00 |
| Attempt to sell 99 | 21 | Rejected | 21 | No new sale |

Exact pen inventory line in the supplied sample:

```text
PEN-001 | Blue Pen | Stationery | $1.50 | Qty: 21 | Low: 5 | Active
```

Exact pen receipt line in the supplied sample:

```text
T0002 | SALE | PEN-001 | Blue Pen | Qty: 4 | Unit: $1.50 | Total: $6.00 | 2026-01-15T09:01:00
```

The timestamp above is part of the fictional example data. New transactions use the computer's local date and time.

The full sample contains five products, four sales, and one restock. Its verified totals are **$29.00 revenue** and **16 units sold**. `BAR-001` is the best seller with six units, and it is the only low-stock product.

## Program structure

| File | Main job |
| --- | --- |
| `src/models.py` | Validate product fields; define `Product`, `Transaction`, `Sale`, and `Restock` |
| `src/inventory.py` | Keep products by SKU and transaction records in a list; handle store actions |
| `src/reports.py` | Format inventory/history; calculate sales totals and the recursive check |
| `src/storage.py` | Validate, save, and load a complete JSON snapshot |
| `src/main.py` | Read user input and run the repeating menu |
| `src/prototype.py` | Show three product records, one restock, one sale, the subtotal, and remaining stock |
| `tests/` | Test normal actions, boundaries, failures, and the real menu |
| `data/sample_store.json` | Provide the original synthetic example |

Products are held in a dictionary keyed by SKU. Transaction snapshots are dictionaries in a list. The `sales` property selects the sale records from that history. The history report rebuilds a `Sale` or `Restock` object and calls the same `describe()` method on either one. That is the program's polymorphic behavior.

### Simple class diagram

```mermaid
classDiagram
    direction TB
    class Product {
        sku
        name
        category
        unit_price
        quantity
        low_stock_threshold
        active
        sell(quantity)
        restock(quantity)
        update(name, category, price, threshold)
        is_low_stock()
    }
    class Transaction {
        id
        sku
        quantity
        unit_price
        subtotal
        timestamp
        describe()
    }
    class Sale {
        describe()
    }
    class Restock {
        describe()
    }
    Transaction <|-- Sale
    Transaction <|-- Restock
```

### Implementation and testing sequence

The sequence for building or reviewing this version is:

1. Check the validation helpers and `Product` rules with valid, blank, and invalid values.
2. Check product management and the `Sale`/`Restock` transactions, including unchanged state after rejection.
3. Compare inventory and sales reports with known quantities and hand-calculated totals.
4. Check JSON saving and loading, including missing files and invalid records.
5. Connect the menu to those modules, then run the complete tests and save-quit-restart demonstration.

This is the implementation and testing order for the current version; it does not claim past weekly completion dates.

### Workflow pseudocode

**Add product**

```text
Read the product fields.
Normalize the SKU and reject a duplicate.
Validate every field by creating a Product.
Store the valid product in the SKU dictionary.
```

**Restock**

```text
Find the product and validate the transaction details.
Check that the product is active and quantity is positive.
Increase stock and append the prepared restock record.
Return the record for display.
```

**Record sale**

```text
Find the product and prepare a validated receipt.
Check active status and available stock before changing anything.
Reduce stock and append the sale record.
Return the receipt for display.
```

**Inventory report**

```text
Visit products in SKU order.
Format each product's current fields, including its active status.
Join the lines and return the report text.
```

### Recursion

`recursive_quantity_total` totals quantities from sales records. An empty list returns zero; a list containing one record returns that quantity. A longer list is split into two smaller halves and their totals are added. The comments identify the base and recursive cases. Splitting into halves keeps the number of waiting calls small. The report also calculates units with an ordinary loop so the two results can be compared.

## JSON and error handling

The JSON snapshot has three top-level keys: `schema_version`, `products`, and `transactions`. The schema version is `1`; products and transactions are lists of dictionaries. Each product row contains all seven product fields. Each transaction row contains `id`, `type`, `sku`, `product_name`, `category`, `quantity`, `unit_price`, `subtotal`, and `timestamp`.

Products and transaction history are saved together in one file to keep them consistent. Saving writes a temporary file and then replaces the destination. The program validates all loaded rows before returning a new store. The menu only replaces its current store after the whole load succeeds.

A missing file returns an empty store. The default first run uses the supplied synthetic sample. A malformed startup file produces an error message and an empty store without changing the file. A failed reload preserves the current in-memory store. Invalid numeric input is reported and the menu continues. Exception handlers name the relevant error types; there is no bare `except`.

## Course milestone coverage

This table maps the current version to the course weeks. It describes present features, not dates when work was completed or a claim of past weekly commits.

| Course week | Requirement covered in this version |
| --- | --- |
| 2 | Folder structure, ignore rules, project charter, subtotal prototype |
| 3 | Product fields, three prototype records, five sample products, stock/subtotal calculation, state trace, and exact output examples |
| 4 | Validation and rejection without partial changes |
| 5 | Small workflows, pseudocode, menu plan |
| 6 | Repeating menu and separate functions |
| 7 | Normalized SKUs, partial name search, readable prices |
| 8 | Product dictionary, transaction dictionaries, updates and reports |
| 9 | Product class and class diagram |
| 10 | Specific exceptions and automated tests |
| 11 | Modules, integration, and main guards |
| 12 | JSON save/reload, missing and damaged file handling |
| 13 | Transaction inheritance and polymorphic history |
| 14 | Recursive helper and failure tests |
| 15 | Sales analysis, report, slides, and demonstration plan |
| 16 | Local verification; repository created, final publication, commit identifier and clean-clone check pending |

## Development log for this version

| Build stage | Work completed and checked |
| --- | --- |
| Product and storage rules | Implemented validation, stock changes, transaction classes, and safe JSON loading/saving |
| Menu and reports | Connected the menu, search, update, deactivation, totals, and recursive check |
| Verification | Ran 24 automated behavior tests and three menu integration tests, including a separate-process restart |
| Documentation | Recorded the sample calculations, test evidence, architecture, and demonstration instructions |

**AI and contributions:** OpenAI ChatGPT assisted with code, testing, and documentation. The student provided the requirements, created the GitHub repository, extracted the project, and reviewed the documents. Earlier weekly commits and independent code changes have not been verified. The individual contribution record and relevant AI chat links are submitted separately in Canvas.

## Limitations

- One person runs the local program at a time. Concurrent users are not supported.
- Monetary values use Python numbers rounded to two decimal places. This is a course project, not an accounting or payment system.
- There are no taxes, discounts, refunds, login accounts, or product reactivation.
- Timestamps use the computer's local time and do not store a time zone.
- Data validation checks fields and transaction consistency; it cannot prove that manually edited stock counts reflect a real physical inventory.

## Test evidence

The command above completed with **27 tests passed, zero failures, and zero errors**. The table below records the input, expected result, and observed assertion result for each case. Unit-test fixtures are separate from the bundled sample; the $11.75 fixture therefore has different totals from the sample store's $29.00.

| # | Case and input | Expected | Actual | Result |
| --- | --- | --- | --- | --- |
| 1 | Normalize and find SKU: Add '  p200  ' at $1.25; find ' p200 ' | SKU P200; quantity 0; price shown as 1.25 | SKU P200; quantity 0; price shown as 1.25 | PASS |
| 2 | Duplicate SKU: Add ' p100 ' when P100 already exists | ValueError; products and history unchanged | ValueError; products and history unchanged | PASS |
| 3 | Blank fields: Whitespace-only SKU, name, or category | Every blank field rejected; store unchanged | Every blank field rejected; store unchanged | PASS |
| 4 | Invalid prices: 0, -1, NaN, +/-infinity, True, 'abc' | Every invalid price raises ValueError | Every invalid price raised ValueError | PASS |
| 5 | Stock and threshold validation: -1, 1.5, True, 'two'; boundary 0 | Invalid values rejected; zero stock and threshold accepted | Invalid values rejected; zero stock and threshold accepted | PASS |
| 6 | Valid restock: 10 notebooks; restock 4 at $2.50 | 14 in stock; one restock worth $10.00; no sales | 14 in stock; one restock worth $10.00; no sales | PASS |
| 7 | Valid sale: Sell 3 of 10 notebooks at $2.50 | 7 left; subtotal $7.50; one sale with ID/timestamp | 7 left; subtotal $7.50; one sale with ID/timestamp | PASS |
| 8 | Oversell rejection: Sell 11 when stock is 10 | ValueError; stock and history unchanged | ValueError; stock and history unchanged | PASS |
| 9 | Invalid transaction quantities: Restock/sell 0, -2, 1.5, True, or 'three' | Every invalid action rejected; full state unchanged | Every invalid action rejected; full state unchanged | PASS |
| 10 | Exact-stock sale: Sell all 10 notebooks at $2.50 | Quantity 0; subtotal $25.00; low-stock flag true | Quantity 0; subtotal $25.00; low-stock flag true | PASS |
| 11 | Historical sale preservation: Sell 2 at $2.50; rename/change category and price to $4.00 | Old Notebook/Stationery sale remains $5.00; stock 8 | Old Notebook/Stationery sale remains $5.00; stock 8 | PASS |
| 12 | Atomic update: Valid new name/category/price but threshold -1 | ValueError; no product field or history changed | ValueError; no product field or history changed | PASS |
| 13 | Deactivate product: Sell 1, deactivate, then try sale/restock/reusing SKU | Existing sale retained; all three new actions rejected | Existing sale retained; all three new actions rejected | PASS |
| 14 | Partial-name search: Search '  NoTe  ' against Notebook, Pocket Notebook, Water | Only P100 and P200 returned; blank search rejected | Only P100 and P200 returned; blank search rejected | PASS |
| 15 | Low-stock boundary: Active qty3/threshold3, active qty4/threshold3, inactive qty0 | Only active product at threshold appears | Only active product at threshold appears | PASS |
| 16 | Independent report totals: Five products; 2 notebooks, 3 pens, 1 juice sold; plus restock | 6 units; $11.75; Stationery $8.75; Drinks $3.00; best P200 | 6 units; $11.75; Stationery $8.75; Drinks $3.00; best P200 | PASS |
| 17 | Best-seller tie and empty state: A100 and Z100 each sell 2; Z100 has more revenue | Tie winner A100; empty store has no best seller and zero totals | Tie winner A100; empty store has no best seller and zero totals | PASS |
| 18 | Polymorphic transaction history: One sale and one restock through describe() | Sale/Restock subclasses; correct SALE/RESTOCK descriptions in report | Sale/Restock subclasses; correct SALE/RESTOCK descriptions in report | PASS |
| 19 | Recursion: Empty records; sale quantities [2,1,3] | Empty total 0; recursive total 6 equals normal units report | Empty total 0; recursive total 6 equals normal units report | PASS |
| 20 | Save/reload: Products, sale, restock, and inactive status saved and reloaded | All fields/history preserved; $5.00/2units; next ID unique | All fields/history preserved; $5.00/2units; next ID unique | PASS |
| 21 | Missing file: Load nonexistent JSON path | Empty products dictionary and transaction list | Empty products dictionary and transaction list | PASS |
| 22 | Malformed JSON: Load '{ broken JSON' over existing valid store | ValueError; same original store object and contents retained | ValueError; same original store object and contents retained | PASS |
| 23 | Invalid JSON records: Negative stock, missing name, duplicate SKU/ID, wrong subtotal, unknown SKU/type | All seven malformed datasets rejected; existing store retained | All seven malformed datasets rejected; existing store retained | PASS |
| 24 | Chronological reports: Transactions dated Jan3, Jan1, Jan2 in insertion order | History Jan1/Jan2/Jan3; sales Jan2/Jan3; restock omitted from sales | History Jan1/Jan2/Jan3; sales Jan2/Jan3; restock omitted from sales | PASS |
| 25 | Complete menu and restart: Add/restock/sell/oversell/search/update/deactivate/save/reload; restart in a new process | Inactive product with quantity 3; old sale $2.50/2 units retained | Inactive product with quantity 3; old sale $2.50/2 units retained | PASS |
| 26 | Invalid menu input: Bad price, fractional quantity, blank name, unknown SKU, invalid menu option | Helpful errors; menu continues; no products or transactions added | Helpful errors; menu continued; no products or transactions added | PASS |
| 27 | Failed reload through menu: Malformed JSON and missing product fields while current stock/history exist | Current store and damaged disk file both unchanged | Current store and damaged disk file both unchanged | PASS |

See `docs/test_output.txt` for the actual prototype and automated test output. The report, presentation, and individual contribution record are separate Canvas deliverables.
