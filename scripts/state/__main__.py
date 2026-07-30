#!/usr/bin/env python3
"""Unified entrypoint: python3 scripts/state seen list | tracker add ..."""

from __future__ import annotations

import sys

from . import seen_jobs, tracker


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: python3 -m scripts.state <seen|tracker> <subcommand> ...", file=sys.stderr)
        print("       ./scripts/jc-state <seen|tracker> <subcommand> ...", file=sys.stderr)
        return 1
    domain = sys.argv[1]
    rest = sys.argv[2:]
    if domain == "seen":
        return seen_jobs.main(rest)
    if domain == "tracker":
        return tracker.main(rest)
    print(f"unknown domain: {domain}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
