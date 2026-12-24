import contextlib
import io
import json
import re
import sys
import tempfile
from pathlib import Path
from unittest import mock

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import load_settings
from src import update as update_module

REPO_ROOT = Path(__file__).resolve().parents[3]
GOLDEN_PATH = REPO_ROOT / "tests" / "fixtures" / "legacy_golden.json"

PARITY_CASES = [
    ("default", {}),
    ("static_linux", {}),
    (
        "extensions",
        {"extensions": ["social", "gambling"]},
    ),
    (
        "custom_ip",
        {"target_ip": "127.0.0.1", "extensions": ["social"]},
    ),
    ("skip_static_blackhole", {"skip_static_blackhole": True}),
    ("compress", {"compress": True, "extensions": ["social"]}),
    ("minimise", {"minimise": True, "extensions": ["social"]}),
    (
        "extensions_nounified",
        {
            "extensions": ["social", "gambling"],
            "nounifiedblackhole": True,
        },
    ),
    (
        "keepdomaincomments",
        {"extensions": ["social"], "keepdomaincomments": False},
    ),
]


def _normalize_date(output_bytes: bytes) -> bytes:
    return re.sub(rb"# Date: .*?\n", b"# Date: <normalized>\n", output_bytes)


def _normalize_api_output(output_bytes: bytes) -> bytes:
    normalized = _normalize_date(output_bytes)
    return normalized.replace(
        b"https://raw.githubusercontent.com/khulnasoft/blackhole/master/blackhole",
        b"https://raw.githubusercontent.com/khulnasoft/blackhole/master/out/blackhole",
    )


def _run_cli(repo_root: Path, args, platform_name, hostname):
    argv = [
        "updateBlackholeFile.py",
        "--auto",
        "--noupdate",
        "--output",
        "out",
    ] + list(args)
    with mock.patch.object(update_module, "BASEDIR_PATH", str(repo_root)), \
            mock.patch.object(sys, "argv", argv), \
            mock.patch(
                "src.output.platform.system", return_value=platform_name
            ), \
            mock.patch(
                "src.output.socket.gethostname",
                return_value=hostname or "unused",
            ), \
            mock.patch(
                "src.output.time.strftime",
                return_value="01 January 2026 00:00:00 (UTC)",
            ), \
            mock.patch.object(update_module, "print_success"):
        with contextlib.redirect_stdout(io.StringIO()):
            update_module.main()
    return (repo_root / "out" / "blackhole").read_bytes()


def _run_api(repo_root: Path, payload, platform_name, hostname):
    settings = load_settings(
        repo_root=repo_root,
        rate_limit_requests=1000,
        generation_cache_entries=0,
    )
    app = create_app(settings)
    with mock.patch(
        "src.output.platform.system", return_value=platform_name
    ), \
            mock.patch(
                "src.output.socket.gethostname",
                return_value=hostname or "unused",
            ), \
            mock.patch(
                "src.output.time.strftime",
                return_value="01 January 2026 00:00:00 (UTC)",
            ):
        with TestClient(app) as client:
            response = client.post(
                "/api/generate?download=true",
                json=payload,
            )
    assert response.status_code == 200, response.text
    return response.content


@pytest.mark.parametrize("case_name,payload", PARITY_CASES)
def test_api_generation_matches_cli_and_golden_output(
    case_name,
    payload,
    write_repo,
    tmp_path,
):
    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))[case_name]
    with tempfile.TemporaryDirectory(prefix="blackhole-parity-") as temp_dir:
        base = Path(temp_dir)
        cli_root = write_repo(base / "cli")
        api_root = write_repo(base / "api")

        cli_output = _normalize_date(
            _run_cli(
                cli_root,
                golden["args"],
                golden["platform"],
                golden["hostname"],
            )
        )
        api_output = _normalize_api_output(
            _run_api(
                api_root,
                payload,
                golden["platform"],
                golden["hostname"],
            )
        )
    expected = golden["output"].encode("utf-8")

    assert cli_output == expected
    assert api_output == expected
