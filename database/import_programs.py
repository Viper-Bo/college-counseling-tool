"""Import program-specific admission requirements from CSV files into the database."""
import csv, os, sys, re
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__))))
from engine.db import execute, query_all, query_one, get_connection

def normalize_name(name):
    """Normalize name for DB matching."""
    name = name.strip()
    common = {
        'UC Berkeley': 'University of California, Berkeley',
        'UCLA': 'University of California, Los Angeles',
        'UCSD': 'University of California, San Diego',
        'UC San Diego': 'University of California, San Diego',
        'UCSB': 'University of California, Santa Barbara',
        'UC Davis': 'University of California, Davis',
        'UC Irvine': 'University of California, Irvine',
        'UNSW': 'UNSW Sydney',
        'ANU': 'Australian National University',
        'UChicago': 'University of Chicago',
        'UPenn': 'University of Pennsylvania',
        'JHU': 'Johns Hopkins University',
        'UMich': 'University of Michigan',
        'UT Austin': 'University of Texas at Austin',
        'NYU': 'New York University',
        'CMU': 'Carnegie Mellon University',
        'BU': 'Boston University',
        'UIUC': 'University of Illinois Urbana-Champaign',
        'UW': 'University of Washington',
        'UBC': 'University of British Columbia',
        'UofT': 'University of Toronto',
        'U of T': 'University of Toronto',
        'UQ': 'University of Queensland',
        'KCL': "King's College London",
        'LSE': 'London School of Economics and Political Science',
        'Georgia Tech': 'Georgia Institute of Technology',
        'Caltech': 'California Institute of Technology',
        'MIT': 'Massachusetts Institute of Technology',
        'USC': 'University of Southern California',
        'University of Michigan-Ann Arbor': 'University of Michigan',
        'TU Delft': 'Delft University of Technology',
        'UvA': 'University of Amsterdam',
        'BU ': 'Boston University',
        'UW ': 'University of Washington',
        'UT ': 'University of Texas at Austin',
        'USC ': 'University of Southern California',
    }
    for abbr, full in common.items():
        if name == abbr or name.lower().startswith(abbr.lower()):
            return full
    return name

def find_university_id(name, country=None):
    """Find university ID by name with fuzzy matching."""
    full_name = normalize_name(name)

    # Exact match
    r = query_one("SELECT id, name FROM universities WHERE name = ?", (full_name,))
    if r: return r['id']

    # LIKE match
    r = query_one("SELECT id, name FROM universities WHERE name LIKE ?", (f"%{full_name}%",))
    if r: return r['id']

    # Search without parenthetical
    base = re.sub(r'\s*\(.*?\)\s*', '', full_name).strip()
    r = query_one("SELECT id, name FROM universities WHERE name LIKE ?", (f"%{base}%",))
    if r: return r['id']

    # Try first word search
    words = base.split()
    if len(words) >= 2:
        r = query_one("SELECT id, name FROM universities WHERE name LIKE ? AND name LIKE ?",
                      (f"%{words[0]}%", f"%{words[-1]}%"))
        if r: return r['id']

    return None

def import_programs():
    execute('DELETE FROM admission_by_program')  # Clean slate
    count = 0
    not_found = []

    # === US programs ===
    us_file = r'C:\Users\teacher\us_university_admissions_requirements.csv'
    if os.path.exists(us_file):
        with open(us_file, 'r', encoding='utf-8') as f:
            reader = csv.reader(f, delimiter='|')
            header = next(reader)
            # name|program_name|category|gpa_min|gpa_comp|sat_rec|act_rec|prereqs|ap_reqs|ib_offer|alevel_offer|admissions_test|competitiveness|notes|source_url
            for row in reader:
                if len(row) < 14: continue
                uni_name = row[0].strip()
                prog_name = row[1].strip()
                category = row[2].strip()

                uni_id = find_university_id(uni_name)
                if not uni_id:
                    not_found.append(uni_name)
                    continue

                comp_raw = row[13].strip() if len(row) > 13 else '3'
                try:
                    # Handle '5', '★★★★★', '3 stars', etc.
                    digits = ''.join(c for c in comp_raw if c.isdigit())
                    comp = int(digits[-1]) if digits else 3
                    comp = max(1, min(5, comp))
                except: comp = 3

                execute("""
                    INSERT INTO admission_by_program
                    (university_id, program_name, program_category, alevel_offer, ib_offer,
                     ap_requirements, sat_recommendation, act_recommendation, prerequisites,
                     admissions_test, competitiveness, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    uni_id, prog_name, category,
                    row[10].strip() if len(row) > 10 else '',
                    row[9].strip() if len(row) > 9 else '',
                    row[8].strip() if len(row) > 8 else '',
                    row[5].strip() if len(row) > 5 else '',
                    row[6].strip() if len(row) > 6 else '',
                    row[7].strip() if len(row) > 7 else '',
                    row[11].strip() if len(row) > 11 else '',
                    comp,
                    row[14].strip() if len(row) > 14 else ''
                ))
                count += 1
        print(f"US programs imported: {count}")

    # === UK/CA/AU programs ===
    uk_file = r'C:\Users\teacher\university_admission_requirements.csv'
    if os.path.exists(uk_file):
        with open(uk_file, 'r', encoding='utf-8') as f:
            reader = csv.reader(f, delimiter='|')
            header = next(reader)
            # name|country|program_name|category|alevel_offer|ib_offer|ib_hl|ap_reqs|grade_req|sat_rec|act_rec|prereqs|test|interview|competitiveness|notes|source_url
            for row in reader:
                if len(row) < 16: continue
                uni_name = row[0].strip()
                country = row[1].strip()
                prog_name = row[2].strip()
                category = row[3].strip()

                uni_id = find_university_id(uni_name, country)
                if not uni_id:
                    not_found.append(f"{uni_name} ({country})")
                    continue

                comp_raw = row[14].strip() if len(row) > 14 else '3'
                try:
                    digits = ''.join(c for c in comp_raw if c.isdigit())
                    comp = int(digits[-1]) if digits else 3
                    comp = max(1, min(5, comp))
                except: comp = 3

                interview = 1 if row[13].strip().lower() in ('1', 'yes', 'true') else 0

                execute("""
                    INSERT INTO admission_by_program
                    (university_id, program_name, program_category, alevel_offer, ib_offer,
                     ib_hl_requirements, ap_requirements, prerequisites,
                     admissions_test, interview_required, competitiveness, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    uni_id, prog_name, category,
                    row[4].strip() if len(row) > 4 else '',
                    row[5].strip() if len(row) > 5 else '',
                    row[6].strip() if len(row) > 6 else '',
                    row[7].strip() if len(row) > 7 else '',
                    row[11].strip() if len(row) > 11 else '',
                    row[12].strip() if len(row) > 12 else '',
                    interview, comp,
                    row[15].strip() if len(row) > 15 else ''
                ))
                count += 1
        print(f"UK/CA/AU programs imported, total now: {count}")

    # Stats
    stats = query_all("""
        SELECT program_category, COUNT(*) as cnt FROM admission_by_program
        GROUP BY program_category ORDER BY cnt DESC
    """)
    print(f"\nTotal programs: {query_all('SELECT COUNT(*) as c FROM admission_by_program')[0]['c']}")
    print(f"Universities with programs: {query_all('SELECT COUNT(DISTINCT university_id) as c FROM admission_by_program')[0]['c']}")
    print(f"\nBy category:")
    for s in stats:
        print(f"  {s['program_category']}: {s['cnt']}")

    # === Asia/EU programs ===
    asia_file = r'C:\Users\teacher\asia_eu_programs.csv'
    if os.path.exists(asia_file):
        with open(asia_file, 'r', encoding='utf-8') as f:
            reader = csv.reader(f, delimiter='|')
            header = next(reader)
            for row in reader:
                if len(row) < 16: continue
                uni_name = row[0].strip()
                country = row[1].strip()
                prog_name = row[2].strip()
                category = row[3].strip()

                uni_id = find_university_id(uni_name, country)
                if not uni_id:
                    not_found.append(f"{uni_name} ({country})")
                    continue

                comp_raw = row[14].strip() if len(row) > 14 else '3'
                try:
                    digits = ''.join(c for c in comp_raw if c.isdigit())
                    comp = int(digits[-1]) if digits else 3
                    comp = max(1, min(5, comp))
                except: comp = 3

                # Combine language + key notes for the notes field
                lang = row[12].strip() if len(row) > 12 else ''
                eng_avail = row[13].strip() if len(row) > 13 else ''
                notes_parts = []
                if lang: notes_parts.append(f"Language: {lang}")
                if eng_avail: notes_parts.append(f"English programs: {eng_avail}")
                notes = '; '.join(notes_parts)

                execute("""
                    INSERT INTO admission_by_program
                    (university_id, program_name, program_category, alevel_offer, ib_offer,
                     ib_hl_requirements, ap_requirements, sat_recommendation, act_recommendation,
                     prerequisites, admissions_test, competitiveness, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    uni_id, prog_name, category,
                    row[4].strip() if len(row) > 4 else '',
                    row[5].strip() if len(row) > 5 else '',
                    row[6].strip() if len(row) > 6 else '',
                    row[7].strip() if len(row) > 7 else '',
                    row[8].strip() if len(row) > 8 else '',
                    row[9].strip() if len(row) > 9 else '',
                    row[10].strip() if len(row) > 10 else '',
                    row[11].strip() if len(row) > 11 else '',
                    comp, notes
                ))
                count += 1
        print(f"Asia/EU programs imported, total now: {count}")

    if not_found:
        print(f"\nUnique not found ({len(set(not_found))}):")
        for n in sorted(set(not_found))[:20]:
            print(f"  - {n}")

if __name__ == '__main__':
    import_programs()
