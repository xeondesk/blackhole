"""Output formatting utilities for generated blackhole files."""

import os
import platform
import socket
import time
from typing import List

from .files import maybe_copy_example_file as default_maybe_copy_example_file
from .files import write_data as default_write_data
from .paths import BASEDIR_PATH
from .paths import path_join_robust as default_path_join_robust

STATIC_HEADER_LINES: List[str] = [
    "127.0.0.1 localhost",
    "127.0.0.1 localhost.localdomain",
    "127.0.0.1 local",
    "255.255.255.255 broadcasthost",
    "::1 localhost",
    "::1 ip6-localhost",
    "::1 ip6-loopback",
    "fe80::1%lo0 localhost",
    "ff00::0 ip6-localnet",
    "ff00::0 ip6-mcastprefix",
    "ff02::1 ip6-allnodes",
    "ff02::2 ip6-allrouters",
    "ff02::3 ip6-allblackhole",
    "0.0.0.0 0.0.0.0",
]


def write_opening_header(
    final_file,
    *,
    write_data_fn=None,
    maybe_copy_example_file_fn=None,
    basedir_path=None,
    path_join_robust_fn=None,
    **header_params,
) -> None:
    """
    Write the header information into the newly-created blackhole file.
    """

    write_data = write_data_fn or default_write_data
    maybe_copy_example_file = (
        maybe_copy_example_file_fn or default_maybe_copy_example_file
    )
    basedir = basedir_path or BASEDIR_PATH
    path_join_robust = path_join_robust_fn or default_path_join_robust

    extensions = header_params["extensions"]
    numberofrules = header_params["numberofrules"]
    outputsubfolder = header_params["outputsubfolder"]
    skipstaticblackhole = header_params["skipstaticblackhole"]
    nounifiedblackhole = header_params["nounifiedblackhole"]

    final_file.seek(0)  # Reset file pointer.
    file_contents = final_file.read()  # Save content.

    final_file.seek(0)  # Write at the top.

    extensions = list(extensions or [])
    no_unified_blackhole = nounifiedblackhole

    def w(data: str) -> None:
        write_data(final_file, data)

    if extensions:
        if no_unified_blackhole:
            if len(extensions) > 1:
                w(
                    "# Title: khulnasoft/blackhole extensions {0} and {1} \n#\n".format(
                        ", ".join(extensions[:-1]), extensions[-1]
                    )
                )
            else:
                w(
                    "# Title: khulnasoft/blackhole extension {0}\n#\n".format(
                        ", ".join(extensions)
                    )
                )
        else:
            if len(extensions) > 1:
                w(
                    "# Title: khulnasoft/blackhole with the {0} and {1} extensions\n#\n".format(
                        ", ".join(extensions[:-1]), extensions[-1]
                    )
                )
            else:
                w(
                    "# Title: khulnasoft/blackhole with the {0} extension\n#\n".format(
                        ", ".join(extensions)
                    )
                )
    else:
        w("# Title: khulnasoft/blackhole\n#\n")

    w("# This blackhole file is a merged collection ")
    w("of blackhole from reputable sources,\n")
    w("# with a dash of crowd sourcing via GitHub\n#\n")
    w(
        "# Date: "
        + time.strftime("%d %B %Y %H:%M:%S (%Z)", time.gmtime())
        + "\n"
    )

    if extensions:
        if nounifiedblackhole:
            w(
                "# The unified blackhole file was not used while generating this file.\n"
                "# Extensions used to generate this file: "
                + ", ".join(extensions)
                + "\n"
            )
        else:
            w(
                "# Extensions added to this file: "
                + ", ".join(extensions)
                + "\n",
            )

    w(
        (
            "# Number of unique domains: {:,}\n#\n".format(
                numberofrules
            )
        ),
    )
    w(
        "# Fetch the latest version of this file: "
        "https://raw.githubusercontent.com/khulnasoft/blackhole/master/"
        + path_join_robust(outputsubfolder, "").replace("\\", "/")
        + "blackhole\n",
    )
    w("# Project home page: https://github.com/khulnasoft/blackhole\n")
    w(
        "# Project releases: https://github.com/khulnasoft/blackhole/releases\n#\n",
    )
    w("# ===============================================================\n")
    w("\n")

    if not skipstaticblackhole:
        for line in STATIC_HEADER_LINES:
            w(line + "\n")

        if platform.system() == "Linux":
            w("127.0.1.1 " + socket.gethostname() + "\n")
            w("127.0.0.53 " + socket.gethostname() + "\n")

        w("\n")

    preamble = path_join_robust(basedir, "myblackhole")
    maybe_copy_example_file(preamble)

    if os.path.isfile(preamble):
        with open(preamble, "r") as f:
            w(f.read())

    w(file_contents.decode("UTF-8") if isinstance(file_contents, bytes) else file_contents)


def compress_file(
    input_file,
    target_ip: str,
    output_file,
    *,
    write_data_fn=None,
) -> None:
    """
    Reduce the file dimension removing non-necessary lines (empty lines and
    comments) and putting multiple domains in each line.
    """

    write_data = write_data_fn or default_write_data

    input_file.seek(0)
    write_data(output_file, "\n")

    target_ip_len = len(target_ip)
    lines = [target_ip]
    lines_index = 0
    for line in input_file.readlines():
        line = line.decode("UTF-8")

        if line.startswith(target_ip):
            if lines[lines_index].count(" ") < 9:
                lines[lines_index] += (
                    " " + line[target_ip_len : line.find("#")].strip()
                )
            else:
                lines[lines_index] += "\n"
                lines.append(line[: line.find("#")].strip())
                lines_index += 1

    for line in lines:
        write_data(output_file, line)

    input_file.close()


def minimise_file(
    input_file,
    target_ip: str,
    output_file,
    *,
    write_data_fn=None,
) -> None:
    """
    Reduce the file dimension removing non-necessary lines (empty lines and comments).
    """

    write_data = write_data_fn or default_write_data

    input_file.seek(0)
    write_data(output_file, "\n")

    lines = []
    for line in input_file.readlines():
        line = line.decode("UTF-8")

        if line.startswith(target_ip):
            lines.append(line[: line.find("#")].strip() + "\n")

    for line in lines:
        write_data(output_file, line)

    input_file.close()
