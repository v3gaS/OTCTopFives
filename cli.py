"""Command-line interface for X OTC Top List Bot."""

import argparse
import asyncio
import sys

from bootstrap import bootstrap, ensure_workspace
from config import ENV_PATH
from dotenv import load_dotenv

import runtime


def build_parser():
    parser = argparse.ArgumentParser(
        description='X OTC Top List Bot — scheduled OTC top lists for @play_wallst',
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Build tweets and log actions without posting to X or updating the tweet log/DB',
    )
    parser.add_argument(
        '--once',
        choices=['Morning', 'Evening', 'weekly'],
        metavar='UPDATE',
        help='Run a single update (Morning, Evening, or weekly) then exit',
    )
    parser.add_argument(
        '--preview',
        action='store_true',
        help='Download OTC data, print tweet previews, and exit (no X credentials required)',
    )
    parser.add_argument(
        '--force',
        action='store_true',
        help='With --once, ignore tweet-log dedup for that update',
    )
    parser.add_argument(
        '--skip-auth-check',
        action='store_true',
        help='Skip X API read/post verification on startup',
    )
    return parser


def apply_args(args):
    runtime.DRY_RUN = args.dry_run
    runtime.FORCE_POST = args.force

    if args.preview:
        ensure_workspace()
        load_dotenv(ENV_PATH)
        return

    if args.dry_run:
        ensure_workspace()
        load_dotenv(ENV_PATH)
        return

    bootstrap(strict=True)
    load_dotenv(ENV_PATH)


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    apply_args(args)

    from main import run_cli

    try:
        exit_code = asyncio.run(run_cli(args))
    except KeyboardInterrupt:
        print('\nStopped.')
        exit_code = 0
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
