#!/usr/bin/env python3
"""Entry point: python3 triage_queue.py"""
from triage.cli import TriageCLI


def main() -> None:
    TriageCLI().run()


if __name__ == "__main__":
    main()
