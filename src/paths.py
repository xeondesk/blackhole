"""Path resolution and filesystem traversal utilities for the blackhole project."""

import fnmatch
import locale
import os
import sys
from glob import glob
from typing import List

BASEDIR_PATH = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))


def pj(path, *paths) -> str:
    """Join path components, raising a locale error if encoding fails."""

    try:
        path = str(path)
        paths = [str(another_path) for another_path in paths]
        return os.path.join(path, *paths)
    except UnicodeDecodeError as e:
        raise locale.Error(
            "Unable to construct path. This is likely a LOCALE issue:\n\n" + str(e)
        )


def path_join_robust(path, *paths) -> str:
    """
    Wrapper around os.path.join with handling for locale issues.
    """

    try:
        path = str(path)
        paths = [str(another_path) for another_path in paths]

        return os.path.join(path, *paths)
    except UnicodeDecodeError as e:
        raise locale.Error(
            "Unable to construct path. This is likely a LOCALE issue:\n\n" + str(e)
        )


def recursive_glob(stem: str, file_pattern: str) -> List[str]:
    """
    Recursively match files in a directory according to a pattern.
    """

    if sys.version_info >= (3, 5):
        return glob(stem + "/**/" + file_pattern, recursive=True)
    else:
        if stem == str("*"):
            stem = "."
        matches = []
        for root, dirnames, filenames in os.walk(stem):
            for filename in fnmatch.filter(filenames, file_pattern):
                matches.append(path_join_robust(root, filename))
    return matches


def list_dir_no_hidden(path: str) -> List[str]:
    """
    List all files in a directory, except for hidden files.
    """

    return glob(os.path.join(path, "*"))
