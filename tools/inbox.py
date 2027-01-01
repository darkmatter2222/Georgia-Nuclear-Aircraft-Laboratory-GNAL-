"""Read public issue metadata only. Never import user text into a shell or the archive."""
import json
from urllib.request import urlopen

from live import REPO


def review():
    base = f'https://github.com/{REPO}/issues'
    print('Review contributions and corrections, including new comments:', base)
    try:
        url = f'https://api.github.com/repos/{REPO}/issues?state=open&sort=updated&direction=desc&per_page=100'
        with urlopen(url, timeout=10) as response:
            items = json.load(response)
        issues = [i for i in items if 'pull_request' not in i]
        for item in issues:
            print(f"{base}/{int(item['number'])} · updated {item['updated_at']} · {int(item['comments'])} comments")
        if len(items) == 100:
            print('Check remaining pages on GitHub.')
        elif not issues:
            print('No open submissions.')
    except (ValueError, KeyError, OSError, TypeError) as exc:
        print('Issue list unavailable. Check GitHub manually.', exc)


if __name__ == '__main__':
    review()
