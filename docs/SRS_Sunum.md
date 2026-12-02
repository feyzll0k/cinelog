# CineLog — SRS Sunumu (Slayt Taslağı)

**Konu:** Yazılım Gereksinim Belirtimi (SRS) Sunumu (`SCRUM-28`)  
**Proje:** CineLog — Film Keşfetme ve İnceleme Platformu

---

## Slayt 1: Kapak
* **Başlık:** CineLog — Film Keşfetme ve İnceleme Platformu
* **Alt Başlık:** Yazılım Gereksinim Belirtimi (SRS) Sunumu
* **Ekip:** Feyzanur Lök (PM) · Muratcan Asarkaya (DB) · Sidrah Süleyman (Backend) · Bilal Hoser (UI) · Doğukan Karakışlak (QA)

---

## Slayt 2: Problem ve Proje Amacı
* **Problem:** Sinemaseverlerin film keşfi, puanlama, spoiler korumalı yorum, özel liste düzenleme ve arkadaş aktivitesi takibini sade ve Türkçe/İngilizce destekli tek bir platformda bulamaması.
* **Çözüm (CineLog):** TMDB API ile zenginleşen güncel film veritabanı + topluluk puanlaması + sosyal akış + moderasyon güvenliği.

---

## Slayt 3: Sistem Aktörleri
* **Ziyaretçi:** Arama, popüler/en iyi filmler, detay, yayınlanmış yorumlar, herkese açık listeler.
* **Üye:** Puan (1–10), spoiler korumalı inceleme, Watchlist & özel listeler, takip & sosyal akış, şikâyet bildirme.
* **Moderatör:** Açık şikâyet kuyruğu, inceleme gizleme, liste gizleme/silme, şikâyet reddetme.
* **Yönetici (Admin):** Kullanıcı rol yönetimi (`member` / `moderator` / `admin`) ve hesap askıya alma (`suspended`).

---

## Slayt 4: Sistem Mimarisi ve Teknoloji Yığını
* **İstemci (Frontend):** HTML5, CSS3, Vanilla JS (SPA) + Jinja2 şablonu (`frontend/`).
* **Sunucu (Backend):** Python 3.9+, Flask Blueprint modülleri (`auth`, `movies`, `reviews`, `lists`, `social`, `moderation`).
* **Veritabanı:** PostgreSQL 15+ (`pg_trgm` trigram arama indeksi, `movie_rating_stats` & `activity_events` görünümleri).
* **Dış Servis:** TMDB v3 REST API (otomatik önbellekleme / `get_or_sync_movie`).

---

## Slayt 5: Bağlam ve DFD Level-0 Özeti
* **Dış Varlıklar:** Kullanıcılar (4 rol), TMDB API.
* **Ana Süreçler:**
  1. Kimlik Doğrulama ve Oturum (`users`)
  2. Film Arama ve TMDB Senkronizasyonu (`movies`, `genres`, `actors`, `movie_cast`)
  3. Puanlama ve İnceleme (`ratings`, `reviews`)
  4. Watchlist ve Özel Listeler (`watchlist`, `user_lists`, `list_items`)
  5. Sosyal Takip ve Akış (`follows`, `activity_events`)
  6. Şikâyet ve Moderasyon (`reports`)

---

## Slayt 6: Temel Fonksiyonel Gereksinimler (1/2)
* **Kullanıcı Yönetimi:** `pbkdf2:sha256` şifreleme, oturum tabanlı giriş, askıya alınan hesapların login ve aktif oturumda engellenmesi.
* **TMDB Entegrasyonu:** Canlı arama, popüler & en yüksek puanlı listeler, tek tıkla yerel veritabanına senkronizasyon.
* **Puanlama ve İnceleme:** Yerel puan ortalamasının TMDB puanından ayrılması, `contains_spoiler` bulanıklaştırma.

---

## Slayt 7: Temel Fonksiyonel Gereksinimler (2/2)
* **İzleme Listesi ve Özel Listeler:** `public` / `private` gizlilik kontrolü, topluluk listeleri vitrini.
* **Sosyal Akış:** Kullanıcı arama, herkese açık profil modalı, takipçi/takip edilenler ve `activity_events` görünümüyle gerçek zamanlı akış.
* **Şikâyet ve Moderasyon:** Mükerrer açık şikâyet engeli (partial unique index), moderatör karar akışı ve admin paneli.

---

## Slayt 8: Veritabanı Tasarımı ve Performans
* **11 Ana Tablo + 2 Görünüm (`VIEW`) + 5 Trigger (`updated_at`).**
* **Arama İndeksi:** `idx_movies_title_trgm` (GIN `pg_trgm`).
* **Bağlantı Havuzu:** `ThreadedConnectionPool` ile eşzamanlı isteklerde kararlı bağlantı yönetimi.
* **Seed ve Toplu Aktarım:** `database/seed.sql` ve `scripts/seed_tmdb.py`.

---

## Slayt 9: Fonksiyonel Olmayan Gereksinimler (NFR)
* **Performans:** Sayfa/API yanıt süresi < 2 sn.
* **Güvenlik:** Parametreli SQL sorguları (SQLi koruması), `escapeHtml` (XSS koruması), her korumalı istekte güncel rol & `account_status` kontrolü.
* **Kullanılabilirlik:** Responsive siyah–inci beyazı–armut vurgulu arayüz, spoiler koruması, net Türkçe hata mesajları.

---

## Slayt 10: Arayüz Ekranları
* **Keşfet & Arama:** Poster kartları, canlı TMDB arama, son takip aktiviteleri şeridi.
* **Film Detay Modalı:** Oyuncu kadrosu, 1–10 puan seçici, Watchlist & özel liste ekleme, incelemeler.
* **Sosyal Akış & Listelerim & Moderasyon Paneli:** Tek ekranda kesintisiz gezinme.

---

## Slayt 11: Doğrulama ve Test Sonuçları
* `scripts/test_tmdb.py`: TMDB arama, popüler, detay ve kadro doğrulaması (**PASS**).
* `scripts/test_api.py`: Auth, TMDB senkronizasyonu, puan/inceleme, liste gizliliği, takip/akış, şikâyet, moderasyon kararları ve admin hesap askıya alma senaryoları (**PASS**).

---

## Slayt 12: Sonuç ve Teşekkür
* Tüm Sprint 1–3 teknik ve dokümantasyon hedefleri tamamlandı.
* Sorularınız için teşekkürler!
