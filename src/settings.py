"""Default settings and configuration helpers for the blackhole generator."""

from .paths import pj


def get_defaults(basedir: str) -> dict:
    """
    Helper method for getting the default settings.

    Returns
    -------
    default_settings : dict
        A dictionary of the default settings when updating host information.
    """

    return {
        "numberofrules": 0,
        "datapath": pj(basedir, "data"),
        "freshen": True,
        "replace": False,
        "backup": False,
        "skipstaticblackhole": False,
        "keepdomaincomments": True,
        "extensionspath": pj(basedir, "extensions"),
        "extensions": [],
        "nounifiedblackhole": False,
        "compress": False,
        "minimise": False,
        "outputsubfolder": "",
        "hostfilename": "blackhole",
        "targetip": "0.0.0.0",
        "sourcedatafilename": "update.json",
        "sourcesdata": [],
        "readmefilename": "readme.md",
        "readmetemplate": pj(basedir, "readme_template.md"),
        "readmedata": {},
        "readmedatafilename": pj(basedir, "readmeData.json"),
        "exclusionpattern": r"([a-zA-Z\d-]+\.){0,}",
        "exclusionregexes": [],
        "exclusions": [],
        "commonexclusions": ["hulu.com"],
        "blacklistfile": pj(basedir, "blacklist"),
        "whitelistfile": pj(basedir, "whitelist"),
    }
