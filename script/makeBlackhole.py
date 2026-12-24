#!/usr/bin/env python

# Script by gfyoung
# https://github.com/gfyoung
#
# This Python script will generate blackhole files and update the readme file.

from __future__ import print_function

import argparse
import os
import subprocess
import sys

BASEDIR_PATH = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
UPDATE_SCRIPT = os.path.join(BASEDIR_PATH, "script", "updateBlackholeFile.py")
README_SCRIPT = os.path.join(BASEDIR_PATH, "script", "updateReadme.py")


def print_failure(msg):
    """
    Print a failure message.

    Parameters
    ----------
    msg : str
        The failure message to print.
    """

    print("\033[91m" + msg + "\033[0m")


def update_blackhole_file(*flags):
    """
    Wrapper around running updateBlackholeFile.py

    Parameters
    ----------
    flags : varargs
        Commandline flags to pass into updateBlackholeFile.py. For more info, run
        the following command in the terminal or command prompt:

        ```
        python -m src.cli generate -h
        ```
    """

    if subprocess.call([sys.executable, UPDATE_SCRIPT] + list(flags)):
        print_failure("Failed to update blackhole file")
        return False
    return True


def update_readme_file():
    """
    Wrapper around running updateReadme.py
    """

    if subprocess.call([sys.executable, README_SCRIPT]):
        print_failure("Failed to update readme file")
        return False
    return True


def recursively_loop_extensions(extension, extensions, current_extensions):
    """
    Helper function that recursively calls itself to prevent manually creating
    all possible combinations of extensions.

    Will call update_blackhole_file for all combinations of extensions
    """

    c_extensions = extensions.copy()
    c_current_extensions = current_extensions.copy()
    c_current_extensions.append(extension)

    name = "-".join(c_current_extensions)

    params = ("-a", "-n", "-o", "alternates/" + name, "-e") + tuple(
        c_current_extensions
    )
    if not update_blackhole_file(*params):
        return False

    params = (
        "-a",
        "-n",
        "-s",
        "--nounifiedblackhole",
        "-o",
        "alternates/" + name + "-only",
        "-e",
    ) + tuple(c_current_extensions)
    if not update_blackhole_file(*params):
        return False

    while len(c_extensions) > 0:
        if not recursively_loop_extensions(
            c_extensions.pop(0), c_extensions, c_current_extensions
        ):
            return False
    return True


def main():
    parser = argparse.ArgumentParser(
        description="Creates custom blackhole "
        "file from blackhole stored in "
        "data subfolders."
    )
    parser.parse_args()

    # Update the unified blackhole file
    if not update_blackhole_file("-a"):
        return 1

    # List of extensions we want to generate, we will loop over them recursively to prevent manual definitions
    # Only add new extensions to the end of the array, to avoid relocating existing blackhole-files
    extensions = ["fakenews", "gambling", "porn", "social"]

    while len(extensions) > 0:
        if not recursively_loop_extensions(extensions.pop(0), extensions, []):
            return 1

    # Update the readme files.
    if not update_readme_file():
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
