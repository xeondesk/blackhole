def test_health(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["repo_ready"] is True
    assert payload["version"]


def test_sources_catalog_and_detail(client):
    response = client.get("/api/sources")

    assert response.status_code == 200
    payload = response.json()
    source_ids = [source["id"] for source in payload["sources"]]
    assert "data/one" in source_ids
    assert "data/two" in source_ids
    assert "extensions/social" in source_ids
    assert "extensions/porn/extra" in source_ids

    by_id = {source["id"]: source for source in payload["sources"]}
    one = by_id["data/one"]
    assert one["kind"] == "base"
    assert one["extension"] is None
    assert one["name"] == "Source One"
    assert one["license"] == "MIT"
    assert one["last_updated"].endswith("Z")
    assert one["paused"] is False

    extensions = {item["id"]: item for item in payload["extensions"]}
    assert set(extensions) == {"fakenews", "gambling", "porn", "social"}
    assert extensions["porn"]["name"] == "Porn Extension"
    assert "extensions/porn/extra" in extensions["porn"]["source_ids"]

    detail = client.get("/api/sources/extensions/porn/extra")
    assert detail.status_code == 200
    assert detail.json()["name"] == "Porn Extra"
    assert detail.json()["extension"] == "porn"

    missing = client.get("/api/sources/data/missing")
    assert missing.status_code == 404


def test_variants_list_detail_and_downloads(client):
    response = client.get("/api/variants")

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 3
    variants = {item["id"]: item for item in payload["variants"]}
    assert set(variants) == {"base", "social", "social-only"}

    base = variants["base"]
    assert base["extensions"] == []
    assert base["no_unified_blackhole"] is False
    assert base["entries"] == 5
    assert base["location"] == ""
    assert base["has_readme"] is True
    assert base["download_url"] == "/api/variants/base/blackhole"
    assert len(base["sources"]) == 2
    assert base["sources"][0]["name"] == "Source One"

    social_only = variants["social-only"]
    assert social_only["extensions"] == ["social"]
    assert social_only["no_unified_blackhole"] is True
    assert social_only["has_readme"] is False

    detail = client.get("/api/variants/social")
    assert detail.status_code == 200
    assert detail.json()["entries"] == 7

    download = client.get("/api/variants/base/blackhole")
    assert download.status_code == 200
    assert download.content == b"0.0.0.0 pregenerated.example.com\n"
    assert download.headers["content-type"].startswith("text/plain")
    assert "attachment" in download.headers["content-disposition"]
    assert "max-age=300" in download.headers["cache-control"]

    readme = client.get("/api/variants/social/readme")
    assert readme.status_code == 200
    assert readme.content == b"# Social readme\n"
    assert readme.headers["content-type"].startswith("text/markdown")

    assert client.get("/api/variants/social-only/readme").status_code == 404
    assert client.get("/api/variants/missing").status_code == 404
    assert client.get("/api/variants/missing/blackhole").status_code == 404
    assert client.get("/api/variants/..%2FreadmeData.json").status_code == 404


def test_stats_dashboard_data(client):
    response = client.get("/api/stats")

    assert response.status_code == 200
    payload = response.json()
    summary = payload["summary"]
    assert summary["variants"] == 3
    assert summary["extensions"] == 4
    assert summary["base_sources"] == 2
    assert summary["extension_sources"] == 5
    assert summary["base_entries"] == 5
    assert summary["largest_variant_id"] == "social"
    assert summary["largest_variant_entries"] == 7
    assert summary["generated_at"].endswith("Z")

    variants = {item["id"]: item for item in payload["variants"]}
    assert variants["social"]["entries"] == 7
    assert variants["base"]["size_bytes"] > 0

    assert payload["history"] == [
        {"date": "2023-07-09", "entries": 189010},
        {"date": "2024-04-25", "entries": 126372},
    ]
