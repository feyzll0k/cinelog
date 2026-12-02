"""
CineLog — SRS v1.0 Uçtan Uca Denetim & Otomatik Test Paketi

İzole bir PostgreSQL test veritabanı (`cinelog_e2e_test`) üzerinde Flask
`test_client()` ile tüm modüllerin pozitif, negatif ve güvenlik senaryolarını
çalıştırır; test sonunda geçici veritabanını tamamen siler (`cinelog_db` kirlenmez).

Çalıştırma:
    .venv/bin/python3 -m pytest -v tests/test_cinelog_e2e.py
"""
import inspect
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import pytest
import requests

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv

load_dotenv(PROJECT_ROOT / ".env")

TEST_DB_NAME = "cinelog_e2e_test"


def _admin_connect(dbname: str):
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        dbname=dbname,
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
    )


@pytest.fixture(scope="session", autouse=True)
def isolated_test_database():
    """Geçici test veritabanı oluşturur, schema.sql'i yükler, bitince DROP eder."""
    import backend.db as db_mod

    orig_db_name = os.environ.get("DB_NAME")

    # Varsa önceki havuzu kapat
    if db_mod._connection_pool is not None:
        db_mod._connection_pool.closeall()
        db_mod._connection_pool = None

    # Geçici test DB'sini sıfırdan oluştur
    conn = _admin_connect("postgres")
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cur = conn.cursor()
    cur.execute(
        """
        SELECT pg_terminate_backend(pid)
        FROM pg_stat_activity
        WHERE datname = %s AND pid <> pg_backend_pid()
        """,
        (TEST_DB_NAME,),
    )
    cur.execute(f"DROP DATABASE IF EXISTS {TEST_DB_NAME}")
    cur.execute(f"CREATE DATABASE {TEST_DB_NAME}")
    cur.close()
    conn.close()

    # Şemayı test DB'sine uygula
    schema_sql = (PROJECT_ROOT / "database" / "schema.sql").read_text(encoding="utf-8")
    tconn = _admin_connect(TEST_DB_NAME)
    tcur = tconn.cursor()
    tcur.execute(schema_sql)
    tconn.commit()
    tcur.close()
    tconn.close()

    os.environ["DB_NAME"] = TEST_DB_NAME
    try:
        yield
    finally:
        if db_mod._connection_pool is not None:
            db_mod._connection_pool.closeall()
            db_mod._connection_pool = None
        if orig_db_name is not None:
            os.environ["DB_NAME"] = orig_db_name
        else:
            os.environ.pop("DB_NAME", None)

        cleanup_conn = _admin_connect("postgres")
        cleanup_conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cleanup_cur = cleanup_conn.cursor()
        cleanup_cur.execute(
            """
            SELECT pg_terminate_backend(pid)
            FROM pg_stat_activity
            WHERE datname = %s AND pid <> pg_backend_pid()
            """,
            (TEST_DB_NAME,),
        )
        cleanup_cur.execute(f"DROP DATABASE IF EXISTS {TEST_DB_NAME}")
        cleanup_cur.close()
        cleanup_conn.close()


@pytest.fixture()
def app():
    from backend.app import app as flask_app

    flask_app.config["TESTING"] = True
    return flask_app


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def client_b(app):
    return app.test_client()


@pytest.fixture()
def client_mod(app):
    return app.test_client()


@pytest.fixture()
def client_admin(app):
    return app.test_client()


def _mock_tmdb_get(url, params=None, timeout=None):
    resp = MagicMock()
    resp.status_code = 200
    resp.raise_for_status = MagicMock()

    if url.endswith("/search/movie"):
        resp.json.return_value = {
            "page": 1,
            "total_pages": 1,
            "total_results": 1,
            "results": [
                {
                    "id": 27205,
                    "title": "Başlangıç",
                    "original_title": "Inception",
                    "overview": "Rüya içinde rüya.",
                    "release_date": "2010-07-15",
                    "poster_path": "/inception.jpg",
                    "vote_average": 8.4,
                    "vote_count": 36000,
                    "genre_ids": [28, 878],
                }
            ],
        }
    elif url.endswith("/movie/popular") or url.endswith("/movie/top_rated"):
        resp.json.return_value = {
            "page": 1,
            "total_pages": 1,
            "total_results": 1,
            "results": [
                {
                    "id": 27205,
                    "title": "Başlangıç",
                    "original_title": "Inception",
                    "overview": "Rüya içinde rüya.",
                    "release_date": "2010-07-15",
                    "poster_path": "/inception.jpg",
                    "vote_average": 8.4,
                    "vote_count": 36000,
                    "genre_ids": [28, 878],
                }
            ],
        }
    elif url.endswith("/movie/27205/credits"):
        resp.json.return_value = {
            "cast": [
                {
                    "id": 6193,
                    "name": "Leonardo DiCaprio",
                    "profile_path": "/leo.jpg",
                    "credit_id": "cred_leo_27205",
                    "character": "Dom Cobb",
                }
            ]
        }
    elif url.endswith("/movie/27205"):
        resp.json.return_value = {
            "id": 27205,
            "title": "Başlangıç",
            "original_title": "Inception",
            "overview": "Bilinçaltı hırsızı Cobb'un hikayesi.",
            "release_date": "2010-07-15",
            "runtime": 148,
            "original_language": "en",
            "poster_path": "/inception.jpg",
            "vote_average": 8.4,
            "vote_count": 36000,
            "genres": [{"id": 878, "name": "Bilim-Kurgu"}],
        }
    elif url.endswith("/movie/99999999"):
        resp.status_code = 404
        resp.raise_for_status.side_effect = requests.exceptions.HTTPError("404 Not Found")
    else:
        resp.json.return_value = {}
    return resp


def register_and_login(test_client, username, password="Password123!", role=None):
    from backend.db import get_db_cursor

    reg = test_client.post(
        "/api/auth/register",
        json={
            "username": username,
            "email": f"{username}@cinelog.test",
            "password": password,
        },
    )
    assert reg.status_code == 201
    user_id = reg.get_json()["user"]["user_id"]

    if role:
        with get_db_cursor(commit=True) as cur:
            cur.execute("UPDATE users SET role = %s WHERE user_id = %s", (role, user_id))

    login = test_client.post(
        "/api/auth/login",
        json={"identifier": username, "password": password},
    )
    assert login.status_code == 200
    return user_id


# ============================================================================
# 1. KİMLİK VE PROFİL (REQ-AUTH-01..07)
# ============================================================================

def test_register_valid_and_duplicate_conflict(client):
    from backend.db import get_db_cursor

    r = client.post(
        "/api/auth/register",
        json={"username": "ali_01", "email": "Ali_01@Example.COM", "password": "Password123!"},
    )
    assert r.status_code == 201
    data = r.get_json()
    assert data["user"]["username"] == "ali_01"
    assert data["user"]["email"] == "ali_01@example.com"

    with get_db_cursor() as cur:
        cur.execute("SELECT password_hash FROM users WHERE username = %s", ("ali_01",))
        pw_hash = cur.fetchone()["password_hash"]
    assert pw_hash != "Password123!"
    assert len(pw_hash) > 20

    dup = client.post(
        "/api/auth/register",
        json={"username": "ali_01", "email": "baska@example.com", "password": "Password123!"},
    )
    assert dup.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {"username": "ab", "email": "a@b.com", "password": "Password123!"},
        {"username": "Ali-Can!", "email": "a@b.com", "password": "Password123!"},
        {"username": "valid_user", "email": "gecersiz_mail", "password": "Password123!"},
        {"username": "valid_user", "email": "a@b.com", "password": "123"},
    ],
)
def test_register_validation_errors(client, payload):
    r = client.post("/api/auth/register", json=payload)
    assert r.status_code == 400


def test_login_wrong_password_and_suspended_blocked(client, client_admin):
    from backend.db import get_db_cursor

    uid = register_and_login(client, "susp_user")
    bad = client.post("/api/auth/login", json={"identifier": "susp_user", "password": "WrongPassword!"})
    assert bad.status_code == 401

    with get_db_cursor(commit=True) as cur:
        cur.execute("UPDATE users SET account_status = 'suspended' WHERE user_id = %s", (uid,))

    # Askıya alınan aktif oturum da yeni giriş de 403 dönmeli
    assert client.get("/api/auth/profile").status_code == 403
    assert client.post("/api/auth/login", json={"identifier": "susp_user", "password": "Password123!"}).status_code == 403


def test_logout_clears_session_and_profile_update(client):
    register_and_login(client, "prof_user")

    too_long_dn = client.put("/api/auth/profile", json={"display_name": "x" * 101})
    assert too_long_dn.status_code == 400

    ok = client.put("/api/auth/profile", json={"display_name": "Sinema Sever", "bio": "Bilim kurgu hayranı."})
    assert ok.status_code == 200
    assert ok.get_json()["user"]["bio"] == "Bilim kurgu hayranı."

    out = client.post("/api/auth/logout")
    assert out.status_code == 200
    assert client.get("/api/auth/profile").status_code == 401


@pytest.mark.xfail(strict=True, reason="SRS REQ-AUTH-01: email > 254 backend doğrulaması eksik (auth.py:38)")
def test_srs_gap_register_email_over_254_returns_400(client):
    long_email = ("a" * 246) + "@test.com"  # 255 karakter
    r = client.post(
        "/api/auth/register",
        json={"username": "long_mail_u", "email": long_email, "password": "Password123!"},
    )
    assert r.status_code == 400


@pytest.mark.xfail(strict=True, reason="SRS REQ-AUTH-03: parola hash'i scrypt yerine pbkdf2:sha256 (auth.py:44)")
def test_srs_gap_password_hash_uses_scrypt(client):
    from backend.db import get_db_cursor

    register_and_login(client, "scrypt_user")
    with get_db_cursor() as cur:
        cur.execute("SELECT password_hash FROM users WHERE username = %s", ("scrypt_user",))
        pw_hash = cur.fetchone()["password_hash"]
    assert pw_hash.startswith("scrypt:")


@pytest.mark.xfail(strict=True, reason="SRS REQ-AUTH-07: bio > 500 karakter doğrulaması eksik (auth.py:176-180)")
def test_srs_gap_bio_over_500_returns_400(client):
    register_and_login(client, "bio_limit_u")
    r = client.put("/api/auth/profile", json={"bio": "a" * 501})
    assert r.status_code == 400


# ============================================================================
# 2. FİLM MODÜLÜ VE TMDB (REQ-MOV-01..06, PERF-02)
# ============================================================================

def test_popular_and_search_movies_and_empty_query_400(client):
    with patch("backend.services.tmdb.requests.get", side_effect=_mock_tmdb_get):
        pop = client.get("/api/movies/popular")
        assert pop.status_code == 200
        assert pop.get_json()["results"][0]["tmdb_id"] == 27205

        srch = client.get("/api/movies/search?q=Inception")
        assert srch.status_code == 200
        assert srch.get_json()["results"][0]["title"] == "Başlangıç"

    empty = client.get("/api/movies/search?q=")
    assert empty.status_code == 400


def test_movie_detail_caches_and_serves_local_db_when_tmdb_down(client):
    from backend.db import get_db_cursor

    with patch("backend.services.tmdb.requests.get", side_effect=_mock_tmdb_get):
        r1 = client.get("/api/movies/27205")
        assert r1.status_code == 200
        assert r1.get_json()["movie"]["title"] == "Başlangıç"

        r404 = client.get("/api/movies/99999999")
        assert r404.status_code == 404

    with get_db_cursor() as cur:
        cur.execute("SELECT tmdb_id, tmdb_synced_at FROM movies WHERE tmdb_id = 27205")
        row = cur.fetchone()
    assert row is not None
    assert row["tmdb_synced_at"] is not None

    # TMDB kapalıyken/timeout verirken önbellekteki film detayını sunmaya devam etmeli
    with patch("backend.services.tmdb.requests.get", side_effect=requests.exceptions.Timeout("timeout")):
        cached = client.get("/api/movies/27205")
        assert cached.status_code == 200
        assert cached.get_json()["movie"]["tmdb_id"] == 27205


@pytest.mark.xfail(strict=True, reason="SRS PERF-02: TMDB timeout 2.0 sn yerine 10 sn (tmdb.py:25)")
def test_srs_gap_tmdb_timeout_is_2_seconds():
    from backend.services import tmdb

    src = inspect.getsource(tmdb._make_request)
    assert "timeout=2" in src or "timeout=2.0" in src


@pytest.mark.xfail(strict=True, reason="SRS REQ-MOV-06: /api/movies/popular ve /search TMDB hatasında yerel önbelleğe düşmüyor, 502 dönüyor (movies.py:57-68)")
def test_srs_gap_popular_and_search_fallback_to_local_db_on_tmdb_error(client):
    with patch("backend.services.tmdb.requests.get", side_effect=requests.exceptions.Timeout("timeout")):
        pop = client.get("/api/movies/popular")
        srch = client.get("/api/movies/search?q=Başlangıç")
    assert pop.status_code == 200
    assert srch.status_code == 200


# ============================================================================
# 3. PUANLAMA VE İNCELEME (REQ-REV-01..04, BR-01..02)
# ============================================================================

def test_rating_upsert_and_validation(client):
    from backend.db import get_db_cursor

    uid = register_and_login(client, "rater_u")
    with patch("backend.services.tmdb.requests.get", side_effect=_mock_tmdb_get):
        r1 = client.put("/api/movies/27205/rating", json={"score": 8})
        assert r1.status_code == 200
        assert r1.get_json()["average_score"] == 8.0

        r2 = client.put("/api/movies/27205/rating", json={"score": 10})
        assert r2.status_code == 200
        assert r2.get_json()["rating_count"] == 1

    with get_db_cursor() as cur:
        cur.execute("SELECT COUNT(*) AS c, MAX(score) AS s FROM ratings WHERE user_id = %s", (uid,))
        res = cur.fetchone()
    assert res["c"] == 1 and res["s"] == 10

    for bad_score in (0, 11, True, "on"):
        assert client.put("/api/movies/27205/rating", json={"score": bad_score}).status_code == 400

    assert client.delete("/api/movies/27205/rating").status_code == 200
    assert client.delete("/api/movies/27205/rating").status_code == 404


def test_review_crud_spoiler_and_forbidden_other_user(client, client_b):
    register_and_login(client, "rev_owner")
    register_and_login(client_b, "rev_other")

    with patch("backend.services.tmdb.requests.get", side_effect=_mock_tmdb_get):
        created = client.post(
            "/api/movies/27205/reviews",
            json={"body": "Final sahnesi sürprizliydi.", "contains_spoiler": True},
        )
        assert created.status_code == 201
        review_id = created.get_json()["review"]["review_id"]

        dup = client.post(
            "/api/movies/27205/reviews",
            json={"body": "İkinci inceleme.", "contains_spoiler": False},
        )
        assert dup.status_code == 409

    listed = client.get("/api/movies/27205/reviews")
    assert listed.status_code == 200
    assert any(r["review_id"] == review_id and r["contains_spoiler"] is True for r in listed.get_json()["reviews"])

    # Başkasının incelemesini düzenleme/silme 403 dönmeli
    assert client_b.put(f"/api/reviews/{review_id}", json={"body": "Hack"}).status_code == 403
    assert client_b.delete(f"/api/reviews/{review_id}").status_code == 403
    assert client.put("/api/reviews/999999", json={"body": "Yok"}).status_code == 404

    upd = client.put(f"/api/reviews/{review_id}", json={"body": "Güncel inceleme.", "contains_spoiler": False})
    assert upd.status_code == 200
    assert client.delete(f"/api/reviews/{review_id}").status_code == 200


@pytest.mark.xfail(strict=True, reason="SRS REQ-REV-01: 0.5-5.0 (0.5 adımlı) puanlama yerine 1-10 tam sayı (schema.sql:107,114; reviews.py:19)")
def test_srs_gap_half_star_rating_0_5_to_5_0(client):
    register_and_login(client, "half_star_u")
    with patch("backend.services.tmdb.requests.get", side_effect=_mock_tmdb_get):
        r = client.put("/api/movies/27205/rating", json={"score": 4.5})
    assert r.status_code == 200


@pytest.mark.xfail(strict=True, reason="SRS REQ-REV-02: inceleme sınırı 10-5000 yerine 1-10000 (schema.sql:137; reviews.py:140-143)")
def test_srs_gap_review_length_10_to_5000(client):
    register_and_login(client, "rev_len_u")
    with patch("backend.services.tmdb.requests.get", side_effect=_mock_tmdb_get):
        short_r = client.post("/api/movies/27205/reviews", json={"body": "Kısa", "contains_spoiler": False})
    assert short_r.status_code == 400


# ============================================================================
# 4. İZLEME LİSTESİ VE ÖZEL LİSTELER (REQ-LST-01..08, BR-04)
# ============================================================================

def test_watchlist_add_get_remove(client):
    register_and_login(client, "wl_user")
    with patch("backend.services.tmdb.requests.get", side_effect=_mock_tmdb_get):
        assert client.post("/api/watchlist/27205").status_code == 201
        assert client.post("/api/watchlist/27205").status_code == 201

    wl = client.get("/api/watchlist")
    assert wl.status_code == 200
    assert len(wl.get_json()["watchlist"]) == 1

    assert client.delete("/api/watchlist/27205").status_code == 200
    assert client.delete("/api/watchlist/27205").status_code == 404


def test_custom_list_crud_privacy_and_feed_exclusion(client, client_b):
    uid_a = register_and_login(client, "lst_owner")
    register_and_login(client_b, "lst_viewer")

    created = client.post(
        "/api/lists",
        json={"name": "Gizli Seçkim", "description": "Özel liste", "visibility": "private"},
    )
    assert created.status_code == 201
    list_id = created.get_json()["list"]["list_id"]

    with patch("backend.services.tmdb.requests.get", side_effect=_mock_tmdb_get):
        assert client.post(f"/api/lists/{list_id}/movies", json={"tmdb_id": 27205}).status_code == 201
        assert client.post("/api/watchlist/27205").status_code == 201

    # Private liste yetkisiz kullanıcıya 403 dönmeli
    assert client_b.get(f"/api/lists/{list_id}").status_code == 403
    assert client_b.put(f"/api/lists/{list_id}", json={"name": "Hack"}).status_code == 403
    assert client_b.delete(f"/api/lists/{list_id}").status_code == 403

    # Takipçi akışında private liste ve watchlist görünmemeli
    assert client_b.post(f"/api/social/follow/{uid_a}").status_code == 201
    feed = client_b.get("/api/social/feed").get_json()["feed"]
    assert not any(ev["event_type"] in ("list_created", "movie_added_to_list") and ev["list_id"] == list_id for ev in feed)

    # Public yapıldığında görülebilmeli
    assert client.put(f"/api/lists/{list_id}", json={"visibility": "public"}).status_code == 200
    assert client_b.get(f"/api/lists/{list_id}").status_code == 200
    pub_ids = [l["list_id"] for l in client_b.get("/api/lists/public").get_json()["lists"]]
    assert list_id in pub_ids

    assert client.delete(f"/api/lists/{list_id}/movies/27205").status_code == 200
    assert client.delete(f"/api/lists/{list_id}").status_code == 200
    assert client.get(f"/api/lists/{list_id}").status_code == 404


@pytest.mark.xfail(strict=True, reason="SRS REQ-LST-06: aynı listeye mükerrer film eklemede 409 yerine sessiz 201 dönüyor (lists.py:341-345)")
def test_srs_gap_duplicate_movie_in_list_returns_409(client):
    register_and_login(client, "dup_lst_u")
    lid = client.post("/api/lists", json={"name": "Test List", "visibility": "public"}).get_json()["list"]["list_id"]
    with patch("backend.services.tmdb.requests.get", side_effect=_mock_tmdb_get):
        assert client.post(f"/api/lists/{lid}/movies", json={"tmdb_id": 27205}).status_code == 201
        second = client.post(f"/api/lists/{lid}/movies", json={"tmdb_id": 27205})
    assert second.status_code == 409


# ============================================================================
# 5. SOSYAL TAKİP VE AKIŞ (REQ-SOC-01..04, BR-03)
# ============================================================================

def test_follow_unfollow_self_follow_blocked_and_view_based_feed(client, client_b):
    from backend.db import get_db_cursor

    uid_a = register_and_login(client, "soc_a")
    uid_b = register_and_login(client_b, "soc_b")

    assert client.post(f"/api/social/follow/{uid_a}").status_code == 400
    assert client.post("/api/social/follow/999999").status_code == 404

    assert client_b.post(f"/api/social/follow/{uid_a}").status_code == 201
    with patch("backend.services.tmdb.requests.get", side_effect=_mock_tmdb_get):
        assert client.put("/api/movies/27205/rating", json={"score": 9}).status_code == 200
        assert client.post("/api/movies/27205/reviews", json={"body": "Harika bir yapım.", "contains_spoiler": False}).status_code == 201

    with get_db_cursor() as cur:
        cur.execute("SELECT viewname FROM pg_views WHERE schemaname = 'public' AND viewname = 'activity_events'")
        assert cur.fetchone() is not None

    feed = client_b.get("/api/social/feed").get_json()["feed"]
    assert len(feed) >= 2
    timestamps = [ev["occurred_at"] for ev in feed]
    assert timestamps == sorted(timestamps, reverse=True)

    assert len(client.get(f"/api/social/users/{uid_a}/followers").get_json()["followers"]) == 1
    assert len(client_b.get(f"/api/social/users/{uid_b}/following").get_json()["following"]) == 1

    assert client_b.delete(f"/api/social/follow/{uid_a}").status_code == 200
    assert client_b.delete(f"/api/social/follow/{uid_a}").status_code == 404


# ============================================================================
# 6. ŞİKAYET VE MODERASYON (REQ-MOD-01..07)
# ============================================================================

def test_report_moderation_rbac_resolve_dismiss_and_admin_controls(client, client_b, client_mod, client_admin):
    register_and_login(client, "mod_target")
    uid_b = register_and_login(client_b, "mod_reporter")
    register_and_login(client_mod, "mod_user", role="moderator")
    register_and_login(client_admin, "adm_user", role="admin")

    with patch("backend.services.tmdb.requests.get", side_effect=_mock_tmdb_get):
        rev_id = client.post(
            "/api/movies/27205/reviews",
            json={"body": "Kötüye kullanım testi", "contains_spoiler": False},
        ).get_json()["review"]["review_id"]

    lst_id = client.post("/api/lists", json={"name": "Topluluk Listesi", "visibility": "public"}).get_json()["list"]["list_id"]

    # Kendi içeriğini şikayet engeli
    assert client.post("/api/reports", json={"review_id": rev_id, "reason": "spam"}).status_code == 400

    # Üye şikayet eder, mükerrer açık şikayet 409 döner
    rep_rev = client_b.post("/api/reports", json={"review_id": rev_id, "reason": "abuse", "details": "Hakaret"})
    assert rep_rev.status_code == 201
    rep_rev_id = rep_rev.get_json()["report"]["report_id"]

    assert client_b.post("/api/reports", json={"review_id": rev_id, "reason": "spam"}).status_code == 409

    rep_lst = client_b.post("/api/reports", json={"list_id": lst_id, "reason": "other"})
    assert rep_lst.status_code == 201
    rep_lst_id = rep_lst.get_json()["report"]["report_id"]

    # Normal üye moderasyon paneline erişemez (403)
    assert client_b.get("/api/moderation/reports").status_code == 403

    # Moderatör açık şikayetleri görür ve incelemeyi gizleyerek çözer
    open_reps = client_mod.get("/api/moderation/reports?status=open").get_json()["reports"]
    assert any(r["report_id"] == rep_rev_id for r in open_reps)

    res_ok = client_mod.put(
        f"/api/moderation/reports/{rep_rev_id}/resolve",
        json={"status": "resolved", "action": "hide_review", "moderation_reason": "Kural ihlali"},
    )
    assert res_ok.status_code == 200
    assert not any(r["review_id"] == rev_id for r in client.get("/api/movies/27205/reviews").get_json()["reviews"])

    # Şikayet reddetme (dismissed) -> liste korunur
    dis_ok = client_mod.put(
        f"/api/moderation/reports/{rep_lst_id}/resolve",
        json={"status": "dismissed", "action": "none"},
    )
    assert dis_ok.status_code == 200
    assert client.get(f"/api/lists/{lst_id}").status_code == 200

    # Moderatör admin kullanıcı yönetimine erişemez (403), admin rol & durum günceller
    assert client_mod.get("/api/moderation/users").status_code == 403
    assert client_admin.get("/api/moderation/users").status_code == 200
    assert client_admin.put(f"/api/moderation/users/{uid_b}", json={"role": "moderator", "account_status": "suspended"}).status_code == 200
    assert client_b.get("/api/auth/profile").status_code == 403
    assert client_admin.put(f"/api/moderation/users/{uid_b}", json={"account_status": "active"}).status_code == 200
    assert client_admin.put("/api/moderation/users/999999", json={"role": "member"}).status_code == 404


@pytest.mark.xfail(strict=True, reason="SRS REQ-MOD-01..05: pending/rejected yerine open/dismissed ve moderation_logs tablosu yok (schema.sql:190,201; moderation.py:97,172)")
def test_srs_gap_pending_rejected_and_moderation_logs_table():
    from backend.db import get_db_cursor

    with get_db_cursor() as cur:
        cur.execute("SELECT to_regclass('public.moderation_logs') AS tbl")
        tbl = cur.fetchone()["tbl"]
    assert tbl is not None


# ============================================================================
# 7. GÜVENLİK (SEC-01..05)
# ============================================================================

def test_sqli_payloads_safe_in_search_and_login(client):
    register_and_login(client, "sec_user")
    sqli = "' OR '1'='1'; DROP TABLE users;--"

    login_attempt = client.post("/api/auth/login", json={"identifier": sqli, "password": "x"})
    assert login_attempt.status_code == 401

    user_search = client.get(f"/api/social/users?q={sqli}")
    assert user_search.status_code == 200
    assert user_search.get_json()["users"] == []


def test_index_html_served_and_secret_key_loaded(app, client):
    assert app.secret_key
    assert client.get("/").status_code == 200
    assert client.get("/olmayan-sayfa").status_code == 404


@pytest.mark.xfail(strict=True, reason="SRS SEC-02: Flask-WTF CSRFProtect kurulu/etkin değil (requirements.txt; app.py:13-18)")
def test_srs_gap_csrf_protection_enabled(app):
    assert "csrf" in app.extensions


@pytest.mark.xfail(strict=True, reason="SRS SEC-05: app.js escapeHtml tek tırnağı kaçışlamıyor, inline onclick XSS/kırılma riski (frontend/static/js/app.js:45-51,444,793)")
def test_srs_gap_js_escape_html_escapes_single_quote():
    js_src = (PROJECT_ROOT / "frontend" / "static" / "js" / "app.js").read_text(encoding="utf-8")
    fn_block = js_src.split("function escapeHtml(str)")[1].split("}")[0]
    assert "&#39;" in fn_block or "&#x27;" in fn_block or "&apos;" in fn_block
