"""
CSV processing for the Python workshop certificate upload interface.

Replaces the standalone script.py (basic, P3W) and script_advanced.py
(advanced, P2W), and adds the 1 day ISCP workshop (PWS). Kept free of Django imports so it can be tested alone.
Works on Python 2.7 and Python 3.
"""
from __future__ import unicode_literals, division

import csv
import re
import sys

PY2 = sys.version_info[0] == 2

BASIC = 'basic'
ADVANCED = 'advanced'
ISCP = 'iscp'

WORKSHOPS = {
    ISCP: {
        # 1 day Introduction to Scientific Computing using Python
        # -> Python_Workshop table
        'purpose': 'PWS',
        'coordinator_grade': 'XX',  # matches existing rows in that table
        'columns': [
            "Quiz-1 (Self Learning)-10.0-Marks",
            "Quiz-2 (Self Learning)-13.0-Marks",
            "Quiz-3 (Self Learning)-10.0-Marks",
            "Quiz-4 (Self Learning)-12.0-Marks",
        ],
    },
    BASIC: {
        'purpose': 'P3W',
        'coordinator_grade': 'xx',
        'columns': [
            "Quiz-1 (Self Learning)-10.0-Marks",
            "Quiz-2 (Self Learning)-13.0-Marks",
            "Quiz-3 (Self Learning)-10.0-Marks",
            "Quiz-4 (Self Learning)-6.0-Marks",
            "Quiz-5 (Self Learning)-14.0-Marks",
        ],
    },
    ADVANCED: {
        'purpose': 'P2W',
        'coordinator_grade': 'xx',
        'columns': [
            "Advanced Python Quiz 1-11.0-Marks",
            "Advanced Python Quiz 2-15.0-Marks",
            "Advanced Python Quiz 3-25.0-Marks",
        ],
    },
}

NAME_COLUMNS = ['first_name', 'last_name', 'email']
# Columns of the Python_Workshop_BPPy / Python_Workshop_adv tables
# (same layout as generated.csv). Percentage is only used to work out
# the grade and to show on screen; it is not stored.
OUTPUT_COLUMNS = ['name', 'email', 'paper', 'purpose', 'college', 'ws_date',
                  'is_coordinator']

_MAX_MARKS_RE = re.compile(r'-([\d.]+)-Marks$')


class UploadError(Exception):
    """Raised when the CSV cannot be processed; message is user facing."""


def max_marks(column):
    """'Advanced Python Quiz 1-11.0-Marks' -> 11.0"""
    return float(_MAX_MARKS_RE.search(column).group(1))


def total_marks(workshop):
    # iscp = 45.0, basic = 53.0, advanced = 51.0
    return sum(max_marks(c) for c in WORKSHOPS[workshop]['columns'])


def get_grade(percentage):
    if percentage >= 90:
        return 'A+'
    elif percentage >= 80:
        return 'A'
    elif percentage >= 65:
        return 'B+'
    elif percentage >= 50:
        return 'B'
    elif percentage >= 35:
        return 'C'
    return 'F'


def _to_text(value):
    if value is None:
        return ''
    if isinstance(value, bytes):
        value = value.decode('utf-8')
    return value.strip()


def _read_rows(raw_bytes):
    """Return (header, list of dict rows) with unicode keys/values."""
    try:
        text = raw_bytes.decode('utf-8-sig')
    except UnicodeDecodeError:
        raise UploadError('The file is not UTF-8 encoded. Save it as '
                          '"CSV UTF-8" and upload again.')
    if PY2:  # Python 2 csv module only handles byte strings
        lines = text.encode('utf-8').splitlines()
    else:
        lines = text.splitlines()
    try:
        reader = csv.reader(lines)
        rows = [[_to_text(v) for v in row] for row in reader]
    except csv.Error as e:
        raise UploadError('Could not read the CSV file: {0}'.format(e))
    rows = [r for r in rows if any(r)]
    if not rows:
        raise UploadError('The uploaded file is empty.')
    header = rows[0]
    return header, [dict(zip(header, r)) for r in rows[1:]]


def process_csv(raw_bytes, workshop, college, ws_date):
    """
    Parse the quiz export and compute percentage and grade for each row.

    raw_bytes: contents of the uploaded file
    workshop:  ISCP, BASIC or ADVANCED
    college:   institute name from the form
    ws_date:   workshop date already formatted like '24 February 2026'

    Returns a list of dicts with OUTPUT_COLUMNS keys plus 'percentage'. Raises UploadError
    listing every bad row if anything is wrong, so nothing is half-saved.
    """
    config = WORKSHOPS[workshop]
    quiz_columns = config['columns']
    total = total_marks(workshop)

    header, rows = _read_rows(raw_bytes)
    missing = [c for c in NAME_COLUMNS + quiz_columns if c not in header]
    if missing:
        raise UploadError(
            'Columns missing for the {0} workshop: {1}. Check that you chose '
            'the right workshop type.'.format(workshop, ', '.join(missing)))
    if not rows:
        raise UploadError('The file has a header but no participants.')

    results, errors, seen = [], [], set()
    for line_no, row in enumerate(rows, start=2):
        email = row.get('email', '')
        if not email:
            errors.append('Row {0}: email is empty.'.format(line_no))
            continue
        if email.lower() in seen:
            errors.append('Row {0}: {1} appears more than once.'
                          .format(line_no, email))
            continue
        seen.add(email.lower())

        obtained = 0.0
        for col in quiz_columns:
            value = row.get(col, '')
            if value == '':
                continue  # quiz not attempted -> 0 marks
            try:
                obtained += float(value)
            except ValueError:
                errors.append('Row {0}: "{1}" is not a number in "{2}".'
                              .format(line_no, value, col))

        name = ' '.join(p for p in (row.get('first_name', ''),
                                    row.get('last_name', '')) if p)
        if not name:
            errors.append('Row {0}: first_name and last_name are empty.'
                          .format(line_no))

        percentage = round(obtained / total * 100, 2)
        results.append({
            'name': name,
            'email': email,
            'paper': get_grade(percentage),
            'purpose': config['purpose'],
            'college': college,
            'ws_date': ws_date,
            'is_coordinator': 0,
            'percentage': percentage,
        })

    if errors:
        raise UploadError('Nothing was saved. Fix these rows and upload '
                          'again:\n' + '\n'.join(errors))
    return results


def coordinator_row(name, email, workshop, college, ws_date):
    return {
        'name': name.strip(),
        'email': email.strip(),
        'paper': WORKSHOPS[workshop]['coordinator_grade'],
        'purpose': WORKSHOPS[workshop]['purpose'],
        'college': college,
        'ws_date': ws_date,
        'is_coordinator': 1,
    }


def output_filename(college):
    """upload_<college>.csv, like the old scripts, ASCII safe for headers."""
    slug = re.sub(r'[^A-Za-z0-9]+', '_', college).strip('_')[:50]
    return 'upload_{0}.csv'.format(slug or 'python_workshop')
