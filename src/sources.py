"""Source discovery, download, and merge-file creation logic."""

import json
import os
import tempfile
from typing import List

try:
    import requests
except ImportError:
    raise ImportError(
        "This project's dependencies have changed. The Requests library ("
        "https://docs.python-requests.org/en/latest/) is now required."
    )

from .files import maybe_copy_example_file as default_maybe_copy_example_file
from .files import write_data as default_write_data
from .paths import (
    BASEDIR_PATH,
    path_join_robust as default_path_join_robust,
    recursive_glob as default_recursive_glob,
)
from .rules import domain_to_idna as default_domain_to_idna
from .settings import get_defaults as default_settings


def sort_sources(sources: List[str]) -> List[str]:
    """
    Sorts the sources. KhulnaSoft's lists get on top, rest sorted alphabetically.
    """

    result = sorted(
        sources.copy(),
        key=lambda x: x.lower().replace("-", "").replace("_", "").replace(" ", ""),
    )

    steven_black_positions = [
        x for x, y in enumerate(result) if "khulnasoft" in y.lower()
    ]

    for index in steven_black_positions:
        result.insert(0, result.pop(index))

    return result


def update_sources_data(
    sources_data: List[dict],
    *,
    recursive_glob_fn=None,
    path_join_robust_fn=None,
    sort_sources_fn=None,
    **sources_params,
) -> List[dict]:
    """
    Update the sources data and information for each source.
    Returns the original source data list with new source data appended.
    """

    glob_fn = recursive_glob_fn or default_recursive_glob
    join_fn = path_join_robust_fn or default_path_join_robust
    sort_fn = sort_sources_fn or sort_sources

    source_data_filename = sources_params["sourcedatafilename"]
    datapath = sources_params["datapath"]
    extensionspath = sources_params["extensionspath"]

    if not sources_params["nounifiedblackhole"]:
        for source in sort_fn(
            glob_fn(datapath, source_data_filename)
        ):
            update_file = open(source, "r", encoding="UTF-8")
            try:
                update_data = json.load(update_file)
                sources_data.append(update_data)
            finally:
                update_file.close()

    for source in sources_params["extensions"]:
        source_dir = join_fn(extensionspath, source)
        for update_file_path in sort_fn(
            glob_fn(source_dir, source_data_filename)
        ):
            update_file = open(update_file_path, "r")
            try:
                update_data = json.load(update_file)
                sources_data.append(update_data)
            finally:
                update_file.close()

    return sources_data


def jsonarray(json_array_string: str) -> str:
    """
    Convert a JSON array string into one host per line,
    prefixing each line with "127.0.0.1 ".
    """

    temp_list = json.loads(json_array_string)
    hostlines = "127.0.0.1 " + "\n127.0.0.1 ".join(temp_list)
    return hostlines


def update_all_sources(
    source_data_filename: str,
    host_filename: str,
    *,
    recursive_glob_fn=None,
    sort_sources_fn=None,
    get_file_by_url_fn=None,
    write_data_fn=None,
    basedir_path=None,
    path_join_robust_fn=None,
) -> None:
    """
    Update all host files, regardless of folder depth.
    """

    glob_fn = recursive_glob_fn or default_recursive_glob
    sort_fn = sort_sources_fn or sort_sources
    get_url_fn = get_file_by_url_fn or get_file_by_url
    write_fn = write_data_fn or default_write_data
    join_fn = path_join_robust_fn or default_path_join_robust
    basedir = basedir_path or BASEDIR_PATH

    transform_methods = {"jsonarray": jsonarray}

    all_sources = sort_fn(glob_fn("*", source_data_filename))

    for source in all_sources:
        update_file = open(source, "r", encoding="UTF-8")
        update_data = json.load(update_file)
        update_file.close()

        if update_data.get("pause", False):
            continue

        update_url = update_data["url"]
        update_transforms = []
        if update_data.get("transforms"):
            update_transforms = update_data["transforms"]

        print("Updating source " + os.path.dirname(source) + " from " + update_url)

        try:
            updated_file = get_url_fn(update_url)

            for transform in update_transforms:
                updated_file = transform_methods[transform](updated_file)

            updated_file = updated_file.replace("\r", "")

            blackhole_file = open(
                join_fn(basedir, os.path.dirname(source), host_filename),
                "wb",
            )
            write_fn(blackhole_file, updated_file)
            blackhole_file.close()
        except Exception:
            print("Error in updating source: ", update_url)


def create_initial_file(
    nounifiedblackhole: bool = False,
    settings: dict = None,
    *,
    recursive_glob_fn=None,
    write_data_fn=None,
    maybe_copy_example_file_fn=None,
    sort_sources_fn=None,
    path_join_robust_fn=None,
):
    """
    Initialize the temporary file in which we merge all host files.
    """

    glob_fn = recursive_glob_fn or default_recursive_glob
    write_fn = write_data_fn or default_write_data
    maybe_copy_fn = (
        maybe_copy_example_file_fn or default_maybe_copy_example_file
    )
    sort_fn = sort_sources_fn or sort_sources
    join_fn = path_join_robust_fn or default_path_join_robust

    settings = settings or default_settings(BASEDIR_PATH)
    merge_file = tempfile.NamedTemporaryFile()

    if not nounifiedblackhole:
        for source in sort_fn(
            glob_fn(str(settings["datapath"]), settings["hostfilename"])
        ):
            start = "# Start {}\n\n".format(
                os.path.basename(os.path.dirname(source))
            )
            end = "\n# End {}\n\n".format(os.path.basename(os.path.dirname(source)))

            with open(source, "r", encoding="UTF-8") as curFile:
                write_fn(merge_file, start + curFile.read() + end)

    for source in settings["extensions"]:
        for filename in sort_fn(
            glob_fn(
                join_fn(settings["extensionspath"], source),
                settings["hostfilename"],
            )
        ):
            with open(filename, "r") as curFile:
                write_fn(merge_file, curFile.read())

    maybe_copy_fn(settings["blacklistfile"])

    if os.path.isfile(settings["blacklistfile"]):
        with open(settings["blacklistfile"], "r") as curFile:
            write_fn(merge_file, curFile.read())

    return merge_file


def get_file_by_url(
    url: str,
    params=None,
    *,
    domain_to_idna_fn=None,
    **kwargs,
):
    """
    Retrieve the contents of the blackhole file at the URL,
    then pass it through domain_to_idna().
    """

    domain_to_idna = domain_to_idna_fn or default_domain_to_idna

    try:
        req = requests.get(url=url, params=params, **kwargs)
    except requests.exceptions.RequestException:
        print("Error retrieving data from {}".format(url))
        return None

    req.encoding = req.apparent_encoding
    res_text = "\n".join(
        [domain_to_idna(line) for line in req.text.split("\n")]
    )
    return res_text
