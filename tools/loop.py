"""Optional supervisor for installations without an external GO loop."""
import argparse
import os
import subprocess
import time

import gnal
import ship
import live


def cycle(launcher):
    gnal.main('start')
    before, _ = gnal.archive()
    if not before['queue']:
        print('No leads remain.')
        return False
    parent = gnal.git('rev-parse','HEAD')
    subprocess.run([launcher, 'run', 'Read AGENTS.md and goal.md. Check public chatter, reconcile FAQ answers and record communitySearch. Execute one GNAL lap using python tools/gnal.py ship. Verify Pages before finishing.'], check=True)
    gnal.clean()
    gnal.branch()
    after, _ = gnal.archive()
    head = gnal.git('rev-parse','HEAD')
    receipt = gnal.read('.scratch/gnal-last.json')
    gnal.check(receipt['sha'] == head and receipt['number'] == len(after['laps']),
               'Missing verified ship receipt for this checkout')
    gnal.check(len(after['laps']) > len(before['laps']) and live.contains(parent, head)
               and live.contains(head, ship.fetch()),
               'Expected published progress on main. Inspect checkout before restarting.')
    return bool(after['queue'])


if __name__ == '__main__':
    os.chdir(gnal.ROOT)
    parser = argparse.ArgumentParser()
    parser.add_argument('--launcher', default='opencode')
    parser.add_argument('--delay', type=int, default=300, help='Seconds between laps')
    parser.add_argument('--once', action='store_true')
    args = parser.parse_args()
    if args.delay < 1:
        parser.error('Use a positive delay')
    try:
        while cycle(args.launcher) and not args.once:
            time.sleep(args.delay)
    except KeyboardInterrupt:
        print('Stopped. Check git status before restarting.')
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
