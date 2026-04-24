"""CLI entry: `python -m aibirthday`."""
from __future__ import annotations

import sys

from .agent import BirthdayAgent


def main(argv: list[str] | None = None) -> int:
    BirthdayAgent().run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
