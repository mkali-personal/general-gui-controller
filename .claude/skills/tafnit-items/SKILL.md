---
name: tafnit-items
description: Turn a supplier quote (PDF, CSV or Excel) into the items Excel file that kalirkosh_web.py fills into Tafnit. Use when the user gives a path to a quote and wants the items file for kalirkosh / Tafnit.
argument-hint: <path to quote .pdf/.csv/.xlsx> [food]
allowed-tools: Read, Write, Bash(uv run python *)
---

# Quote → Tafnit items file

Input: `$ARGUMENTS` — a path to a quote (PDF, CSV, XLS/XLSX). If the word `food` follows the path,
make a **food** order file; otherwise a **scientific** one (the usual case: kalirkosh_web.py asks
for an items file only in scientific orders; in food orders it reads the quote file itself).
If no path was given, ask for one.

Output: `<quote name>_tafnit_items.xlsx` in the same folder as the quote. If that file already
exists, ask before overwriting. If writing .xlsx fails for any reason, write
`<quote name>_tafnit_items.csv` instead (UTF-8 **with BOM**, `encoding='utf-8-sig'`, so Excel shows
Hebrew correctly). A CSV loses leading zeros of part numbers when all ids in the file are digits —
if so, mention it to the user.

## The format kalirkosh_web.py expects

(Defined by `parse_quote_table` in `core/quote_parsing.py` — read it if anything below seems off.)

One sheet only (with more sheets the script stops and asks), header in the first row, one row per
item, nothing else (no title rows, no totals, no shipping notes below the table).

**Scientific** — columns, in this order:

| column        | content |
|---------------|---------|
| `id`          | supplier's part / catalog number (text; keep leading zeros, so write it as a string) |
| `description` | item description, one line, as in the quote (it goes to Tafnit as-is; `*` is removed) |
| `quantity`    | number of units (plain number) |
| `price`       | **unit** price, before discount, plain number without currency sign (e.g. `250.5`, not `250.50 USD`) |
| `discount`    | discount percent as a number, e.g. `10` for 10%; `0` if none |

**Food** — columns `description`, `quantity`, `price`, `note`, `discount`. Here `price` is the unit
price **including VAT** (the script divides it by 1.18 itself); `note` is optional free text per item.

## Rules that come from how the script reads the file

- Write plain numbers in `quantity`, `price` and `discount`, not text.
- **Discount**: a value below 1 is read as a fraction and multiplied by 100 (0.1 → 10%). So a
  discount of less than 1% (e.g. 0.5%) would become 50%: in that case put `0` in `discount` and
  write the already-discounted unit price in `price` instead.
- A discount given for the whole quote (not per line) goes on every line.
- If the quote shows only a line total, `price` = line total ÷ quantity.
- Rows with an empty or zero quantity are dropped, and so are rows whose description is `total`.
- Shipping, handling or other fees that the quote lists as lines and that must be ordered: keep them
  as items (quantity 1). Lines that are just text (headers, notes, subtotals, VAT, grand total): drop.
- An item whose description runs over several lines in the PDF is one item: join the lines with a space.
- Keep the quote's currency as is; do not convert.
- Do not invent anything. If a value can't be read with confidence (blurry scan, cut-off table,
  ambiguous column), say which and ask rather than guess.

## Steps

1. Read the quote:
   - PDF: read it with the Read tool (use the `pdf` skill if it's a scan or the table doesn't come
     through). Read every page — item tables often continue on the next page.
   - CSV / Excel: read it with `uv run python -c "import pandas as pd; ..."` from the repository root
     (for Excel, look at all sheets and find the item table; the header may not be in row 1).
2. Build the rows by the rules above.
3. Write the file with pandas + openpyxl through the project's environment, from the repository root:
   `uv run python -c "..."` (or a short script in the scratchpad). Write `id` as text.
   Set reasonable column widths so the file is easy to look over.
4. Check it as kalirkosh_web.py will read it:
   ```
   uv run python .claude/skills/tafnit-items/check_items.py "<output file>"          # scientific
   uv run python .claude/skills/tafnit-items/check_items.py "<output file>" --food   # food
   ```
   Compare the printed rows and total with the quote's own subtotal (before VAT and shipping, unless
   those were kept as items). If they differ, find out why and fix it, or explain the difference.
5. Tell the user: the output path, the number of items, the total vs. the quote's total, anything
   dropped or uncertain, and that when kalirkosh_web.py asks "rosh electroptics format", the answer
   for this file is **n**.
