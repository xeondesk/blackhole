"""Rule normalization, domain encoding, and exclusion handling."""

import os
import re
from pathlib import Path
from typing import List, Optional, Tuple

from .files import maybe_copy_example_file as default_maybe_copy_example_file
from .files import write_data as default_write_data
from .paths import BASEDIR_PATH
from .settings import get_defaults as default_settings


def exclude_domain(
    domain: str,
    exclusion_pattern: str,
    exclusion_regexes: List[re.Pattern],
) -> List[re.Pattern]:
    """
    Exclude a domain from being blocked by appending its regex to the list.
    """

    exclusion_regex = re.compile(exclusion_pattern + domain)
    exclusion_regexes.append(exclusion_regex)

    return exclusion_regexes


def matches_exclusions(
    stripped_rule: str,
    exclusion_regexes: List[re.Pattern],
) -> bool:
    """
    Check whether a rule matches an exclusion rule.
    """

    try:
        stripped_domain = stripped_rule.split()[1]
    except IndexError:
        stripped_domain = stripped_rule

    for exclusion_regex in exclusion_regexes:
        if exclusion_regex.search(stripped_domain):
            return True

    return False


def remove_dups_and_excl(
    merge_file,
    exclusion_regexes: List[re.Pattern],
    output_file=None,
    settings: Optional[dict] = None,
    *,
    maybe_copy_example_file_fn=None,
    matches_exclusions_fn=None,
    strip_rule_fn=None,
    normalize_rule_fn=None,
    write_data_fn=None,
):
    """
    Remove duplicates and remove blackhole entries that are excluded.
    """

    maybe_copy = (
        maybe_copy_example_file_fn or default_maybe_copy_example_file
    )
    matches_fn = matches_exclusions_fn or matches_exclusions
    strip_fn = strip_rule_fn or strip_rule
    normalize_fn = normalize_rule_fn or normalize_rule
    write_fn = write_data_fn or default_write_data

    settings = settings or default_settings(BASEDIR_PATH)
    number_of_rules = settings["numberofrules"]
    maybe_copy(settings["whitelistfile"])

    if os.path.isfile(settings["whitelistfile"]):
        with open(settings["whitelistfile"], "r") as ins:
            for line in ins:
                line = line.strip(" \t\n\r")
                if line and not line.startswith("#"):
                    settings["exclusions"].append(line)

    output_path_str = settings["outputpath"]
    if not os.path.exists(output_path_str):
        os.makedirs(output_path_str)

    if output_file is None:
        final_file = open(
            str(Path(output_path_str) / "blackhole"), "w+b"
        )
    else:
        final_file = output_file

    merge_file.seek(0)
    hostnames = {"localhost", "localhost.localdomain", "local", "broadcasthost"}
    exclusions = settings["exclusions"]

    for line in merge_file.readlines():
        write_line = True
        line = line.decode("UTF-8")
        line = line.replace("\t+", " ")
        line = line.rstrip(" .")

        if line[0] == "#" or re.match(r"^\s*$", line[0]):
            write_fn(final_file, line)
            continue
        if "::1" in line:
            continue

        stripped_rule = strip_fn(line)
        if not stripped_rule or matches_fn(stripped_rule, exclusion_regexes):
            continue

        if "@" in stripped_rule:
            continue

        hostname, normalized_rule = normalize_fn(
            stripped_rule,
            target_ip=settings["targetip"],
            keep_domain_comments=settings["keepdomaincomments"],
        )

        for exclude in exclusions:
            if re.search(r"(^|[\s\.])" + re.escape(exclude) + r"\s", line):
                write_line = False
                break

        if normalized_rule and (hostname not in hostnames) and write_line:
            write_fn(final_file, normalized_rule)
            hostnames.add(hostname)
            number_of_rules += 1

    settings["numberofrules"] = number_of_rules
    merge_file.close()

    if output_file is None:
        return final_file


def normalize_rule(
    rule: str,
    target_ip: str,
    keep_domain_comments: bool,
) -> Tuple[Optional[str], Optional[str]]:
    """
    Standardize and format the rule string provided.
    Returns a tuple of (hostname, rule_string).
    """

    def normalize_response(
        extracted_hostname: str,
        extracted_suffix: Optional[str],
    ) -> Tuple[str, str]:
        rule = "%s %s" % (target_ip, extracted_hostname)

        if keep_domain_comments and extracted_suffix:
            if not extracted_suffix.strip().startswith("#"):
                rule += " #%s" % extracted_suffix
            else:
                rule += " %s" % extracted_suffix

        return extracted_hostname, rule + "\n"

    regex = r"^\s*(\d{1,3}\.){3}\d{1,3}\s+([\w\.-]+[a-zA-Z])(.*)"
    result = re.search(regex, rule)

    if result:
        hostname, suffix = result.group(2, 3)
        hostname = hostname.lower().strip()
        return normalize_response(hostname, suffix)

    regex = r"^\s*(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\s*(.*)"
    result = re.search(regex, rule)

    if result:
        ip_host, suffix = result.group(2, 3)
        ip_host = ip_host.strip()
        return normalize_response(ip_host, suffix)

    if ":" not in rule:
        regex = r"^\s*([\w\.-]+[a-zA-Z])(.*)"
        result = re.search(regex, rule)

        if result:
            hostname, suffix = result.group(1, 2)
            hostname = hostname.lower().strip()
            return normalize_response(hostname, suffix)

    print("==>%s<==" % rule)
    return None, None


def strip_rule(line: str) -> str:
    """
    Sanitize a rule string provided before writing it to the output blackhole file.
    """

    return " ".join(line.split())


def domain_to_idna(line: str) -> str:
    """
    Encode a domain present in a line into IDNA to avoid encoding issues.
    """

    if not line.startswith("#"):
        tabs = "\t"
        space = " "

        tabs_position, space_position = (line.find(tabs), line.find(space))

        if tabs_position > -1 and space_position > -1:
            if space_position < tabs_position:
                separator = space
            else:
                separator = tabs
        elif tabs_position != -1:
            separator = tabs
        elif space_position != -1:
            separator = space
        else:
            separator = ""

        if separator:
            splited_line = line.split(separator)

            try:
                index = 1
                while index < len(splited_line):
                    if splited_line[index]:
                        break
                    index += 1

                if "#" in splited_line[index]:
                    index_comment = splited_line[index].find("#")

                    if index_comment > -1:
                        comment = splited_line[index][index_comment:]

                        splited_line[index] = (
                            splited_line[index]
                            .split(comment)[0]
                            .encode("IDNA")
                            .decode("UTF-8")
                            + comment
                        )

                splited_line[index] = splited_line[index].encode("IDNA").decode("UTF-8")
            except IndexError:
                pass
            return separator.join(splited_line)

        return line.encode("IDNA").decode("UTF-8")

    return line.encode("UTF-8").decode("UTF-8")
