# Jersey Bank Holidays Scraper

Scrapes bank holiday dates for Jersey from the official site and returns a clean table ready for Alteryx. Simple, robust, and easy to maintain.

## What it does

- Scrapes bank holiday data from https://www.gov.je/Leisure/Events/WhatsOn/pages/bankholidaydates.aspx
- Extracts holiday name and date, computes day of week
- Formats date as dd/mm/yyyy and adds a Year column
- Works best inside the Alteryx Python tool (no file needed)
- Optional CLI: print CSV to stdout or save to file

## Output schema

Columns returned by the scraper (in this order):

- Date (dd/mm/yyyy)
- Holiday (string)
- Day (string, e.g. Monday)
- Year (integer)

## Using in Alteryx (Python tool) — recommended

Option A — Write directly to the next tool (no file):

```python
from jersey_bank_holidays import write_to_alteryx_output

# Writes to Output Anchor 1
rows = write_to_alteryx_output(anchor=1, quiet=True)
```

Option B — Get a DataFrame, do optional transforms, then write:

```python
from jersey_bank_holidays import scrape_jersey_bank_holidays
from ayx import Alteryx

df = scrape_jersey_bank_holidays(quiet=True)
# df is a pandas DataFrame with columns: Date, Holiday, Day, Year
Alteryx.write(df, 1)  # Output Anchor 1
```

Notes:
- The `ayx` package is available inside the Alteryx Python tool environment.
- `quiet=True` suppresses non-essential logs; errors are written to stderr.

## Example output

The CSV file will contain these columns:
- **Date**: Bank holiday date in dd/mm/yyyy format
- **Holiday**: Name of the bank holiday
- **Day**: Day of the week
- **Year**: Year (for easy filtering in Alteryx)

## Example Output

```
Date        Holiday                 Day        Year
01/01/2025  New Year's Day         Wednesday  2025
18/04/2025  Good Friday            Friday     2025
21/04/2025  Easter Monday          Monday     2025
...
```

## CLI usage (optional)

If you run this outside Alteryx, first install dependencies:
```
pip install -r requirements.txt
```

Friendly console + CSV file:
```
python jersey_bank_holidays.py
```

Print only CSV to stdout (for piping):
```
python jersey_bank_holidays.py --stdout
```

Skip saving a file but keep console view:
```
python jersey_bank_holidays.py --no-file
```

Custom output path:
```
python jersey_bank_holidays.py --output .\out\jersey_bh.csv
```