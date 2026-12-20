"""hirefactory command line: check the repo, list roles, print a spin.

failure modes: bad input or a failed check exits nonzero with the reason on
stderr; a clean check exits zero and prints what passed.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .ledger import verify_repo
from .onepage import load_one_pagers, render_role
from .spins import list_roles, load_spin
from .tone import scan_repo


def _check(root: Path) -> int:
    problems = verify_repo(root) + scan_repo(root)
    roles = list_roles(root)
    if not roles:
        problems.append("no resume spins found under resume-spins/")
    if problems:
        for problem in problems:
            print(f"FAIL {problem}", file=sys.stderr)
        return 1
    print("ledger hashes ok")
    print("tone and privacy scan ok")
    print("spins found: " + ", ".join(roles))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="hirefactory")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check", help="verify ledger hashes and scan public pages")
    sub.add_parser("list-spins", help="list resume spin role families")
    spin = sub.add_parser("spin", help="print one resume spin")
    spin.add_argument("role", help="role family folder name")
    one = sub.add_parser("one-page", help="render one role family to a one-page pdf")
    one.add_argument("role", help="role family folder name")
    one.add_argument("-o", "--out", type=Path, required=True, help="output pdf path")
    one.add_argument("--data", type=Path, default=None, help="one-page data json path")
    sub.add_parser("one-pages", help="render every role family to resume-spins/<role>/one-page.pdf")
    args = parser.parse_args(argv)
    try:
        if args.command == "check":
            return _check(args.root)
        if args.command == "list-spins":
            print("\n".join(list_roles(args.root)))
            return 0
        if args.command == "one-page":
            print(render_role(args.root, args.role, args.out, data_path=args.data))
            return 0
        if args.command == "one-pages":
            from .onepage import DATA_REL

            for role in load_one_pagers(args.root / DATA_REL):
                out = args.root / "resume-spins" / role / "one-page.pdf"
                print(render_role(args.root, role, out))
            return 0
        print(load_spin(args.root, args.role))
        return 0
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
