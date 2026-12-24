"""File writing and copy utilities used by the blackhole generator."""

import os
import shutil
import time

from .paths import path_join_robust


def write_data(f, data: str) -> None:
    """
    Write data to a file object.
    """

    f.write(bytes(data, "UTF-8"))


def maybe_copy_example_file(file_path: str) -> None:
    """
    Given a file path, copy over its ".example" if the path doesn't exist.
    """

    if not os.path.isfile(file_path):
        example_file_path = file_path + ".example"
        if os.path.isfile(example_file_path):
            shutil.copyfile(example_file_path, file_path)


def remove_old_blackhole_file(
    path_to_file: str,
    file_name: str,
    backup: bool,
    join_path=path_join_robust,
) -> None:
    """
    Remove the old blackhole file (hotfix to avoid merge artifacts/duplicates).
    """

    full_file_path = join_path(path_to_file, file_name)

    if os.path.exists(full_file_path):
        if backup:
            backup_file_path = full_file_path + "-{}".format(
                time.strftime("%Y-%m-%d-%H-%M-%S")
            )
            shutil.copy(full_file_path, backup_file_path)

        os.remove(full_file_path)

    if not os.path.exists(path_to_file):
        os.makedirs(path_to_file)

    open(full_file_path, "a").close()
