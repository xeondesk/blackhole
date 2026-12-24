import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

import app.services.generator as generator_module
from app.main import create_app
from app.settings import load_settings


def _snapshot_tree(root: Path):
    snapshot = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            snapshot[path.relative_to(root).as_posix()] = path.read_bytes()
    return snapshot


def test_generate_json_preview_and_token_download(client, app):
    response = client.post("/api/generate", json={})

    assert response.status_code == 200
    payload = response.json()
    assert payload["filename"] == "blackhole"
    assert payload["content_type"] == "text/plain; charset=utf-8"
    assert payload["rule_count"] == 7
    assert payload["warnings"] == []
    assert payload["extensions"] == []
    assert payload["expires_in_seconds"] == 600
    assert payload["download_url"].startswith("/api/generate/")
    assert payload["download_url"].endswith("/download")
    assert payload["preview"].startswith("# Title: khulnasoft/blackhole\n")
    assert "0.0.0.0 alpha.example.com" in payload["preview"]
    assert payload["preview_truncated"] is True
    assert len(payload["preview"]) == 1100

    download = client.get(payload["download_url"])
    assert download.status_code == 200
    assert len(download.content) == payload["size_bytes"]
    assert b"0.0.0.0 alpha.example.com" in download.content
    assert b"0.0.0.0 custom.example.com" in download.content
    assert b"whitelisted.example.com" not in download.content
    assert download.headers["content-disposition"] == (
        'attachment; filename="blackhole"'
    )
    assert download.headers["cache-control"] == "no-store"
    assert download.headers["x-blackhole-rule-count"] == "7"
    assert len(app.state.generator.downloads._entries) == 1

    assert client.get("/api/generate/not-a-token/download").status_code == 404


def test_generate_direct_download_does_not_store_token(client, app):
    response = client.post(
        "/api/generate?download=true",
        json={"extensions": ["social"]},
    )

    assert response.status_code == 200
    assert b"# Extensions added to this file: social" in response.content
    assert b"0.0.0.0 social.example.com" in response.content
    assert response.headers["content-disposition"] == (
        'attachment; filename="blackhole"'
    )
    assert response.headers["cache-control"] == "no-store"
    assert "x-blackhole-rule-count" in response.headers
    assert len(app.state.generator.downloads._entries) == 0


def test_generate_cli_option_equivalents(client):
    response = client.post(
        "/api/generate",
        json={
            "target_ip": "127.0.0.1",
            "extensions": ["social", "gambling"],
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["extensions"] == ["gambling", "social"]
    assert payload["rule_count"] == 11
    body = client.get(payload["download_url"]).content.decode("utf-8")
    assert "127.0.0.1 social.example.com" in body
    assert "# Extensions added to this file: gambling, social" in body

    skip_static = client.post(
        "/api/generate?download=true",
        json={"skip_static_blackhole": True},
    )
    assert skip_static.status_code == 200
    assert b"127.0.0.1 localhost" not in skip_static.content

    compressed = client.post(
        "/api/generate?download=true",
        json={"compress": True, "extensions": ["social"]},
    )
    assert compressed.status_code == 200
    assert b"social.example.com" in compressed.content
    assert b"# Header comment" not in compressed.content

    minimised = client.post(
        "/api/generate?download=true",
        json={"minimise": True, "extensions": ["social"]},
    )
    assert minimised.status_code == 200
    assert b"0.0.0.0 alpha.example.com\n" in minimised.content
    assert b"# Header comment" not in minimised.content

    without_comments = client.post(
        "/api/generate?download=true",
        json={"keepdomaincomments": False, "extensions": ["social"]},
    )
    assert without_comments.status_code == 200
    assert b"# tracking comment" not in without_comments.content
    assert b"# social comment" not in without_comments.content

    with_comments = client.post(
        "/api/generate?download=true",
        json={"extensions": ["social"]},
    )
    assert b"# social comment" in with_comments.content

    nounified = client.post(
        "/api/generate",
        json={"nounifiedblackhole": True, "extensions": ["social"]},
    )
    nounified_payload = nounified.json()
    assert "The unified blackhole file was not used" in (
        client.get(nounified_payload["download_url"]).content.decode("utf-8")
    )
    assert "0.0.0.0 alpha.example.com" not in (
        client.get(nounified_payload["download_url"]).content.decode("utf-8")
    )


def test_generate_warnings(client):
    response = client.post(
        "/api/generate",
        json={"nounifiedblackhole": True},
    )

    assert response.status_code == 200
    payload = response.json()
    assert any(
        "No unified blackhole or extensions" in warning
        for warning in payload["warnings"]
    )


def test_generate_validation_errors(client):
    bad_ip = client.post("/api/generate", json={"target_ip": "999.1.1.1"})
    assert bad_ip.status_code == 422

    newline_ip = client.post(
        "/api/generate",
        json={"target_ip": "0.0.0.0\n0.0.0.1"},
    )
    assert newline_ip.status_code == 422

    unknown_extension = client.post(
        "/api/generate",
        json={"extensions": ["unknown"]},
    )
    assert unknown_extension.status_code == 422
    assert "Unknown extensions" in unknown_extension.json()["detail"]

    traversal_extension = client.post(
        "/api/generate",
        json={"extensions": ["../social"]},
    )
    assert traversal_extension.status_code == 422

    conflicting = client.post(
        "/api/generate",
        json={"compress": True, "minimise": True},
    )
    assert conflicting.status_code == 422
    assert "cannot both be true" in conflicting.json()["detail"]

    too_many_extensions = client.post(
        "/api/generate",
        json={"extensions": ["social"] * 33},
    )
    assert too_many_extensions.status_code == 422


def test_generate_rejects_oversized_body(client):
    body = (
        b'{"target_ip":"0.0.0.0","extensions":[],"pad":"'
        + b"x" * 70000
        + b'"}'
    )
    response = client.post(
        "/api/generate",
        content=body,
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413
    assert response.json()["detail"] == "Request body is too large"


def test_generated_download_expires(client, tmp_path, write_repo):
    root = write_repo(tmp_path / "expiring")
    settings = load_settings(
        repo_root=root,
        rate_limit_requests=1000,
        download_ttl_seconds=-1,
    )
    with TestClient(create_app(settings)) as expiring_client:
        response = expiring_client.post("/api/generate", json={})
        assert response.status_code == 200
        payload = response.json()
        assert payload["expires_in_seconds"] == -1
        download = expiring_client.get(payload["download_url"])
        assert download.status_code == 404


def test_generation_uses_temp_workspace_cleans_up_and_does_not_mutate_repo(
    tmp_path,
    write_repo,
    monkeypatch,
):
    root = write_repo(tmp_path / "isolated")
    before = _snapshot_tree(root)
    created = []
    real_temporary_directory = tempfile.TemporaryDirectory

    def tracking_temporary_directory(*args, **kwargs):
        manager = real_temporary_directory(*args, **kwargs)
        created.append(manager.name)
        return manager

    monkeypatch.setattr(
        generator_module.tempfile,
        "TemporaryDirectory",
        tracking_temporary_directory,
    )

    import requests

    def fail_network(*args, **kwargs):
        raise AssertionError("network access is not allowed")

    monkeypatch.setattr(requests, "get", fail_network)
    settings = load_settings(
        repo_root=root,
        rate_limit_requests=1000,
        generation_cache_entries=0,
    )
    with TestClient(create_app(settings)) as isolated_client:
        response = isolated_client.post(
            "/api/generate",
            json={"extensions": ["social"]},
        )
        assert response.status_code == 200
        payload = response.json()
        assert "0.0.0.0 social.example.com" in payload["preview"]

    assert created
    for path in created:
        assert not Path(path).exists()
    assert _snapshot_tree(root) == before


def test_generation_cache_reuses_output_and_invalidates_on_change(
    tmp_path,
    write_repo,
    monkeypatch,
):
    root = write_repo(tmp_path / "cache")
    created = []
    real_temporary_directory = tempfile.TemporaryDirectory

    def tracking_temporary_directory(*args, **kwargs):
        manager = real_temporary_directory(*args, **kwargs)
        created.append(manager.name)
        return manager

    monkeypatch.setattr(
        generator_module.tempfile,
        "TemporaryDirectory",
        tracking_temporary_directory,
    )
    settings = load_settings(
        repo_root=root,
        rate_limit_requests=1000,
        generation_cache_entries=2,
    )
    with TestClient(create_app(settings)) as cache_client:
        first = cache_client.post(
            "/api/generate",
            json={"extensions": ["social"]},
        )
        second = cache_client.post(
            "/api/generate",
            json={"extensions": ["social"]},
        )
        assert first.status_code == 200
        assert second.status_code == 200
        assert first.json()["rule_count"] == second.json()["rule_count"]
        assert first.json()["download_url"] != second.json()["download_url"]
        assert len(created) == 1

        with (root / "data" / "one" / "blackhole").open(
            "a", encoding="utf-8"
        ) as handle:
            handle.write("0.0.0.0 cache-new.example.com\n")

        third = cache_client.post(
            "/api/generate",
            json={"extensions": ["social"]},
        )
        assert third.status_code == 200
        assert third.json()["rule_count"] == first.json()["rule_count"] + 1
        assert len(created) == 2
        body = cache_client.get(third.json()["download_url"]).content
        assert b"0.0.0.0 cache-new.example.com" in body
