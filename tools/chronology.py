"""One chronology for the offline hub and public directory. Never infer dates from log times."""
from datetime import date
import json
from pathlib import Path
import re

CATEGORIES = ('Operations', 'Field studies', 'Photographs', 'Documents')


def collect(records, selections=None):
    if selections is None:
        path = Path('data/timeline.json')
        selections = json.loads(path.read_text(encoding='utf8')) if path.exists() else []
    entries, seen, curated = [], set(), set()

    def append(item):
        key, when = item['record'], item['date']
        row = records[key]
        if 'replacedBy' in row:
            return
        if item['category'] not in CATEGORIES or not all(
                isinstance(item[k], str) and item[k].strip() for k in ('title', 'detail')):
            raise ValueError(f'Invalid timeline entry for {key}')
        if when != 'unknown':
            if not re.fullmatch(r'\d{4}(-\d\d(-\d\d)?)?', when):
                raise ValueError(f'Invalid timeline date for {key}')
            date.fromisoformat(when + {4: '-01-01', 7: '-01', 10: ''}[len(when)])
        elif row['kind'] != 'event':
            raise ValueError(f'Timeline needs a date for {key}')
        if not any(c['stance'] == 'supports' for c in row['evidence']):
            raise ValueError(f'Timeline needs supporting evidence for {key}')
        token = (key, when)
        if token in seen:
            raise ValueError(f'Duplicate timeline entry for {key} on {when}')
        seen.add(token)
        entries.append(item)

    for selection in selections:
        append(selection)
        curated.add(selection['record'])
    for key, row in records.items():
        if key in curated or 'replacedBy' in row:
            continue
        category = row.get('timeline')
        if category is None:
            if row['kind'] == 'event':
                category = 'Operations'
            elif row['date'] != 'unknown' and row['kind'] in ('photo', 'reading'):
                category = 'Photographs' if row['kind'] == 'photo' else 'Field studies'
            else:
                continue
        append(dict(record=key, date=row['date'], category=category,
                    title=row['title'], detail=row['detail']))
    return sorted(entries, key=lambda item: item['date'])
