"""Wait for the exact Pages upload to appear in this workflow run's artifact list."""
import json
import os
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def find_upload(name):
    url = (f"{os.environ['GITHUB_API_URL']}/repos/{os.environ['GITHUB_REPOSITORY']}"
           f"/actions/runs/{os.environ['GITHUB_RUN_ID']}/artifacts?{urlencode({'name': name})}")
    request = Request(url, headers={
        'Authorization': 'Bearer ' + os.environ['GH_TOKEN'],
        'Accept': 'application/vnd.github+json',
        'Cache-Control': 'no-cache',
    })
    with urlopen(request, timeout=10) as response:
        return json.load(response)['artifacts']


def wait(name, artifact_id, fetch=find_upload, sleep=time.sleep):
    if not name or not artifact_id.isdecimal():
        raise ValueError('Upload did not return an artifact name and numeric ID')
    # Upload completion and visibility to the deployment service can differ.
    for delay in (3, 5, 10, 20, 30, 45):
        sleep(delay)
        try:
            matches = [a for a in fetch(name) if a['name'] == name]
        except HTTPError as exc:
            if exc.code in (401, 403):
                raise
            print(f'Artifact listing returned HTTP {exc.code}', flush=True)
            continue
        except (OSError, ValueError) as exc:
            print(f'Artifact listing unavailable: {exc}', flush=True)
            continue
        if len(matches) == 1:
            item = matches[0]
            if (str(item['id']) == artifact_id and not item['expired']
                    and item['size_in_bytes'] > 0):
                print(f'Confirmed {name} (ID {artifact_id}) after {delay}s backoff')
                return
        print(f'Waiting for {name} ID {artifact_id}. Matching IDs: '
              f'{[a["id"] for a in matches]}', flush=True)
    raise RuntimeError(f'Cannot verify a unique, nonempty upload for {name} ID {artifact_id}')


if __name__ == '__main__':
    wait(os.environ['PAGES_ARTIFACT'], os.environ['UPLOAD_ID'])
