# Test results

Command: `python -m unittest discover -s tests -v`

27 tests passed; zero failures; zero errors. The sample store independently reports $29.00 and 16 units.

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
