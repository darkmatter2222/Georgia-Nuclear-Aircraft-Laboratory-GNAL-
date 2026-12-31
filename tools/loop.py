"""Optional supervisor for installations without an external GO loop."""
import argparse
import os
import subprocess
import time

import gnal


def cycle(launcher):
    gnal.main('start')
    before, _ = gnal.archive()
    if not before['queue']:
        print('No leads remain.')
        return False
    parent = gnal.git('rev-parse','HEAD')
    number = len(before['laps']) + 1
    subprocess.run([launcher, 'run', 'Read AGENTS.md and goal.md. Execute and publish exactly one GNAL research lap.'], check=True)
    gnal.clean()
    gnal.branch()
    after, _ = gnal.archive()
    head = gnal.git('rev-parse','HEAD')
    gnal.check(len(after['laps']) == number and gnal.git('rev-parse','HEAD^') == parent
               and gnal.git('log','-1','--format=%s') == f'GNAL lap {number:06}'
               and gnal.git('ls-remote','origin','refs/heads/main').split()[0] == head,
               'Expected one new validated and published lap. Inspect checkout before restarting.')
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
