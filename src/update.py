#!/usr/bin/env python3

# Refactored blackhole file generator.
# Combines multiple host file sources into one unique, de-duplicated host file.

from __future__ import annotations

import argparse
import os
import platform
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Optional

from . import output, readme, rules, settings as settings_module, sources
from .files import maybe_copy_example_file as _maybe_copy_example_file
from .files import remove_old_blackhole_file as _remove_old_blackhole_file
from .files import write_data as _write_data
from .paths import BASEDIR_PATH
from .paths import list_dir_no_hidden as _list_dir_no_hidden
from .paths import path_join_robust as _path_join_robust
from .paths import pj as _pj
from .paths import recursive_glob as _recursive_glob
from .rules import (
    domain_to_idna,
    exclude_domain,
    matches_exclusions,
    normalize_rule,
    strip_rule,
)
from .sources import jsonarray, sort_sources  # noqa: F401

# Syntactic sugar for "sudo" command in UNIX / Linux
if platform.system() == "OpenBSD":
    SUDO = ["/usr/bin/doas"]
elif platform.system() == "Windows":
    SUDO = ["powershell", "Start-Process", "powershell", "-Verb", "runAs"]
else:
    SUDO = ["/usr/bin/env", "sudo"]


# ---------------------------------------------------------------------------
# Compatibility helpers and public API re-exports
# ---------------------------------------------------------------------------

def get_defaults() -> dict:
    """Return default generator settings rooted at the current repository."""

    return settings_module.get_defaults(BASEDIR_PATH)


def path_join_robust(path, *paths) -> str:
    """Join paths while preserving the public update.path_join_robust API."""

    return _path_join_robust(path, *paths)


def recursive_glob(stem: str, file_pattern: str) -> List[str]:
    """Recursively match files while preserving the update.recursive_glob API."""

    return _recursive_glob(stem, file_pattern)


def list_dir_no_hidden(path: str) -> List[str]:
    """List directory entries while preserving the update.list_dir_no_hidden API."""

    return _list_dir_no_hidden(path)


def write_data(f, data: str) -> None:
    """Write bytes data to a file object."""

    return _write_data(f, data)


def maybe_copy_example_file(file_path: str) -> None:
    """Copy a .example file into place when the target does not exist."""

    return _maybe_copy_example_file(file_path)


def remove_old_blackhole_file(
    path_to_file: str,
    file_name: str,
    backup: bool,
) -> None:
    """Remove the old generated blackhole file before writing a new one."""

    return _remove_old_blackhole_file(
        path_to_file,
        file_name,
        backup,
        join_path=path_join_robust,
    )


def update_sources_data(
    sources_data: List[dict],
    **sources_params,
) -> List[dict]:
    """Update source metadata collected from data and extension folders."""

    return sources.update_sources_data(
        sources_data,
        recursive_glob_fn=recursive_glob,
        path_join_robust_fn=path_join_robust,
        sort_sources_fn=sort_sources,
        **sources_params,
    )


def update_all_sources(
    source_data_filename: str,
    host_filename: str,
) -> None:
    """Update all source host files."""

    return sources.update_all_sources(
        source_data_filename,
        host_filename,
        recursive_glob_fn=recursive_glob,
        sort_sources_fn=sort_sources,
        get_file_by_url_fn=get_file_by_url,
        write_data_fn=write_data,
        basedir_path=BASEDIR_PATH,
        path_join_robust_fn=path_join_robust,
    )


def create_initial_file(
    nounifiedblackhole: bool = False,
    settings: Optional[dict] = None,
):
    """Create the temporary merge file from data, extensions, and blacklist."""

    settings = settings or get_defaults()
    return sources.create_initial_file(
        nounifiedblackhole=nounifiedblackhole,
        settings=settings,
        recursive_glob_fn=recursive_glob,
        write_data_fn=write_data,
        maybe_copy_example_file_fn=maybe_copy_example_file,
        sort_sources_fn=sort_sources,
        path_join_robust_fn=path_join_robust,
    )


def get_file_by_url(
    url: str,
    params=None,
    **kwargs,
) -> Optional[str]:
    """Retrieve a source file from a URL and encode its domains."""

    return sources.get_file_by_url(
        url,
        params=params,
        domain_to_idna_fn=domain_to_idna,
        **kwargs,
    )


def remove_dups_and_excl(
    merge_file,
    exclusion_regexes,
    output_file=None,
    settings: Optional[dict] = None,
):
    """Remove duplicate and excluded rules from the merge file."""

    settings = settings or get_defaults()
    return rules.remove_dups_and_excl(
        merge_file,
        exclusion_regexes,
        output_file=output_file,
        settings=settings,
        maybe_copy_example_file_fn=maybe_copy_example_file,
        matches_exclusions_fn=matches_exclusions,
        strip_rule_fn=strip_rule,
        normalize_rule_fn=normalize_rule,
        write_data_fn=write_data,
    )


def compress_file(input_file, target_ip: str, output_file) -> None:
    """Write compressed output from a normalized merge file."""

    return output.compress_file(
        input_file,
        target_ip,
        output_file,
        write_data_fn=write_data,
    )


def minimise_file(input_file, target_ip: str, output_file) -> None:
    """Write minimized output from a normalized merge file."""

    return output.minimise_file(
        input_file,
        target_ip,
        output_file,
        write_data_fn=write_data,
    )


def write_opening_header(
    final_file,
    *,
    basedir_path: Optional[str] = None,
    **header_params,
) -> None:
    """Write the generated file header and preamble."""

    return output.write_opening_header(
        final_file,
        write_data_fn=write_data,
        maybe_copy_example_file_fn=maybe_copy_example_file,
        basedir_path=basedir_path or BASEDIR_PATH,
        path_join_robust_fn=path_join_robust,
        **header_params,
    )


def update_readme_data(readme_file: str, **readme_updates) -> None:
    """Update the README JSON data file."""

    return readme.update_readme_data(
        readme_file,
        path_join_robust_fn=path_join_robust,
        **readme_updates,
    )


# ---------------------------------------------------------------------------
# Prompt the User
# ---------------------------------------------------------------------------

def prompt_for_update(freshen: bool, update_auto: bool) -> bool:
    """
    Prompt the user to update all blackhole files.

    Returns True if data sources should be updated.
    """

    blackhole_file = _pj(BASEDIR_PATH, "blackhole")

    if not os.path.isfile(blackhole_file):
        try:
            open(blackhole_file, "w+").close()
        except (IOError, OSError):
            print_failure(
                "ERROR: No 'blackhole' file in the folder. Try creating one manually."
            )

    if not freshen:
        return False

    prompt = "Do you want to update all data sources?"

    if update_auto or query_yes_no(prompt):
        return True
    elif not update_auto:
        print("OK, we'll stick with what we've got locally.")

    return False


def prompt_for_exclusions(skip_prompt: bool) -> bool:
    """
    Prompt the user to exclude any custom domains from being blocked.

    Returns whether we should proceed to prompt for exclusions.
    """

    prompt = (
        "Do you want to exclude any domains?\n"
        "For example, hulu.com video streaming must be able to access "
        "its tracking and ad servers in order to play video."
    )

    if not skip_prompt:
        if query_yes_no(prompt):
            return True
        else:
            print("OK, we'll only exclude domains in the whitelist.")

    return False


def prompt_for_flush_dns_cache(flush_cache: bool, prompt_flush: bool) -> None:
    """
    Prompt the user to flush the DNS cache.
    """

    if flush_cache:
        flush_dns_cache()
    elif prompt_flush:
        if query_yes_no("Attempt to flush the DNS cache?"):
            flush_dns_cache()


def prompt_for_move(final_file, **move_params) -> bool:
    """
    Prompt the user to move the newly created blackhole file to its designated location.

    Returns whether the final blackhole file was moved.
    """

    skip_static_blackhole = move_params["skipstaticblackhole"]

    if move_params["replace"] and not skip_static_blackhole:
        move_file = True
    elif move_params["auto"] or skip_static_blackhole:
        move_file = False
    else:
        prompt = "Do you want to replace your existing blackhole file with the newly generated file?"
        move_file = query_yes_no(prompt)

    if move_file:
        move_file = move_blackhole_file_into_place(final_file)

    return move_file


# End Prompt the User


# ---------------------------------------------------------------------------
# Exclusion prompts
# ---------------------------------------------------------------------------

def display_exclusion_options(
    common_exclusions: List[str],
    exclusion_pattern: str,
    exclusion_regexes: List[re.Pattern],
) -> List[re.Pattern]:
    """
    Display the exclusion options to the user.
    Returns the augmented list of exclusion regexes.
    """

    for exclusion_option in common_exclusions:
        prompt = "Do you want to exclude the domain " + exclusion_option + " ?"

        if query_yes_no(prompt):
            exclusion_regexes = exclude_domain(
                exclusion_option, exclusion_pattern, exclusion_regexes
            )
        else:
            continue

    if query_yes_no("Do you want to exclude any other domains?"):
        exclusion_regexes = gather_custom_exclusions(
            exclusion_pattern, exclusion_regexes
        )

    return exclusion_regexes


def gather_custom_exclusions(
    exclusion_pattern: str, exclusion_regexes: List[re.Pattern]
) -> List[re.Pattern]:
    """
    Gather custom exclusions from the user interactively.
    """

    while True:
        domain_prompt = "Enter the domain you want to exclude (e.g. facebook.com): "
        user_domain = input(domain_prompt)

        if is_valid_user_provided_domain_format(user_domain):
            exclusion_regexes = exclude_domain(
                user_domain, exclusion_pattern, exclusion_regexes
            )

        continue_prompt = "Do you have more domains you want to enter?"
        if not query_yes_no(continue_prompt):
            break

    return exclusion_regexes


# End Exclusion prompts


# ---------------------------------------------------------------------------
# System operations
# ---------------------------------------------------------------------------

def move_blackhole_file_into_place(final_file) -> bool:
    """
    Move the newly-created blackhole file into its correct location on the OS.
    """

    filename = os.path.abspath(final_file.name)

    try:
        if not Path(filename).exists():
            raise FileNotFoundError
    except Exception:
        print_failure(f"{filename} does not exist.")
        return False

    if platform.system() == "Windows":
        target_file = str(
            Path(os.getenv("SystemRoot")) / "system32" / "drivers" / "etc" / "blackhole"
        )
    else:
        target_file = "/etc/blackhole"

    if os.getenv("IN_CONTAINER"):
        print(f"Running in container, so we will replace the content of {target_file}.")
        try:
            with open(target_file, "w") as target_stream:
                with open(filename, "r") as source_stream:
                    source = source_stream.read()
                    target_stream.write(source)
            return True
        except Exception:
            print_failure(f"Replacing content of {target_file} failed.")
            return False
    elif (
        platform.system() == "Linux"
        or platform.system() == "Windows"
        or platform.system() == "Darwin"
    ):
        print(
            f"Replacing {target_file} requires root privileges. You might need to enter your password."
        )
        try:
            subprocess.run(SUDO + ["cp", filename, target_file], check=True)
            return True
        except subprocess.CalledProcessError:
            print_failure(f"Replacing {target_file} failed.")
            return False

    return False


def flush_dns_cache() -> None:
    """
    Flush the DNS cache.
    """

    print("Flushing the DNS cache to utilize new blackhole file...")
    print(
        "Flushing the DNS cache requires administrative privileges. You might need to enter your password."
    )

    dns_cache_found = False

    if platform.system() == "Darwin":
        if subprocess.call(SUDO + ["killall", "-HUP", "mDNSResponder"]):
            print_failure("Flushing the DNS cache failed.")
    elif os.name == "nt":
        print("Automatically flushing the DNS cache is not yet supported.")
        print(
            "Please copy and paste the command 'ipconfig /flushdns' in "
            "administrator command prompt after running this script."
        )
    else:
        nscd_prefixes = ["/etc", "/etc/rc.d"]

        for nscd_prefix in nscd_prefixes:
            nscd_cache = nscd_prefix + "/init.d/nscd"

            if os.path.isfile(nscd_cache):
                dns_cache_found = True

                if subprocess.call(SUDO + [nscd_cache, "restart"]):
                    print_failure(
                        "Flushing the DNS cache by restarting nscd failed"
                    )
                else:
                    print_success(
                        "Flushing the DNS cache by restarting nscd succeeded"
                    )

        centos_file = "/etc/init.d/network"

        if os.path.isfile(centos_file):
            if subprocess.call(SUDO + [centos_file, "restart"]):
                print_failure("Flushing the DNS cache by restarting network failed")
            else:
                print_success("Flushing the DNS cache by restarting network succeeded")

        system_prefixes = ["/usr", ""]
        service_types = ["NetworkManager", "wicd", "dnsmasq", "networking"]
        restarted_services = []

        for system_prefix in system_prefixes:
            systemctl = system_prefix + "/bin/systemctl"
            system_dir = system_prefix + "/lib/systemd/system"

            for service_type in service_types:
                service = service_type + ".service"
                if service in restarted_services:
                    continue

                service_file = path_join_robust(system_dir, service)

                if os.path.isfile(service_file):
                    if (
                        0
                        != subprocess.call(
                            [systemctl, "status", service],
                            stdout=subprocess.DEVNULL,
                        )
                    ):
                        continue
                    dns_cache_found = True

                    if subprocess.call(SUDO + [systemctl, "restart", service]):
                        print_failure(
                            f"Flushing the DNS cache by restarting {service} failed"
                        )
                    else:
                        print_success(
                            f"Flushing the DNS cache by restarting {service} succeeded"
                        )
                    restarted_services.append(service)

        dns_clean_file = "/etc/init.d/dns-clean"

        if os.path.isfile(dns_clean_file):
            dns_cache_found = True

            if subprocess.call(SUDO + [dns_clean_file, "start"]):
                print_failure("Flushing the DNS cache via dns-clean failed")
            else:
                print_success("Flushing the DNS cache via dns-clean succeeded")

        if not dns_cache_found:
            print_failure("Unable to determine DNS management tool.")


# ---------------------------------------------------------------------------
# User input helpers
# ---------------------------------------------------------------------------

def query_yes_no(question: str, default: str = "yes") -> bool:
    """
    Ask a yes/no question via input() and get answer from the user.
    """

    valid = {
        "yes": "yes",
        "y": "yes",
        "ye": "yes",
        "no": "no",
        "n": "no",
    }
    prompt_map = {
        None: " [y/n] ",
        "yes": " [Y/n] ",
        "no": " [y/N] ",
    }
    prompt = prompt_map.get(default, None)

    if not prompt:
        raise ValueError("invalid default answer: '%s'" % default)

    reply = None

    while not reply:
        sys.stdout.write(colorize(question, Colors.PROMPT) + prompt)

        choice = input().lower()
        reply = None

        if default and not choice:
            reply = default
        elif choice in valid:
            reply = valid[choice]
        else:
            print_failure(
                "Please respond with 'yes' or 'no' (or 'y' or 'n').\n"
            )

    return reply == "yes"


def is_valid_user_provided_domain_format(domain: str) -> bool:
    """
    Check whether a provided domain is valid.
    """

    if domain == "":
        print("You didn't enter a domain. Try again.")
        return False

    domain_regex = re.compile(r"www\d{0,3}[.]|https?")

    if domain_regex.match(domain):
        print(
            "The domain "
            + domain
            + " is not valid. Do not include "
            "www.domain.com or http(s)://domain.com. Try again."
        )
        return False
    else:
        return True


# Colors
class Colors(object):
    PROMPT = "\033[94m"
    SUCCESS = "\033[92m"
    FAIL = "\033[91m"
    ENDC = "\033[0m"


def supports_color() -> bool:
    """
    Check whether the running terminal or command prompt supports color.
    """

    sys_platform = sys.platform
    supported = sys_platform != "Pocket PC" and (
        sys_platform != "win32" or "ANSICON" in os.environ
    )

    atty_connected = hasattr(sys.stdout, "isatty") and sys.stdout.isatty()
    return supported and atty_connected


def colorize(text: str, color: str) -> str:
    """
    Wrap a string so that it displays in a particular color.
    """

    if not supports_color():
        return text

    return color + text + Colors.ENDC


def print_success(text: str) -> None:
    """
    Print a success message.
    """

    print(colorize(text, Colors.SUCCESS))


def print_failure(text: str) -> None:
    """
    Print a failure message.
    """

    print(colorize(text, Colors.FAIL))


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def add_generator_arguments(parser: argparse.ArgumentParser) -> argparse.ArgumentParser:
    parser.add_argument(
        "--auto",
        "-a",
        dest="auto",
        default=False,
        action="store_true",
        help="Run without prompting.",
    )
    parser.add_argument(
        "--backup",
        "-b",
        dest="backup",
        default=False,
        action="store_true",
        help="Backup the blackhole files before they are overridden.",
    )
    parser.add_argument(
        "--extensions",
        "-e",
        dest="extensions",
        default=[],
        nargs="*",
        help="Host extensions to include in the final blackhole file.",
    )
    parser.add_argument(
        "--nounifiedblackhole",
        dest="nounifiedblackhole",
        default=False,
        action="store_true",
        help="Do not include the unified blackhole file in the final blackhole file.",
    )
    parser.add_argument(
        "--ip",
        "-i",
        dest="targetip",
        default="0.0.0.0",
        help="Target IP address. Default is 0.0.0.0.",
    )
    parser.add_argument(
        "--keepdomaincomments",
        "-k",
        dest="keepdomaincomments",
        action="store_false",
        default=True,
        help="Do not keep domain line comments.",
    )
    parser.add_argument(
        "--noupdate",
        "-n",
        dest="noupdate",
        default=False,
        action="store_true",
        help="Don't update from host data sources.",
    )
    parser.add_argument(
        "--skipstaticblackhole",
        "-s",
        dest="skipstaticblackhole",
        default=False,
        action="store_true",
        help="Skip static localhost entries in the final blackhole file.",
    )
    parser.add_argument(
        "--nogendata",
        "-g",
        dest="nogendata",
        default=False,
        action="store_true",
        help="Skip generation of readmeData.json",
    )
    parser.add_argument(
        "--output",
        "-o",
        dest="outputsubfolder",
        default="",
        help="Output subfolder for generated blackhole file.",
    )
    parser.add_argument(
        "--replace",
        "-r",
        dest="replace",
        default=False,
        action="store_true",
        help="Replace your active blackhole file with this new blackhole file.",
    )
    parser.add_argument(
        "--flush-dns-cache",
        "-f",
        dest="flushdnscache",
        default=False,
        action="store_true",
        help="Attempt to flush DNS cache after replacing the blackhole file.",
    )
    parser.add_argument(
        "--compress",
        "-c",
        dest="compress",
        default=False,
        action="store_true",
        help="Compress the blackhole file ignoring non-necessary lines.",
    )
    parser.add_argument(
        "--minimise",
        "-m",
        dest="minimise",
        default=False,
        action="store_true",
        help="Minimise the blackhole file ignoring non-necessary lines.",
    )
    parser.add_argument(
        "--whitelist",
        "-w",
        dest="whitelistfile",
        default=_pj(BASEDIR_PATH, "whitelist"),
        help="Whitelist file to use while generating blackhole files.",
    )
    parser.add_argument(
        "--blacklist",
        "-x",
        dest="blacklistfile",
        default=_pj(BASEDIR_PATH, "blacklist"),
        help="Blacklist file to use while generating blackhole files.",
    )
    return parser


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Creates a unified blackhole "
        "file from blackhole stored in the data subfolders."
    )
    return add_generator_arguments(parser)


def generate_blackhole(
    settings: dict,
    *,
    exclusion_regexes: Optional[List[re.Pattern]] = None,
    sources_data: Optional[List[dict]] = None,
    update_readme: bool = True,
) -> dict:
    """
    Generate a blackhole file from explicit settings.

    This is the reusable, non-interactive generation core used by both the CLI
    entry point and the web backend. All paths and options are supplied through
    ``settings`` rather than ``sys.argv`` or module globals.
    """

    if exclusion_regexes is None:
        exclusion_regexes = list(settings.get("exclusionregexes", []))
    extensions = list(settings.get("extensions", []))
    source_data_filename = settings["sourcedatafilename"]
    no_unified_blackhole = settings["nounifiedblackhole"]

    if sources_data is None:
        sources_data = update_sources_data(
            list(settings.get("sourcesdata", [])),
            datapath=settings["datapath"],
            extensions=extensions,
            extensionspath=settings["extensionspath"],
            sourcedatafilename=source_data_filename,
            nounifiedblackhole=no_unified_blackhole,
        )

    merge_file = create_initial_file(
        nounifiedblackhole=no_unified_blackhole,
        settings=settings,
    )
    remove_old_blackhole_file(
        settings["outputpath"], "blackhole", settings["backup"]
    )
    if settings["compress"]:
        final_file = open(
            str(Path(settings["outputpath"]) / "blackhole"), "w+b"
        )
        compressed_file = tempfile.NamedTemporaryFile()
        remove_dups_and_excl(
            merge_file, exclusion_regexes, compressed_file, settings=settings
        )
        compress_file(compressed_file, settings["targetip"], final_file)
    elif settings["minimise"]:
        final_file = open(
            str(Path(settings["outputpath"]) / "blackhole"), "w+b"
        )
        minimised_file = tempfile.NamedTemporaryFile()
        remove_dups_and_excl(
            merge_file, exclusion_regexes, minimised_file, settings=settings
        )
        minimise_file(minimised_file, settings["targetip"], final_file)
    else:
        final_file = remove_dups_and_excl(
            merge_file, exclusion_regexes, settings=settings
        )

    number_of_rules = settings["numberofrules"]
    output_subfolder = settings["outputsubfolder"]
    skip_static_blackhole = settings["skipstaticblackhole"]

    write_opening_header(
        final_file,
        extensions=extensions,
        numberofrules=number_of_rules,
        outputsubfolder=output_subfolder,
        skipstaticblackhole=skip_static_blackhole,
        nounifiedblackhole=no_unified_blackhole,
        basedir_path=settings.get("basedirpath"),
    )
    final_file.close()

    if update_readme and not settings.get("nogendata", False):
        update_readme_data(
            settings["readmedatafilename"],
            extensions=extensions,
            numberofrules=number_of_rules,
            outputsubfolder=output_subfolder,
            sourcesdata=sources_data,
            nounifiedblackhole=no_unified_blackhole,
        )

    return {
        "path": path_join_robust(settings["outputpath"], "blackhole"),
        "file": final_file,
        "numberofrules": number_of_rules,
        "extensions": extensions,
        "sourcesdata": sources_data,
        "outputsubfolder": output_subfolder,
        "skipstaticblackhole": skip_static_blackhole,
        "nounifiedblackhole": no_unified_blackhole,
    }


def main(argv: Optional[List[str]] = None) -> None:
    parser = build_parser()

    options = vars(parser.parse_args(argv))

    options["outputpath"] = _pj(BASEDIR_PATH, options["outputsubfolder"])
    options["freshen"] = not options["noupdate"]

    settings = get_defaults()
    settings.update(options)

    data_path_str = settings["datapath"]
    extensions_path_str = settings["extensionspath"]

    settings["sources"] = list_dir_no_hidden(data_path_str)
    settings["extensionsources"] = list_dir_no_hidden(extensions_path_str)

    settings["extensions"] = [
        os.path.basename(item)
        for item in list_dir_no_hidden(extensions_path_str)
    ]
    settings["extensions"] = sorted(
        list(set(options["extensions"]).intersection(settings["extensions"]))
    )

    auto = settings["auto"]
    exclusion_regexes = settings["exclusionregexes"]
    source_data_filename = settings["sourcedatafilename"]
    no_unified_blackhole = settings["nounifiedblackhole"]

    update_sources = prompt_for_update(
        freshen=settings["freshen"], update_auto=auto
    )
    if update_sources:
        update_all_sources(source_data_filename, settings["hostfilename"])

    gather_exclusions = prompt_for_exclusions(skip_prompt=auto)

    if gather_exclusions:
        common_exclusions = settings["commonexclusions"]
        exclusion_pattern = settings["exclusionpattern"]
        exclusion_regexes = display_exclusion_options(
            common_exclusions=common_exclusions,
            exclusion_pattern=exclusion_pattern,
            exclusion_regexes=exclusion_regexes,
        )

    extensions = settings["extensions"]
    sources_data = update_sources_data(
        settings["sourcesdata"],
        datapath=data_path_str,
        extensions=extensions,
        extensionspath=extensions_path_str,
        sourcedatafilename=source_data_filename,
        nounifiedblackhole=no_unified_blackhole,
    )

    generation = generate_blackhole(
        settings,
        exclusion_regexes=exclusion_regexes,
        sources_data=sources_data,
    )
    number_of_rules = generation["numberofrules"]
    output_subfolder = generation["outputsubfolder"]
    skip_static_blackhole = generation["skipstaticblackhole"]
    final_file = generation["file"]

    print_success(
        "Success! The blackhole file has been saved in folder "
        + output_subfolder
        + "\nIt contains "
        + "{:,}".format(number_of_rules)
        + " unique entries."
    )

    move_file = prompt_for_move(
        final_file,
        auto=auto,
        replace=settings["replace"],
        skipstaticblackhole=skip_static_blackhole,
    )

    if move_file:
        prompt_for_flush_dns_cache(
            flush_cache=settings["flushdnscache"], prompt_flush=not auto
        )


if __name__ == "__main__":
    main()
