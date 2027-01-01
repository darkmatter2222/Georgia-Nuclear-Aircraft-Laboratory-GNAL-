"""Keep the last actual change time of each rendered page across deployments."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError
from urllib.request import urlopen
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    LOCAL = ZoneInfo('America/New_York')
except ZoneInfoNotFoundError:
    LOCAL = timezone.utc


def previous(base):
    # The public manifest moves atomically with the deployed HTML. Never
    # treat a temporary outage as a first deployment.
    for attempt in range(4):
        try:
            query = '?build=' + str(time.time_ns())
            try:
                with urlopen(base+'page-dates.json'+query, timeout=20) as r:
                    data = json.load(r)
                if not isinstance(data, dict) or '' not in data:
                    raise ValueError('Invalid page date history')
                return data
            except HTTPError as error:
                if error.code != 404:
                    raise
                with urlopen(base+query, timeout=20) as r:
                    home = r.read().decode()
                if 'GNAL' in home and 'class="page-updated"' not in home:
                    return {}
                raise
        except (OSError, ValueError):
            if attempt == 3:
                raise
            time.sleep(5)


def stamp(html, old, now):
    # Exclude cosmetic CSS changes. The interactive homepage embeds its data.
    content = re.sub(r'<style>.*?</style>', '', html, flags=re.S)
    digest = sha256(content.encode('utf8')).hexdigest()
    if old and old['digest'] == digest:
        now = datetime.fromisoformat(old['updated'])
    iso = now.astimezone(timezone.utc).isoformat(timespec='seconds')
    readable = now.astimezone(LOCAL).strftime('%B %d, %Y at %I:%M:%S %p %Z')
    line = (f'<div class="page-updated" style="font:500 14px/1.6 system-ui;margin:12px 0">'
            f'Last updated <time datetime="{iso}">{readable}</time></div>')
    if '</h1>' not in html:
        raise ValueError('Page missing heading')
    return html.replace('</h1>', '</h1>'+line, 1), dict(digest=digest, updated=iso)
