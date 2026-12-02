"""
Tüm Backend API Rotalarını UI Olmadan Test Etme Scripti

Kullanım (sanal ortam aktifken):
    python scripts/test_api.py

Not: Flask'ın yerleşik test_client() özelliğini kullanır, ayrı bir sunucu
başlatmanıza gerek yoktur. Gerçek PostgreSQL ve TMDB API'sine bağlanır,
test sonunda yalnızca kendi oluşturduğu geçici test kullanıcılarını temizler.
"""
import os
import sys
import uuid

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.app import app
from backend.db import get_db_cursor

TEST_TMDB_ID = 27205  # Inception


def assert_status(resp, expected, label):
    if resp.status_code != expected:
        print(f"❌ {label} -> Beklenen: {expected}, Gelen: {resp.status_code}")
        print(f"   Yanıt: {resp.get_json()}")
        sys.exit(1)
    print(f"✅ {label} ({resp.status_code})")
    return resp.get_json()


def cleanup_users(usernames):
    with get_db_cursor(commit=True) as cursor:
        cursor.execute(
            "DELETE FROM users WHERE username = ANY(%s)",
            (usernames,),
        )


def set_user_role(user_id, role):
    with get_db_cursor(commit=True) as cursor:
        cursor.execute(
            "UPDATE users SET role = %s WHERE user_id = %s",
            (role, user_id),
        )


def main():
    suffix = uuid.uuid4().hex[:6]
    u1_name = f"test1_{suffix}"
    u2_name = f"test2_{suffix}"
    admin_name = f"testadm_{suffix}"
    password = "TestPassword123"

    client = app.test_client()
    client_u2 = app.test_client()
    client_admin = app.test_client()

    print("=" * 60)
    print("🧪 CINELOG - END-TO-END API TESTİ")
    print("=" * 60)

    try:
        # 1. Kayıt ve Giriş
        print("\n[1] Auth (Kayıt & Giriş)")
        r = client.post("/api/auth/register", json={
            "username": u1_name,
            "email": f"{u1_name}@example.com",
            "password": password,
        })
        u1_id = assert_status(r, 201, "Kullanıcı 1 kayıt")["user"]["user_id"]

        r = client.post("/api/auth/register", json={
            "username": u2_name,
            "email": f"{u2_name}@example.com",
            "password": password,
        })
        u2_id = assert_status(r, 201, "Kullanıcı 2 kayıt")["user"]["user_id"]

        r = client.post("/api/auth/register", json={
            "username": admin_name,
            "email": f"{admin_name}@example.com",
            "password": password,
        })
        admin_id = assert_status(r, 201, "Test Admin kayıt")["user"]["user_id"]
        set_user_role(admin_id, "admin")

        r = client.post("/api/auth/login", json={
            "identifier": u1_name,
            "password": password,
        })
        assert_status(r, 200, "Kullanıcı 1 giriş")

        # 2. Filmler & TMDB (SCRUM-20)
        print("\n[2] Filmler & TMDB")
        r = client.get("/api/movies/search?q=Inception")
        search_data = assert_status(r, 200, "Film arama")
        print(f"   Bulunan sonuç sayısı: {len(search_data.get('results', []))}")

        r = client.get("/api/movies/popular")
        assert_status(r, 200, "Popüler filmler")

        r = client.get(f"/api/movies/{TEST_TMDB_ID}")
        movie_data = assert_status(r, 200, f"Film detay + DB senkronizasyonu ({TEST_TMDB_ID})")
        print(f"   Film: {movie_data['movie']['title']} | Yerel movie_id: {movie_data['movie']['movie_id']}")

        # 3. Puanlama & İnceleme (SCRUM-21 / SCRUM-27)
        print("\n[3] Puanlama & İncelemeler")
        r = client.put(f"/api/movies/{TEST_TMDB_ID}/rating", json={"score": 9})
        rating_data = assert_status(r, 200, "Puan verme (9/10)")
        print(f"   Ortalama puan: {rating_data['average_score']} ({rating_data['rating_count']} oy)")

        r = client.post(f"/api/movies/{TEST_TMDB_ID}/reviews", json={
            "body": "Kurgu ve müzikler muhteşem.",
            "contains_spoiler": False,
        })
        review_id = assert_status(r, 201, "İnceleme ekleme")["review"]["review_id"]

        r = client.get(f"/api/movies/{TEST_TMDB_ID}/reviews")
        reviews_data = assert_status(r, 200, "İncelemeleri listeleme")
        assert any(rev["review_id"] == review_id for rev in reviews_data["reviews"])

        r = client.put(f"/api/reviews/{review_id}", json={
            "body": "Kurgu, oyunculuklar ve müzikler muhteşem.",
            "contains_spoiler": True,
        })
        assert_status(r, 200, "İnceleme güncelleme")

        # 4. Watchlist & Özel Listeler (SCRUM-27)
        print("\n[4] İzleme Listesi & Özel Listeler")
        r = client.post(f"/api/watchlist/{TEST_TMDB_ID}")
        assert_status(r, 201, "Watchlist'e ekleme")

        r = client.get("/api/watchlist")
        wl_data = assert_status(r, 200, "Watchlist görüntüleme")
        assert len(wl_data["watchlist"]) >= 1

        r = client.post("/api/lists", json={
            "name": f"Bilim Kurgu Favorileri {suffix}",
            "description": "En iyi bilim kurgu filmleri",
            "visibility": "public",
        })
        list_id = assert_status(r, 201, "Özel liste oluşturma")["list"]["list_id"]

        r = client.put(f"/api/lists/{list_id}", json={
            "name": f"Bilim Kurgu Seçkisi {suffix}",
            "description": "Güncellenmiş açıklama",
            "visibility": "public",
        })
        assert_status(r, 200, "Özel liste güncelleme")

        r = client.post(f"/api/lists/{list_id}/movies", json={"tmdb_id": TEST_TMDB_ID})
        assert_status(r, 201, "Listeye film ekleme")

        r = client.get(f"/api/lists/{list_id}")
        list_detail = assert_status(r, 200, "Liste detayı")
        assert len(list_detail["list"]["movies"]) == 1

        r = client.get("/api/lists/public")
        public_lists = assert_status(r, 200, "Herkese açık topluluk listeleri")
        assert any(lst["list_id"] == list_id for lst in public_lists["lists"])

        # 5. Takip, Kullanıcı Rehberi & Aktivite Akışı (SCRUM-25)
        print("\n[5] Takip, Kullanıcı Keşfi & Aktivite Akışı")
        r = client_u2.post("/api/auth/login", json={
            "identifier": u2_name,
            "password": password,
        })
        assert_status(r, 200, "Kullanıcı 2 giriş")

        r = client_u2.get(f"/api/social/users?q={u1_name}")
        users_search = assert_status(r, 200, "Kullanıcı arama")
        assert any(u["user_id"] == u1_id for u in users_search["users"])

        r = client_u2.post(f"/api/social/follow/{u1_id}")
        assert_status(r, 201, "Kullanıcı 1'i takip etme")

        r = client_u2.get(f"/api/social/users/{u1_id}")
        pub_prof = assert_status(r, 200, "Kullanıcı herkese açık profili")
        assert pub_prof["user"]["is_following"] is True

        r = client_u2.get(f"/api/social/users/{u1_id}/followers")
        followers_data = assert_status(r, 200, "Takipçileri listeleme")
        assert len(followers_data["followers"]) == 1

        r = client_u2.get("/api/social/feed")
        feed_data = assert_status(r, 200, "Aktivite akışı (feed)")
        print(f"   Akışta görünen aktivite sayısı: {len(feed_data['feed'])}")
        assert len(feed_data["feed"]) >= 4

        # 6. Şikâyet, Moderasyon & Admin Kullanıcı Yönetimi (SCRUM-26)
        print("\n[6] Şikâyet, Moderasyon & Yönetici Yetkileri")
        r = client_u2.post("/api/reports", json={
            "review_id": review_id,
            "reason": "spoiler",
            "details": "Test spoiler şikayeti",
        })
        review_report_id = assert_status(r, 201, "İnceleme şikâyeti oluşturma")["report"]["report_id"]

        r = client_u2.post("/api/reports", json={
            "review_id": review_id,
            "reason": "spam",
        })
        assert_status(r, 409, "Aynı incelemeye mükerrer açık şikâyet engeli")

        r = client_u2.post("/api/reports", json={
            "list_id": list_id,
            "reason": "other",
            "details": "Test liste şikayeti",
        })
        list_report_id = assert_status(r, 201, "Liste şikâyeti oluşturma")["report"]["report_id"]

        r = client_u2.get("/api/moderation/reports")
        assert_status(r, 403, "Normal üyenin moderasyon paneline erişememesi")

        r = client_admin.post("/api/auth/login", json={
            "identifier": admin_name,
            "password": password,
        })
        assert_status(r, 200, "Admin giriş")

        r = client_admin.get("/api/moderation/reports?status=open")
        mod_reports = assert_status(r, 200, "Moderatör/Admin açık şikâyet listesi")
        assert any(rep["report_id"] == review_report_id for rep in mod_reports["reports"])

        r = client_admin.put(f"/api/moderation/reports/{review_report_id}/resolve", json={
            "status": "resolved",
            "action": "hide_review",
            "moderation_reason": "Test gizleme",
        })
        assert_status(r, 200, "Şikâyet çözme ve incelemeyi gizleme")

        r = client.get(f"/api/movies/{TEST_TMDB_ID}/reviews")
        reviews_after_hide = assert_status(r, 200, "Gizlenen incelemenin yayından kalkması")
        assert not any(rev["review_id"] == review_id for rev in reviews_after_hide["reviews"])

        r = client_admin.put(f"/api/moderation/reports/{list_report_id}/resolve", json={
            "status": "dismissed",
            "action": "none",
        })
        assert_status(r, 200, "Liste şikâyetini reddetme (dismiss)")

        r = client_admin.get("/api/moderation/users")
        admin_users = assert_status(r, 200, "Admin kullanıcı listesi")
        assert any(u["user_id"] == u2_id for u in admin_users["users"])

        r = client_admin.put(f"/api/moderation/users/{u2_id}", json={
            "account_status": "suspended",
        })
        assert_status(r, 200, "Admin kullanıcıyı askıya alma")

        r = client_u2.get("/api/auth/profile")
        assert_status(r, 403, "Askıya alınan oturumun engellenmesi")

        r = client_u2.post("/api/auth/login", json={
            "identifier": u2_name,
            "password": password,
        })
        assert_status(r, 403, "Askıya alınan hesabın giriş yapamaması")

        r = client_admin.put(f"/api/moderation/users/{u2_id}", json={
            "account_status": "active",
        })
        assert_status(r, 200, "Admin kullanıcıyı tekrar aktifleştirme")

        r = client_u2.post("/api/auth/login", json={
            "identifier": u2_name,
            "password": password,
        })
        assert_status(r, 200, "Aktifleştirilen hesabın tekrar giriş yapabilmesi")

        print("\n" + "=" * 60)
        print("🎉 TÜM BACKEND API TESTLERİ BAŞARIYLA GEÇTİ!")
        print("=" * 60)
    finally:
        cleanup_users([u1_name, u2_name, admin_name])
        print("🧹 Geçici test kullanıcıları temizlendi.")


if __name__ == "__main__":
    main()
