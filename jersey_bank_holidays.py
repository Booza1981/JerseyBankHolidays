#!/usr/bin/env python3
"""
Jersey Bank Holiday Scraper

A simple script to scrape bank holiday data from the Jersey government website.
Outputs a table with date (dd/mm/yyyy), holiday name, day of week, and year.

Created for use with Alteryx - keeps processing simple and data clean.
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime
import re
import unicodedata
import argparse
import sys
import string

def scrape_jersey_bank_holidays(quiet: bool = False):
    """
    Scrape bank holiday data from Jersey government website
    
    Returns:
        pandas.DataFrame: Table with columns: Date, Holiday, Day, Year
    """
    
    url = "https://www.gov.je/Leisure/Events/WhatsOn/pages/bankholidaydates.aspx"
    
    try:
        # Fetch the webpage
        response = requests.get(url)
        response.raise_for_status()
        
        # Parse the HTML
        soup = BeautifulSoup(response.content, 'html.parser')
        
        holidays = []

        # Helpers to normalize text: remove control/format chars, normalize unicode, collapse whitespace
        def normalize_text(txt: str) -> str:
            if not txt:
                return ''
            # Unicode normalization
            txt = unicodedata.normalize('NFKC', txt)
            # Remove control (Cc) and format (Cf) characters (includes ZWSPs, BOM, etc.)
            txt = ''.join(ch for ch in txt if unicodedata.category(ch) not in ('Cc', 'Cf'))
            # Normalize NBSP and collapse whitespace
            txt = txt.replace('\xa0', ' ')
            txt = re.sub(r'\s+', ' ', txt).strip()
            return txt

        # Process all tables in document order and try to infer the year for each table
        last_seen_year = None

        def search_year_in_text(text: str):
            text = normalize_text(text)
            m = re.search(r'20\d{2}', text)
            return int(m.group()) if m else None

        def prefer_prev_heading(tbl):
            """Prefer higher-level headings first (h3, then h2, then h1), avoid h4 dates."""
            for tag in ['h3', 'h2', 'h1']:
                h = tbl.find_previous(tag)
                if h:
                    y = search_year_in_text(h.get_text())
                    if y:
                        return y
            # As a very last resort, consider h4 if it actually includes a year
            h4 = tbl.find_previous('h4')
            if h4:
                y = search_year_in_text(h4.get_text())
                if y:
                    return y
            return None

        def infer_year_for_table(tbl):
            """Try several strategies to find a 4-digit year for a table."""
            # 1) Look for the nearest higher-level heading first
            y = prefer_prev_heading(tbl)
            if y:
                return y

            # 2) Look for a caption inside the table
            caption = tbl.find('caption')
            if caption:
                y = search_year_in_text(caption.get_text())
                if y:
                    return y

            # 3) Look for any 4-digit year inside the table text
            y = search_year_in_text(tbl.get_text())
            if y:
                return y

            # 4) Look at the previous paragraph or strong/div text
            prev_p = tbl.find_previous(['p', 'strong', 'div'])
            if prev_p:
                y = search_year_in_text(prev_p.get_text())
                if y:
                    return y

            # If nothing found, return None
            return None

        for table in soup.find_all('table'):
            year = infer_year_for_table(table)
            if year is None:
                # fallback: use the last seen year (useful when multiple tables follow a heading)
                year = last_seen_year

            # If still none, skip this table but warn
            if year is None:
                if not quiet:
                    print('Warning: Could not determine year for a table, skipping it.', file=sys.stderr)
                continue

            last_seen_year = year

            # Parse rows in the table
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all(['td', 'th'])
                if len(cells) < 2:
                    continue

                holiday_name = normalize_text(cells[0].get_text())
                # Title-case the holiday name in a human-friendly way (preserves apostrophes)
                holiday_name = string.capwords(holiday_name)
                date_text = normalize_text(cells[1].get_text())
                # Skip header rows only if all cells are header (<th>) cells. Do not skip
                # legitimate rows where the holiday name contains the word 'holiday'.
                if all(getattr(c, 'name', '').lower() == 'th' for c in cells):
                    continue

                if not holiday_name or not date_text:
                    continue

                # Parse and format the date (attach the inferred year)
                try:
                    date_clean = re.sub(r'[^\w\s]', ' ', date_text).strip()

                    date_obj = None
                    for fmt in ['%d %B', '%d %b', '%d %B %Y', '%d %b %Y']:
                        try:
                            # If date_text already contains a year, parsing will succeed
                            if re.search(r'20\d{2}', date_text):
                                date_obj = datetime.strptime(date_clean, fmt if '%Y' in fmt else fmt + ' %Y')
                            else:
                                # append inferred year
                                date_obj = datetime.strptime(f"{date_clean} {year}", f"{fmt} %Y" if '%Y' not in fmt else fmt)
                            break
                        except ValueError:
                            continue

                    if date_obj:
                        formatted_date = date_obj.strftime("%d/%m/%Y")
                        day_of_week = date_obj.strftime("%A")
                        holidays.append({
                            'Date': formatted_date,
                            'Holiday': holiday_name,
                            'Day': day_of_week,
                            'Year': int(year)
                        })

                except Exception as e:
                    if not quiet:
                        print(f"Warning: Could not parse date '{date_text}' for {holiday_name}: {e}", file=sys.stderr)
                    continue
        
        # Create DataFrame
        df = pd.DataFrame(holidays)
        # Ensure expected columns exist even when empty (helps stdout mode)
        if df.empty:
            df = pd.DataFrame(columns=['Date', 'Holiday', 'Day', 'Year'])
        
        # Sort by date
        if not df.empty:
            df['date_sort'] = pd.to_datetime(df['Date'], format='%d/%m/%Y')
            df = df.sort_values('date_sort').drop('date_sort', axis=1)
            df = df.reset_index(drop=True)
        
        return df
        
    except requests.RequestException as e:
        if not quiet:
            print(f"Error fetching webpage: {e}", file=sys.stderr)
        return pd.DataFrame()
    except Exception as e:
        if not quiet:
            print(f"Error processing data: {e}", file=sys.stderr)
        return pd.DataFrame()

def save_to_csv(df, filename="jersey_bank_holidays.csv"):
    """
    Save the DataFrame to CSV file
    
    Args:
        df (pandas.DataFrame): The holidays data
        filename (str): Output filename
    """
    if not df.empty:
        df.to_csv(filename, index=False)
        print(f"Data saved to {filename}")
        print(f"Found {len(df)} bank holidays")
    else:
        print("No data to save")

def write_to_alteryx_output(anchor: int = 1, quiet: bool = True) -> int:
    """Write the scraped DataFrame to an Alteryx output anchor.

    This is intended to be called from within the Alteryx Python tool.
    It requires the Alteryx Python SDK to be available.

    Args:
        anchor: Output anchor number (default 1)
        quiet: Suppress info/warnings to stdout (use stderr for errors)

    Returns:
        The number of rows written (0 if SDK not available or scrape failed).
    """
    try:
        from ayx import Alteryx  # Provided by Alteryx Designer's Python tool
    except Exception as e:
        print(f"Alteryx SDK not available: {e}", file=sys.stderr)
        return 0

    df = scrape_jersey_bank_holidays(quiet=quiet)
    # Always write a DataFrame with the expected schema, even if empty
    if df.empty:
        df = pd.DataFrame(columns=['Date', 'Holiday', 'Day', 'Year'])
    Alteryx.write(df, anchor)
    return len(df)

def main():
    """Main function to run the scraper"""
    parser = argparse.ArgumentParser(description="Scrape Jersey bank holidays")
    parser.add_argument("--stdout", action="store_true", help="Print CSV to stdout (no extra logs)")
    parser.add_argument("--no-file", action="store_true", help="Do not save CSV file")
    parser.add_argument("--output", default="jersey_bank_holidays.csv", help="Output CSV filename")
    args = parser.parse_args()

    quiet = bool(args.stdout)

    if not quiet:
        print("Scraping Jersey Bank Holidays...")
        print("=" * 40)
    
    # Scrape the data
    holidays_df = scrape_jersey_bank_holidays(quiet=args.stdout)

    # stdout mode: print pure CSV and exit (no other prints)
    if args.stdout:
        # Always emit header (even if empty)
        csv_text = holidays_df.to_csv(index=False, lineterminator='\n')
        # Write only the CSV to stdout
        sys.stdout.write(csv_text)
        return

    # Non-stdout: keep current friendly prints
    if not holidays_df.empty:
        # Display the data
        print("\nBank Holidays Found:")
        print(holidays_df.to_string(index=False))
        
        # Save to CSV unless disabled
        if not args.no_file:
            print("\n" + "=" * 40)
            save_to_csv(holidays_df, args.output)
        else:
            print("\n(Info) Skipped saving CSV due to --no-file flag")
        
        # Show summary by year
        print(f"\nSummary by year:")
        year_counts = holidays_df['Year'].value_counts().sort_index()
        for year, count in year_counts.items():
            print(f"{year}: {count} holidays")
            
    else:
        print("No bank holiday data found. Please check the website or script.")

if __name__ == "__main__":
    main()