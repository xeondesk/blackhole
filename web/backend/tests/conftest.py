import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import load_settings


def _write(root: Path, relative_path: str, content: str) -> None:
    path = root / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)


def _metadata(
    name: str,
    description: str,
    url: str,
    frequency: str = "occasionally",
) -> str:
    return json.dumps(
        {
            "name": name,
            "description": description,
            "homeurl": url,
            "frequency": frequency,
            "issues": url + "/issues",
            "url": url + "/hosts",
            "license": "MIT",
        }
    )


def write_fixture_repo(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)

    _write(root, "blackhole", "0.0.0.0 pregenerated.example.com\n")
    _write(root, "readme.md", "# Base readme\n")
    _write(
        root,
        "readme_template.md",
        "# @GEN_DATE@\n@EXTENSIONS@\n@EXTENSIONS_HEADER@\n"
        "@NUM_ENTRIES@\n@SUBFOLDER@\n@TOCROWS@\n@SOURCEROWS@\n"
        "@SIZEHISTORY@\n",
    )

    _write(
        root,
        "data/one/update.json",
        _metadata("Source One", "First test source", "https://one.example", "frequently"),
    )
    _write(
        root,
        "data/two/update.json",
        _metadata(
            "Source Two",
            "Second test source",
            "https://two.example",
            "occasionally",
        ),
    )
    _write(
        root,
        "data/one/blackhole",
        "\n".join(
            [
                "# Header comment",
                "0.0.0.0 duplicate.example.com",
                "0.0.0.0 duplicate.example.com",
                "127.0.0.1 tracker.example.com # tracking comment",
                "0.0.0.0 whitelisted.example.com # excluded via whitelist",
                "0.0.0.0 alpha.example.com",
                "::1 ipv6.example.com",
                "user@email.example.com",
                "0.0.0.0 beta.example.com # beta comment",
                "",
            ]
        ),
    )
    _write(
        root,
        "data/two/blackhole",
        "\n".join(
            [
                "# Source two",
                "0.0.0.0 alpha.example.com",
                "0.0.0.0 gamma.example.com",
                "0.0.0.0 blacklisted.example.com",
                "",
            ]
        ),
    )

    _write(
        root,
        "extensions/fakenews/update.json",
        _metadata(
            "Fake News",
            "Fake news outlets",
            "https://fakenews.example",
        ),
    )
    _write(
        root,
        "extensions/fakenews/blackhole",
        "0.0.0.0 fakenews.example.com\n",
    )
    _write(
        root,
        "extensions/gambling/update.json",
        _metadata(
            "Gambling Extension",
            "Gambling test source",
            "https://gambling.example",
        ),
    )
    _write(
        root,
        "extensions/gambling/blackhole",
        "0.0.0.0 gambling.example.com\n",
    )
    _write(
        root,
        "extensions/social/update.json",
        _metadata(
            "Social Extension",
            "Social test source",
            "https://social.example",
        ),
    )
    _write(
        root,
        "extensions/social/blackhole",
        "\n".join(
            [
                "0.0.0.0 social.example.com",
                "0.0.0.0 social2.example.com # social comment",
                "127.0.0.1 socialtracker.example.com",
                "",
            ]
        ),
    )
    _write(
        root,
        "extensions/porn/update.json",
        _metadata("Porn Extension", "Porn top source", "https://porn.example"),
    )
    _write(
        root,
        "extensions/porn/blackhole",
        "0.0.0.0 porn-top.example.com\n",
    )
    _write(
        root,
        "extensions/porn/extra/update.json",
        _metadata(
            "Porn Extra",
            "Nested porn source",
            "https://porn-extra.example",
        ),
    )
    _write(
        root,
        "extensions/porn/extra/blackhole",
        "0.0.0.0 porn-nested.example.com\n",
    )

    _write(
        root,
        "blacklist",
        "# custom blacklist\n0.0.0.0 custom.example.com # from blacklist\n",
    )
    _write(
        root,
        "whitelist",
        "# exclude whitelisted\nwhitelisted.example.com\n",
    )
    _write(
        root,
        "myblackhole",
        "# custom preamble\n0.0.0.0 preamble.example.com\n",
    )

    base_sources = [
        json.loads((root / "data/one/update.json").read_text(encoding="utf-8")),
        json.loads((root / "data/two/update.json").read_text(encoding="utf-8")),
    ]
    social_source = json.loads(
        (root / "extensions/social/update.json").read_text(encoding="utf-8")
    )
    _write(
        root,
        "readmeData.json",
        json.dumps(
            {
                "base": {
                    "location": "",
                    "no_unified_blackhole": False,
                    "entries": 5,
                    "sourcesdata": base_sources,
                },
                "social": {
                    "location": "alternates/social/",
                    "no_unified_blackhole": False,
                    "entries": 7,
                    "sourcesdata": [social_source],
                },
                "social-only": {
                    "location": "alternates/social-only/",
                    "no_unified_blackhole": True,
                    "entries": 3,
                    "sourcesdata": [social_source],
                },
            }
        ),
    )

    _write(
        root,
        "alternates/social/blackhole",
        "0.0.0.0 social-pregenerated.example.com\n",
    )
    _write(root, "alternates/social/readme.md", "# Social readme\n")
    _write(
        root,
        "alternates/social-only/blackhole",
        "0.0.0.0 social-only.example.com\n",
    )

    _write(
        root,
        "tools/stats/stats.out",
        "n \n2023-07-09,189010\n2024-04-25,126372\nbad\n"
        "2024-04-26,\n",
    )
    return root


@pytest.fixture
def write_repo():
    return write_fixture_repo


@pytest.fixture
def repo_root(tmp_path):
    return write_fixture_repo(tmp_path)


@pytest.fixture
def settings(repo_root):
    return load_settings(
        repo_root=repo_root,
        rate_limit_requests=10000,
        preview_chars=1100,
    )


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client
