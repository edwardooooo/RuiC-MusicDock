from musicdock.api import create_app
from musicdock.library import Library
from musicdock.models import Track
from fastapi.testclient import TestClient


def sample_track():
    return Track(
        source="netease",
        source_id="123",
        title="收藏测试",
        artists=["歌手"],
        album="专辑",
        duration=200,
        cover_url="https://example.invalid/a.jpg",
        qualities=["flac", "320k"],
        extra={"url": "https://example.invalid/song.flac", "ext": "flac"},
    )


def test_library_favorites_persist_extra(tmp_path):
    db_path = tmp_path / "lib.db"
    library = Library(db_path)
    result = library.add_favorites([sample_track()])
    assert result["added"] == 1
    again = library.add_favorites([sample_track()])
    assert again["existing"] == 1
    items = library.favorites()
    assert items[0]["uid"] == "netease:123"
    assert "extra" not in items[0]
    assert "favorited_at" in items[0]
    reopened = Library(db_path)
    saved = reopened.favorite_track("netease:123")
    assert saved is not None and saved.extra["url"].endswith(".flac")
    assert reopened.remove_favorite("netease:123")["removed"] == 1
    assert reopened.favorite_track("netease:123") is None


def test_favorites_api_and_cache_expiry():
    app = create_app()
    with TestClient(app) as client:
        track = sample_track()
        app.state.search.remember([track])
        added = client.post("/api/favorites", json={"uid": track.uid})
        assert added.status_code == 200 and added.json()["added"] == 1
        # 搜索缓存过期后，收藏夹里的曲目仍可读取详情。
        app.state.search._tracks.clear()
        detail = client.get(f"/api/track/{track.uid}")
        assert detail.status_code == 200
        assert detail.json()["track"]["title"] == "收藏测试"
        listing = client.get("/api/favorites").json()
        assert listing["count"] == 1
        removed = client.delete(f"/api/favorites/{track.uid}")
        assert removed.status_code == 200 and removed.json()["removed"] == 1
        assert client.post("/api/favorites", json={"uid": "netease:missing"}).status_code == 400
        # 批量收藏：有效 uid 成功，缺失的 uid 列进 missing。
        app.state.search.remember([sample_track()])
        batch = client.post("/api/favorites", json={"uids": [track.uid, "netease:missing"]})
        assert batch.status_code == 200
        assert batch.json()["added"] == 1
        assert batch.json()["missing"] == ["netease:missing"]
        client.delete(f"/api/favorites/{track.uid}")
        assert client.get("/api/favorites").json()["count"] == 0
