"""Import QS30 university data from Excel files into the SQLite database.

Reads from region-specific Excel files in the teacher home directory and
populates the universities, admission_overall, and rankings tables.
"""
import os
import sys
import glob
import re

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
from engine.db import execute, init_db, query_all
import openpyxl

# ---------------------------------------------------------------------------
# Canonical data for the 30 QS Top universities
# ---------------------------------------------------------------------------
UNIVERSITY_COORDINATES = {
    'Massachusetts Institute of Technology (MIT)': (42.3601, -71.0942, 'Cambridge'),
    'Stanford University': (37.4275, -122.1697, 'Stanford'),
    'Harvard University': (42.3770, -71.1167, 'Cambridge'),
    'California Institute of Technology (Caltech)': (34.1377, -118.1253, 'Pasadena'),
    'University of Chicago': (41.7886, -87.5987, 'Chicago'),
    'University of Pennsylvania (UPenn)': (39.9522, -75.1932, 'Philadelphia'),
    'Cornell University': (42.4534, -76.4735, 'Ithaca'),
    'University of California, Berkeley': (37.8719, -122.2585, 'Berkeley'),
    'Yale University': (41.3163, -72.9223, 'New Haven'),
    'Johns Hopkins University (JHU)': (39.3299, -76.6205, 'Baltimore'),
    'Princeton University': (40.3431, -74.6551, 'Princeton'),
    'Imperial College London': (51.4988, -0.1749, 'London'),
    'University of Oxford': (51.7548, -1.2544, 'Oxford'),
    'University of Cambridge': (52.2053, 0.1218, 'Cambridge'),
    'UCL (University College London)': (51.5246, -0.1339, 'London'),
    'ETH Zurich': (47.3769, 8.5475, 'Zurich'),
    'EPFL (Ecole Polytechnique Federale de Lausanne)': (46.5189, 6.5664, 'Lausanne'),
    'Technical University of Munich (TUM)': (48.1496, 11.5679, 'Munich'),
    'PSL University (Paris Sciences et Lettres)': (48.8546, 2.3477, 'Paris'),
    'McGill University': (45.5041, -73.5772, 'Montreal'),
    'University of Toronto': (43.6629, -79.3957, 'Toronto'),
    'National University of Singapore (NUS)': (1.2966, 103.7764, 'Singapore'),
    'Nanyang Technological University (NTU)': (1.3483, 103.6831, 'Singapore'),
    'University of Hong Kong (HKU)': (22.2840, 114.1375, 'Hong Kong'),
    'Peking University': (39.9920, 116.3080, 'Beijing'),
    'Tsinghua University': (40.0000, 116.3266, 'Beijing'),
    'Fudan University': (31.2989, 121.4997, 'Shanghai'),
    'University of Melbourne': (-37.7964, 144.9614, 'Melbourne'),
    'UNSW Sydney': (-33.9173, 151.2313, 'Sydney'),
    'University of Sydney': (-33.8884, 151.1875, 'Sydney'),
}

COUNTRY_MAP = {
    'United States': 'United States',
    'UK': 'United Kingdom',
    'United Kingdom': 'United Kingdom',
    'Canada': 'Canada',
    'Australia': 'Australia',
    'Singapore': 'Singapore',
    'Hong Kong': 'Hong Kong',
    'China': 'China (Mainland)',
    'China (Mainland)': 'China (Mainland)',
    'Switzerland': 'Switzerland',
    'Germany': 'Germany',
    'France': 'France',
}

# Map abbreviated / Chinese university names to canonical English names
NAME_MAP = {
    # Chinese names (Peking, Tsinghua, Fudan)
    '北京大学': 'Peking University',
    '清华大学': 'Tsinghua University',
    '复旦大学': 'Fudan University',
    # Abbreviated names
    'McGill': 'McGill University',
    'U of T': 'University of Toronto',
    'NUS': 'National University of Singapore (NUS)',
    'NTU': 'Nanyang Technological University (NTU)',
    'HKU': 'University of Hong Kong (HKU)',
    'Melbourne': 'University of Melbourne',
    'UNSW': 'UNSW Sydney',
    'Sydney': 'University of Sydney',
    'ETH Zurich': 'ETH Zurich',
    'EPFL': 'EPFL (Ecole Polytechnique Federale de Lausanne)',
    'TUM': 'Technical University of Munich (TUM)',
    'PSL University': 'PSL University (Paris Sciences et Lettres)',
}

# Country assignment for abbreviated-name universities
ABBR_COUNTRY = {
    'McGill': 'Canada',
    'U of T': 'Canada',
    'NUS': 'Singapore',
    'NTU': 'Singapore',
    'HKU': 'Hong Kong',
    'Melbourne': 'Australia',
    'UNSW': 'Australia',
    'Sydney': 'Australia',
    'ETH Zurich': 'Switzerland',
    'EPFL': 'Switzerland',
    'TUM': 'Germany',
    'PSL University': 'France',
    '北京大学': 'China',
    '清华大学': 'China',
    '复旦大学': 'China',
}

# Map US file (index 5) state codes to country
US_STATE_COUNTRY = {
    'MA': 'United States', 'CA': 'United States', 'IL': 'United States',
    'PA': 'United States', 'NY': 'United States', 'CT': 'United States',
    'MD': 'United States', 'NJ': 'United States',
}

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def parse_25_75_range(text):
    """Parse '1520-1570' or '34-36' from complex multi-line text.

    Handles multi-line cell content like '1520-1570\\n(Math: 780-800)'
    by taking only the relevant portion before any non-digit text.
    """
    if not text:
        return (None, None)
    text = str(text).strip()
    if not text or text == 'N/A' or 'N/A' in text:
        return (None, None)
    # Remove newlines, carriage returns, tildes, commas
    text = text.replace('\n', ' ').replace('\r', ' ').replace('~', '').replace(',', '')
    # Take only the first token/chunk before text like "(median" or "("
    # Look for the pattern `digits-digits` at the start
    # Match pattern like 1520-1570 or 34-36 at the start of text
    m = re.match(r'\s*(\d+)\s*[-]\s*(\d+)', text)
    if m:
        try:
            lo = int(m.group(1))
            hi = int(m.group(2))
            return (lo, hi)
        except ValueError:
            return (None, None)
    return (None, None)


def parse_acceptance_rate(text):
    """Parse acceptance rate text like '4.55%', '~3.6%', or '~10.7% enrolled' to float."""
    if not text:
        return None
    text = str(text).strip()
    # Remove common noise characters
    text = text.replace('~', '').replace('%', '').replace(' ', '').replace(',', '')
    # Try direct float parse first (simple case)
    try:
        return float(text)
    except ValueError:
        pass
    # Use regex to find first number in the text (handles '10.7enrolled' etc.)
    import re
    m = re.search(r'(\d+\.?\d*)', text)
    if m:
        try:
            return float(m.group(1))
        except ValueError:
            return None
    return None


def find_excel_files():
    """Find the QS region Excel files in the teacher home directory."""
    pattern = os.path.join(os.path.expanduser('~'), 'QS2026_*.xlsx')
    files = glob.glob(pattern)
    print(f"Found {len(files)} Excel files: {[os.path.basename(f) for f in files]}")
    return files


def get_first_uni_rows(ws):
    """Get the first row for each unique university in the worksheet.

    Returns a dict: canonical_name -> {col: value}
    """
    seen = {}
    for r in range(5, ws.max_row + 1):
        raw_name = ws.cell(row=r, column=2).value
        if not raw_name:
            continue
        raw_name = str(raw_name).strip()
        canon = NAME_MAP.get(raw_name, raw_name)
        if canon not in seen:
            row_data = {}
            for c in range(1, ws.max_column + 1):
                row_data[c] = ws.cell(row=r, column=c).value
            seen[canon] = row_data
    return seen


# ---------------------------------------------------------------------------
# Process each region file  (index determined at runtime by filename pattern)
# ---------------------------------------------------------------------------
def process_us_file(ws, unis):
    """Process the US data file (香港 / Hong Kong file that actually has US data)."""
    rows = get_first_uni_rows(ws)
    for canon, row in rows.items():
        # Get country from state code
        state = str(row.get(3, '') or '').strip()
        country = US_STATE_COUNTRY.get(state, 'United States')

        accept_rate = parse_acceptance_rate(row.get(4))
        sat_range = str(row.get(9, '') or '').strip()
        act_range = str(row.get(10, '') or '').strip()
        test_policy = str(row.get(11, '') or '').strip()
        website = str(row.get(17, '') or '').strip()

        sat_lo, sat_hi = parse_25_75_range(sat_range)
        act_lo, act_hi = parse_25_75_range(act_range)

        if canon not in unis:
            unis[canon] = {
                'country': country,
                'accept_rate': accept_rate,
                'sat_lo': sat_lo, 'sat_hi': sat_hi,
                'act_lo': act_lo, 'act_hi': act_hi,
                'test_policy': test_policy,
                'website': website,
                'rank': row.get(1),
            }


def process_uk_file(ws, unis):
    """Process the UK data file."""
    rows = get_first_uni_rows(ws)
    for canon, row in rows.items():
        accept_rate = parse_acceptance_rate(str(row.get(10, '') or '').strip().split('\n')[0])
        website = str(row.get(17, '') or '').strip()
        if canon not in unis:
            unis[canon] = {
                'country': 'United Kingdom',
                'accept_rate': accept_rate,
                'website': website,
                'rank': row.get(1),
            }


def process_china_file(ws, unis):
    """Process the China Mainland data file."""
    rows = get_first_uni_rows(ws)
    for canon, row in rows.items():
        rate_text = str(row.get(10, '') or '').strip()
        accept_rate = parse_acceptance_rate(rate_text)
        if canon not in unis:
            unis[canon] = {
                'country': 'China (Mainland)',
                'accept_rate': accept_rate,
                'website': '',
                'rank': row.get(1),
            }


def process_canada_file(ws, unis):
    """Process the Canada data file."""
    rows = get_first_uni_rows(ws)
    for canon, row in rows.items():
        # Use the last column for acceptance info
        rate_text = str(row.get(14, '') or '').strip()
        # Also check col 13
        accept_rate = parse_acceptance_rate(rate_text)
        if canon not in unis:
            unis[canon] = {
                'country': 'Canada',
                'accept_rate': accept_rate,
                'website': '',
                'rank': row.get(1),
            }


def process_singapore_file(ws, unis):
    """Process the Singapore / Hong Kong data file."""
    rows = get_first_uni_rows(ws)
    for canon, row in rows.items():
        rate_text = str(row.get(10, '') or '').strip()
        # Determine country from canonical name
        if 'NUS' in canon or 'NTU' in canon:
            country = 'Singapore'
        elif 'HKU' in canon:
            country = 'Hong Kong'
        else:
            country = 'Singapore'
        accept_rate = parse_acceptance_rate(rate_text)
        if canon not in unis:
            unis[canon] = {
                'country': country,
                'accept_rate': accept_rate,
                'website': '',
                'rank': row.get(1),
            }


def process_europe_file(ws, unis):
    """Process the Continental Europe data file."""
    rows = get_first_uni_rows(ws)
    for canon, row in rows.items():
        # Determine country from canonical name
        if 'ETH Zurich' in canon:
            country = 'Switzerland'
        elif 'EPFL' in canon:
            country = 'Switzerland'
        elif 'TUM' in canon or 'Technical University of Munich' in canon:
            country = 'Germany'
        elif 'PSL' in canon:
            country = 'France'
        else:
            country = 'Switzerland'
        if canon not in unis:
            unis[canon] = {
                'country': country,
                'accept_rate': None,
                'website': '',
                'rank': row.get(1),
            }


def process_australia_file(ws, unis):
    """Process the Australia data file."""
    rows = get_first_uni_rows(ws)
    for canon, row in rows.items():
        rate_text = str(row.get(11, '') or '').strip()
        accept_rate = parse_acceptance_rate(rate_text)
        if canon not in unis:
            unis[canon] = {
                'country': 'Australia',
                'accept_rate': accept_rate,
                'website': '',
                'rank': row.get(1),
            }


# ---------------------------------------------------------------------------
# Main seed function
# ---------------------------------------------------------------------------
def seed_from_excel():
    """Read region-specific QS30 Excel files and seed the database."""
    init_db()

    files = find_excel_files()
    if not files:
        print("ERROR: No QS Excel files found in home directory.")
        return

    # Sort files so order is predictable
    files.sort()
    unis = {}  # canonical_name -> data dict

    for fpath in files:
        try:
            wb = openpyxl.load_workbook(fpath, data_only=True)
            sheet0 = wb[wb.sheetnames[0]]
            ncols = sheet0.max_column
            print(f"\nProcessing: {os.path.basename(fpath)}")
            print(f"  Sheet: {wb.sheetnames[0]}, Cols: {ncols}, Rows: {sheet0.max_row}")

            # Get key column headers for identification
            c4v1 = str(sheet0.cell(row=4, column=1).value or '')
            c4v9 = str(sheet0.cell(row=4, column=9).value or '')
            c4v14 = str(sheet0.cell(row=4, column=14).value or '')
            c4v6 = str(sheet0.cell(row=4, column=6).value or '')
            c4v12 = str(sheet0.cell(row=4, column=12).value or '')

            # Identify file type using column count & ASCII header markers
            if 'SAT Mid 50%' in c4v9:
                # US data file (Hong Kong file) - has 17 cols, SAT Mid 50% in col 9
                process_us_file(sheet0, unis)
            elif 'UCAS' in c4v14:
                # UK file - has 17 cols, UCAS in col 14
                process_uk_file(sheet0, unis)
            elif ncols == 14:
                # Canada file - 14 columns
                process_canada_file(sheet0, unis)
            elif ncols == 13 and 'ATAR' in c4v6:
                # Australia file - 13 cols, ATAR in col 6
                process_australia_file(sheet0, unis)
            elif ncols == 13:
                # Singapore+HK file - 13 cols
                process_singapore_file(sheet0, unis)
            elif ncols == 12 and 'A-Level' in str(sheet0.cell(row=4, column=5).value or ''):
                # China Mainland file - 12 cols, A-Level in col 5
                process_china_file(sheet0, unis)
            elif ncols == 12:
                # Europe file - 12 cols
                process_europe_file(sheet0, unis)
            else:
                print(f"  WARNING: Unrecognized file format (ncols={ncols}), skipping.")
                wb.close()
                continue

            wb.close()
        except Exception as e:
            import traceback
            print(f"  ERROR processing {fpath}: {e}")
            traceback.print_exc()

    print(f"\n{'='*60}")
    print(f"Collected {len(unis)} unique universities from all files.")

    # Now seed the database
    count = 0
    for canon_name, data in unis.items():
        coord = UNIVERSITY_COORDINATES.get(canon_name, (None, None, None))
        lat, lon = coord[0], coord[1]
        city = coord[2] if len(coord) > 2 else None
        country = COUNTRY_MAP.get(data['country'], data['country'])

        rank_val = data.get('rank')
        accept_rate = data.get('accept_rate')
        sat_lo, sat_hi = data.get('sat_lo'), data.get('sat_hi')
        act_lo, act_hi = data.get('act_lo'), data.get('act_hi')
        test_policy = data.get('test_policy', '')
        website = data.get('website', '')

        # --- Insert university ---
        uni_id = execute(
            "INSERT INTO universities (name, country, city, lat, lon, type, website) "
            "VALUES (?, ?, ?, ?, ?, 'national', ?)",
            (canon_name, country, city, lat, lon, website)
        )

        # --- Insert admission_overall ---
        sat_text = f"{sat_lo}-{sat_hi}" if sat_lo is not None else None
        act_text = f"{act_lo}-{act_hi}" if act_lo is not None else None

        execute("""
            INSERT INTO admission_overall
            (university_id, sat_25_75, act_25_75, acceptance_rate, test_policy)
            VALUES (?, ?, ?, ?, ?)
        """, (uni_id, sat_text, act_text, accept_rate,
              test_policy[:100] if test_policy else None))

        # --- Insert QS ranking ---
        if rank_val is not None:
            try:
                rank_int = int(str(rank_val).replace('=', '').strip())
                execute(
                    "INSERT INTO rankings (university_id, source, rank, year) "
                    "VALUES (?, 'QS World', ?, 2026)",
                    (uni_id, rank_int)
                )
            except (ValueError, TypeError):
                pass

        count += 1
        print(f"  Seeded: #{rank_val} {canon_name} (id={uni_id}, country={country}, "
              f"city={city}, lat={lat}, lon={lon})")

    print(f"\nSeeded {count} universities into the database.")
    return count


if __name__ == '__main__':
    seed_from_excel()
