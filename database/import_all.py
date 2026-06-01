"""Bulk import all universities from 3 CSV sources into SQLite, with deduplication."""
import csv, os, sys, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
from engine.db import init_db, execute, query_all, get_connection

DB_DIR = os.path.dirname(__file__)

def parse_float(s):
    if not s or s in ('N/A', '', 'N/A '): return None
    try: return float(str(s).replace('%','').replace('~','').strip())
    except: return None

def parse_int(s):
    if not s or s in ('N/A', '', 'N/A '): return None
    try: return int(str(s).replace('#','').replace('~','').strip())
    except: return None

def parse_range(s):
    if not s or s == 'N/A': return ''
    s = str(s).strip()
    if re.match(r'^\d+-\d+$', s): return s
    return s[:50] if s else ''

def normalize_name(name):
    """Normalize university name for dedup matching."""
    name = name.strip()
    # Remove parenthetical suffixes for matching
    name = re.sub(r'\s*\(.*?\)\s*', '', name)
    # Standardize common variations
    replacements = {
        'University of California-': 'University of California, ',
        'University of Michigan-': 'University of Michigan, ',
        'SUNY at': 'SUNY',
        'Cal Poly': 'California Polytechnic State University',
        'U of ': 'University of ',
    }
    for old, new in replacements.items():
        if name.startswith(old):
            name = name.replace(old, new)
    return name.lower().strip()

def import_all():
    """Read all CSVs, dedup, import into fresh database."""
    print("Initializing fresh database...")
    # Recreate tables
    schema_path = os.path.join(DB_DIR, 'schema.sql')
    conn = get_connection()
    # Drop existing tables to start fresh
    conn.executescript("""
        DROP TABLE IF EXISTS rankings;
        DROP TABLE IF EXISTS admission_by_program;
        DROP TABLE IF EXISTS admission_courses;
        DROP TABLE IF EXISTS application_info;
        DROP TABLE IF EXISTS costs;
        DROP TABLE IF EXISTS admission_overall;
        DROP TABLE IF EXISTS universities;
    """)
    conn.commit()
    conn.close()
    init_db()

    seen_names = {}  # normalized_name -> (raw_name, data_dict)
    all_universities = []

    # ===================== US (169 universities) =====================
    us_path = r'C:\Users\teacher\us_universities.csv'
    if os.path.exists(us_path):
        with open(us_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f, delimiter='|')
            header = next(reader)  # Skip header
            for row in reader:
                if len(row) < 15: continue
                name = row[0].strip()
                norm = normalize_name(name)
                if norm in seen_names: continue  # Skip duplicates
                seen_names[norm] = name

                qs_r = parse_int(row[12]) if len(row) > 12 else None
                usn_r = parse_int(row[13]) if len(row) > 13 else None

                all_universities.append({
                    'name': name,
                    'country': row[1].strip(),
                    'city': row[2].strip(),
                    'state_region': row[3].strip() if len(row) > 3 else '',
                    'lat': parse_float(row[4]) if len(row) > 4 else None,
                    'lon': parse_float(row[5]) if len(row) > 5 else None,
                    'type': row[6].strip() if len(row) > 6 and row[6].strip() not in ('','N/A') else 'national',
                    'size': parse_int(row[7]) if len(row) > 7 else None,
                    'accept_rate': parse_float(row[8]) if len(row) > 8 else None,
                    'sat_25_75': parse_range(row[9]) if len(row) > 9 else '',
                    'act_25_75': parse_range(row[10]) if len(row) > 10 else '',
                    'test_policy': row[11].strip() if len(row) > 11 else '',
                    'qs_rank': qs_r,
                    'usnews_rank': usn_r,
                    'website': row[14].strip() if len(row) > 14 else '',
                    'ielts_min': None,
                    'toefl_min': None,
                    'typical_ib': '',
                    'typical_alevel': '',
                    'language': 'English',
                    'english_programs': 'Yes',
                    'key_note': '',
                })
        print(f"  US: {len([u for u in all_universities if u['country']=='United States'])} imported")

    # ===================== UK/CA/AU (77 universities) =====================
    ukca_path = r'C:\Users\teacher\college_counseling_database.csv'
    if os.path.exists(ukca_path):
        with open(ukca_path, 'r', encoding='utf-8') as f:
            content = f.read()
            # This CSV uses pipe separator
            lines = content.strip().split('\n')
            header_line = lines[0]
            for line in lines[1:]:
                if not line.strip(): continue
                parts = line.split('|')
                if len(parts) < 15: continue
                name = parts[0].strip()
                norm = normalize_name(name)

                # Skip if already in DB from US source
                if norm in seen_names:
                    # Merge ranking data
                    pass
                    continue

                seen_names[norm] = name
                country = parts[1].strip()

                qs_r = parse_int(parts[9]) if len(parts) > 9 else None

                all_universities.append({
                    'name': name,
                    'country': country,
                    'city': parts[2].strip() if len(parts) > 2 else '',
                    'state_region': parts[3].strip() if len(parts) > 3 else '',
                    'lat': parse_float(parts[4]) if len(parts) > 4 else None,
                    'lon': parse_float(parts[5]) if len(parts) > 5 else None,
                    'type': 'national',
                    'size': parse_int(parts[7]) if len(parts) > 7 else None,
                    'accept_rate': parse_float(parts[8]) if len(parts) > 8 else None,
                    'sat_25_75': '',
                    'act_25_75': '',
                    'test_policy': '',
                    'qs_rank': qs_r,
                    'usnews_rank': None,
                    'website': parts[14].strip() if len(parts) > 14 else '',
                    'ielts_min': parse_float(parts[13]) if len(parts) > 13 else None,
                    'toefl_min': None,
                    'typical_ib': parts[12].strip() if len(parts) > 12 else '',
                    'typical_alevel': parts[11].strip() if len(parts) > 11 else '',
                    'language': 'English',
                    'english_programs': 'Yes',
                    'key_note': '',
                })
        print(f"  UK/CA/AU: {len([u for u in all_universities if u['country'] in ('United Kingdom','Canada','Australia')])} imported (new)")

    # ===================== Asia/Europe (120 universities) =====================
    asia_path = r'C:\Users\teacher\universities_database.csv'
    if os.path.exists(asia_path):
        with open(asia_path, 'r', encoding='utf-8') as f:
            content = f.read()
            lines = content.strip().split('\n')
            for line in lines[1:]:
                if not line.strip(): continue
                parts = line.split('|')
                if len(parts) < 16: continue
                name = parts[0].strip()
                norm = normalize_name(name)

                if norm in seen_names:
                    continue

                seen_names[norm] = name
                country = parts[1].strip()

                qs_r = parse_int(parts[7]) if len(parts) > 7 else None

                all_universities.append({
                    'name': name,
                    'country': country,
                    'city': parts[2].strip() if len(parts) > 2 else '',
                    'state_region': '',
                    'lat': parse_float(parts[3]) if len(parts) > 3 else None,
                    'lon': parse_float(parts[4]) if len(parts) > 4 else None,
                    'type': 'national',
                    'size': parse_int(parts[6]) if len(parts) > 6 else None,
                    'accept_rate': parse_float(parts[8]) if len(parts) > 8 else None,
                    'sat_25_75': '',
                    'act_25_75': '',
                    'test_policy': '',
                    'qs_rank': qs_r,
                    'usnews_rank': None,
                    'website': parts[15].strip() if len(parts) > 15 else '',
                    'ielts_min': parse_float(parts[11]) if len(parts) > 11 else None,
                    'toefl_min': None,
                    'typical_ib': parts[12].strip() if len(parts) > 12 else '',
                    'typical_alevel': parts[13].strip() if len(parts) > 13 else '',
                    'language': parts[9].strip() if len(parts) > 9 else 'English',
                    'english_programs': parts[10].strip() if len(parts) > 10 else 'Yes',
                    'key_note': parts[14].strip() if len(parts) > 14 else '',
                })
        print(f"  Asia/EU: {len([u for u in all_universities if u['country'] not in ('United States','United Kingdom','Canada','Australia')])} imported")

    # ===================== INSERT INTO DATABASE =====================
    print(f"\nTotal deduplicated universities: {len(all_universities)}")

    for u in all_universities:
        # Insert university
        uni_id = execute("""
            INSERT INTO universities (name, country, city, state_region, lat, lon, type, size, website, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            u['name'], u['country'], u['city'], u['state_region'],
            u['lat'], u['lon'], u['type'], u['size'],
            u['website'],
            u['key_note'] if u.get('key_note') else None
        ))

        # Insert admission_overall
        execute("""
            INSERT INTO admission_overall (university_id, sat_25_75, act_25_75, ielts_min, toefl_min,
                acceptance_rate, test_policy)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            uni_id, u['sat_25_75'], u['act_25_75'],
            u['ielts_min'], u['toefl_min'],
            u['accept_rate'],
            u['test_policy'] if u.get('test_policy') else None
        ))

        # Insert QS ranking
        if u['qs_rank']:
            execute("INSERT INTO rankings (university_id, source, rank, year) VALUES (?, 'QS World', ?, 2026)",
                   (uni_id, u['qs_rank']))

        # Insert US News ranking
        if u.get('usnews_rank'):
            execute("INSERT INTO rankings (university_id, source, rank, year) VALUES (?, 'US News', ?, 2026)",
                   (uni_id, u['usnews_rank']))

        # Insert estimated costs for US universities
        if u['country'] == 'United States':
            est_tuition = 50000  # rough estimate
            est_living = 18000
            execute("INSERT INTO costs (university_id, tuition_year, living_expenses_year, currency) VALUES (?, ?, ?, 'USD')",
                   (uni_id, est_tuition, est_living))
        elif u['country'] == 'United Kingdom':
            execute("INSERT INTO costs (university_id, tuition_year, living_expenses_year, currency) VALUES (?, ?, ?, 'GBP')",
                   (uni_id, 28000, 12000))
        elif u['country'] == 'Canada':
            execute("INSERT INTO costs (university_id, tuition_year, living_expenses_year, currency) VALUES (?, ?, ?, 'CAD')",
                   (uni_id, 40000, 15000))
        elif u['country'] == 'Australia':
            execute("INSERT INTO costs (university_id, tuition_year, living_expenses_year, currency) VALUES (?, ?, ?, 'AUD')",
                   (uni_id, 42000, 20000))

    # Stats
    stats = query_all("""
        SELECT country, COUNT(*) as cnt FROM universities GROUP BY country ORDER BY cnt DESC
    """)
    print("\n=== IMPORT COMPLETE ===")
    print(f"Total universities: {len(all_universities)}")
    print(f"Total QS rankings: {query_all('SELECT COUNT(*) as c FROM rankings WHERE source=\"QS World\"')[0]['c']}")
    print(f"Total US News rankings: {query_all('SELECT COUNT(*) as c FROM rankings WHERE source=\"US News\"')[0]['c']}")
    print("\nBy country:")
    for s in stats:
        print(f"  {s['country']}: {s['cnt']}")

if __name__ == '__main__':
    import_all()
