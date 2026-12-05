"""Check an items file the way kalirkosh_web.py will read it.

Usage (from the repository root):
    uv run python .claude/skills/tafnit-items/check_items.py <items.xlsx|items.csv> [--food]

Prints the table exactly as kalirkosh_web.py will fill it into Tafnit, plus the total, so it can be
compared with the quote. Exits with code 1 if the file cannot be read.
"""
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

import pandas as pd  # noqa: E402

from core.quote_parsing import load_tabular_data, parse_quote_table  # noqa: E402


def main() -> int:
    sys.stdout.reconfigure(encoding='utf-8')  # Hebrew descriptions
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1:
        print(__doc__)
        return 1
    scientific = '--food' not in sys.argv
    path = args[0]

    if path.lower().endswith(('.xlsx', '.xls')) and len(pd.ExcelFile(path).sheet_names) != 1:
        print("[ERROR] The file has more than one sheet; kalirkosh_web.py would stop to ask which one. "
              "Keep only the items sheet.")
        return 1

    df = parse_quote_table(load_tabular_data(path), rosh_electroptics_format=False, scientific=scientific)
    if df.empty:
        print("[ERROR] No items were read (are the quantities filled in?).")
        return 1

    pd.set_option('display.width', 200)
    pd.set_option('display.max_colwidth', 60)
    print(df.to_string())

    problems = []
    for i, row in df.iterrows():
        if pd.isna(row['price']):
            problems.append(f"row {i}: price is empty or not a number")
        if pd.isna(row['quantity']):
            problems.append(f"row {i}: quantity is not a number")
    if problems:
        print("\n[ERROR] " + "\n[ERROR] ".join(problems))
        return 1

    line_totals = df['quantity'] * df['price'] * (1 - df['discount'].fillna(0) / 100)
    print(f"\n{len(df)} items. Total after discounts"
          f"{' (prices without VAT, as Tafnit gets them)' if not scientific else ''}: {line_totals.sum():,.2f}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
