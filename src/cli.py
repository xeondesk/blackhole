#!/usr/bin/env python3

# CLI entry point for the blackhole project.

import argparse
import sys

from . import readme, update


def build_parser():
    parser = argparse.ArgumentParser(
        description="Unified blackhole file generator CLI."
    )
    subparsers = parser.add_subparsers(dest="command")

    gen = subparsers.add_parser("generate", help="Generate the unified blackhole file.")
    update.add_generator_arguments(gen)

    subparsers.add_parser("readme", help="Update the readme files.")

    return parser


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)

    if argv and argv[0] == "generate":
        update.main(argv[1:])
        return 0

    if argv and argv[0] == "readme":
        parser = build_parser()
        args = parser.parse_args(argv)
        if args.command == "readme":
            readme.main()
            return 0

    parser = build_parser()
    parser.parse_args(argv)
    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
