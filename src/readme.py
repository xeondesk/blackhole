#!/usr/bin/env python3

# This module updates the readme files in this repo.

import json
import os
import time
from string import Template

from .paths import path_join_robust as default_path_join_robust

# Project Settings
BASEDIR_PATH = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
README_FILENAME = "readme.md"
README_DATA_FILENAME = "readmeData.json"


def update_readme_data(
    readme_file: str,
    *,
    path_join_robust_fn=None,
    **readme_updates,
) -> None:
    """
    Update the host and website information provided in the README JSON data.
    """

    path_join_robust = path_join_robust_fn or default_path_join_robust

    extensions = readme_updates["extensions"]
    outputsubfolder = readme_updates["outputsubfolder"]
    numberofrules = readme_updates["numberofrules"]
    sourcesdata = readme_updates["sourcesdata"]
    nounifiedblackhole = readme_updates["nounifiedblackhole"]

    extensions_key = "base"
    if extensions:
        extensions_key = "-".join(extensions)
        if nounifiedblackhole:
            extensions_key = extensions_key + "-only"

    generation_data = {
        "location": path_join_robust(outputsubfolder, ""),
        "no_unified_blackhole": nounifiedblackhole,
        "entries": numberofrules,
        "sourcesdata": sourcesdata,
    }

    with open(readme_file, "r") as f:
        readme_data = json.load(f)
        readme_data[extensions_key] = generation_data

    for denomination, data in readme_data.copy().items():
        if "location" in data and data["location"] and "\\" in data["location"]:
            readme_data[denomination]["location"] = data["location"].replace("\\", "/")

    with open(readme_file, "w") as f:
        json.dump(readme_data, f)


def main() -> None:
    s = Template(
        "${description} | [Readme](https://github.com/KhulnaSoft/"
        "blackhole/blob/master/${location}readme.md) | "
        "[link](https://raw.githubusercontent.com/KhulnaSoft/"
        "blackhole/master/${location}blackhole) | "
        "${fmtentries} | "
        "[link](http://opensource.khulnasoft.com/blackhole/${location}blackhole)"
    )
    readme_data_path = os.path.join(BASEDIR_PATH, README_DATA_FILENAME)
    with open(readme_data_path, "r", encoding="utf-8", newline="\n") as f:
        data = json.load(f)

    keys = list(data.keys())
    # Sort by the number of en-dashes in the key
    # and then by the key string itself.
    keys.sort(
        key=lambda item: (
            item.replace("-only", "").count("-"),
            item.replace("-only", ""),
        )
    )

    toc_rows = ""
    for key in keys:
        data[key]["fmtentries"] = "{:,}".format(data[key]["entries"])
        if key == "base":
            data[key]["description"] = "Unified blackhole = **(adware + malware)**"
        else:
            if data[key]["no_unified_blackhole"]:
                data[key]["description"] = (
                    "**" + key.replace("-only", "").replace("-", " + ") + "**"
                )
            else:
                data[key]["description"] = (
                    "Unified blackhole **+ " + key.replace("-", " + ") + "**"
                )

        if "\\" in data[key]["location"]:
            data[key]["location"] = data[key]["location"].replace("\\", "/")

        toc_rows += s.substitute(data[key]) + "\n"

    row_defaults = {
        "name": "",
        "homeurl": "",
        "url": "",
        "license": "",
        "issues": "",
        "description": "",
    }

    t = Template(
        "${name} |[link](${homeurl})"
        " | [raw](${url}) | ${license} | [issues](${issues})| ${description}"
    )
    size_history_graph = (
        "![Size history](https://raw.githubusercontent.com/KhulnaSoft/"
        "blackhole/master/blackhole_file_size_history.png)"
    )
    template_path = os.path.join(BASEDIR_PATH, "readme_template.md")
    for key in keys:
        extensions = key.replace("-only", "").replace("-", ", ")
        extensions_str = "* Extensions: **" + extensions + "**."
        if data[key]["no_unified_blackhole"]:
            extensions_header = "Limited to the extensions: " + extensions
        else:
            extensions_header = (
                "Unified blackhole file with " + extensions + " extensions"
            )

        source_rows = ""
        source_list = data[key]["sourcesdata"]

        for source in source_list:
            this_row = {}
            this_row.update(row_defaults)
            this_row.update(source)
            source_rows += t.substitute(this_row) + "\n"

        output_path = os.path.join(
            BASEDIR_PATH, data[key]["location"], README_FILENAME
        )
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(
            output_path,
            "wt",
            encoding="utf-8",
            newline="\n",
        ) as out:
            with open(template_path, encoding="utf-8", newline="\n") as template:
                for line in template:
                    line = line.replace(
                        "@GEN_DATE@", time.strftime("%B %d %Y", time.gmtime())
                    )
                    line = line.replace("@EXTENSIONS@", extensions_str)
                    line = line.replace("@EXTENSIONS_HEADER@", extensions_header)
                    line = line.replace(
                        "@NUM_ENTRIES@", "{:,}".format(data[key]["entries"])
                    )
                    line = line.replace(
                        "@SUBFOLDER@", os.path.join(data[key]["location"], "")
                    )
                    line = line.replace("@TOCROWS@", toc_rows)
                    line = line.replace("@SOURCEROWS@", source_rows)
                    # insert the size graph on the home readme only, for now.
                    if key == "base":
                        line = line.replace("@SIZEHISTORY@", size_history_graph)
                    else:
                        line = line.replace(
                            "@SIZEHISTORY@", "![Size history](stats.png)"
                        )

                    out.write(line)


if __name__ == "__main__":
    main()
