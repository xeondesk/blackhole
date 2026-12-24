from app.services.checker import normalize_query_domain


def test_normalize_query_domain_variants():
    assert normalize_query_domain("ADS.Example.COM.") == (
        "ads.example.com",
        None,
    )
    assert normalize_query_domain("https://Ads.Example.com/path?x=1") == (
        "ads.example.com",
        None,
    )
    assert normalize_query_domain("ads.example.com:8080") == (
        "ads.example.com",
        None,
    )
    assert normalize_query_domain("ads.example.com/path") == (
        "ads.example.com",
        None,
    )

    invalid_values = [
        "",
        "   ",
        "not a domain",
        "localhost",
        "127.0.0.1",
        "*.example.com",
        "http://",
        "example.com:bad",
        "a" * 64 + ".example.com",
    ]
    for value in invalid_values:
        domain, error = normalize_query_domain(value)
        assert domain is None
        assert error


def test_check_base_and_extensions(client):
    response = client.post(
        "/api/check",
        json={
            "domains": [
                "https://ALPHA.example.com/path",
                "social.example.com",
                "porn-nested.example.com",
                "not a domain",
                "",
            ],
            "extensions": ["social"],
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["selected_extensions"] == ["social"]
    assert payload["variant"] == "social"
    assert payload["total_checked"] == 5
    assert payload["total_blocked"] == 2

    results = payload["results"]
    alpha = results[0]
    assert alpha["valid"] is True
    assert alpha["domain"] == "alpha.example.com"
    assert alpha["blocked"] is True
    assert alpha["blocked_by"] == ["base"]
    assert [match["source_id"] for match in alpha["matches"]] == [
        "data/one",
        "data/two",
    ]
    assert [match["name"] for match in alpha["matches"]] == [
        "Source One",
        "Source Two",
    ]

    social = results[1]
    assert social["blocked"] is True
    assert social["blocked_by"] == ["social"]
    assert social["matches"] == [
        {
            "source_id": "extensions/social",
            "name": "Social Extension",
            "kind": "extension",
            "extension": "social",
        }
    ]

    porn = results[2]
    assert porn["valid"] is True
    assert porn["blocked"] is False
    assert porn["matches"] == []

    assert results[3]["valid"] is False
    assert results[3]["error"] == "Invalid domain"
    assert results[4]["valid"] is False
    assert results[4]["error"] == "Domain is empty"


def test_check_multiple_extensions_and_variant_name(client):
    response = client.post(
        "/api/check",
        json={
            "domains": [
                "gambling.example.com",
                "social.example.com",
                "alpha.example.com",
                "porn-top.example.com",
            ],
            "extensions": ["social", "gambling"],
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["selected_extensions"] == ["gambling", "social"]
    assert payload["variant"] == "gambling-social"
    assert payload["total_blocked"] == 3
    results = {item["domain"]: item for item in payload["results"]}
    assert results["gambling.example.com"]["blocked_by"] == ["gambling"]
    assert results["social.example.com"]["blocked_by"] == ["social"]
    assert results["alpha.example.com"]["blocked_by"] == ["base"]
    assert results["porn-top.example.com"]["blocked"] is False


def test_check_porn_nested_source(client):
    response = client.post(
        "/api/check",
        json={
            "domains": ["porn-nested.example.com", "porn-top.example.com"],
            "extensions": ["porn"],
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["variant"] == "porn"
    assert payload["total_blocked"] == 2
    nested = payload["results"][0]
    assert nested["blocked_by"] == ["porn"]
    assert nested["matches"][0]["source_id"] == "extensions/porn/extra"
    assert nested["matches"][0]["name"] == "Porn Extra"


def test_check_unknown_extension_rejected(client):
    response = client.post(
        "/api/check",
        json={"domains": ["example.com"], "extensions": ["../social"]},
    )
    assert response.status_code == 422

    response = client.post(
        "/api/check",
        json={"domains": ["example.com"], "extensions": ["unknown"]},
    )
    assert response.status_code == 422
    assert "Unknown extensions" in response.json()["detail"]


def test_check_domain_limit_and_request_validation(client, tmp_path, write_repo):
    from fastapi.testclient import TestClient

    from app.main import create_app
    from app.settings import load_settings

    root = write_repo(tmp_path / "limited")
    settings = load_settings(
        repo_root=root,
        rate_limit_requests=1000,
        max_domains_per_check=2,
    )
    with TestClient(create_app(settings)) as limited_client:
        rejected = limited_client.post(
            "/api/check",
            json={"domains": ["a.com", "b.com", "c.com"]},
        )
        assert rejected.status_code == 422
        assert "At most 2 domains" in rejected.json()["detail"]

    empty = client.post("/api/check", json={"domains": []})
    assert empty.status_code == 422

    too_many = client.post(
        "/api/check",
        json={"domains": ["a.com"] * 1001},
    )
    assert too_many.status_code == 422

    too_long = client.post(
        "/api/check",
        json={"domains": ["a" * 600]},
    )
    assert too_long.status_code == 422


def test_checker_ignores_changing_static_metadata(client, repo_root):
    first = client.post(
        "/api/check",
        json={"domains": ["alpha.example.com"]},
    )
    assert first.status_code == 200
    assert first.json()["results"][0]["blocked"] is True

    update_path = repo_root / "data" / "one" / "update.json"
    update_path.write_text(
        '{"name": "Renamed Source", "description": "updated"}',
        encoding="utf-8",
    )

    second = client.post(
        "/api/check",
        json={"domains": ["alpha.example.com"]},
    )
    assert second.status_code == 200
    names = [
        match["name"] for match in second.json()["results"][0]["matches"]
    ]
    assert names == ["Renamed Source", "Source Two"]
