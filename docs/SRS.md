# CineLog — Yazılım Gereksinim Belirtimi (SRS)

**Proje Adı:** CineLog — Film Keşfetme ve İnceleme Platformu  
**Jira Epik / Görev:** `SCRUM-14` / `SCRUM-28`  
**Ders:** Yazılım Mühendisliği (2026/27 Güz)  
**Ekip:** Feyzanur Lök (PM), Muratcan Asarkaya (Veritabanı), Sidrah Süleyman (Backend), Bilal Hoser (Frontend / UI), Doğukan Karakışlak (Test / QA)

---

## 1. Giriş

### 1.1 Amaç
Bu belgenin amacı, sinemaseverlerin film keşfedebileceği, 1–10 arası puan verebileceği, spoiler korumalı inceleme yazabileceği, izleme ve özel listeler yönetebileceği, diğer kullanıcıları takip ederek sosyal aktivite akışı görebileceği ve moderasyon süreçlerini işletebileceği **CineLog** web platformunun fonksiyonel ve fonksiyonel olmayan gereksinimlerini tanımlamaktır.

### 1.2 Kapsam
CineLog; Python (Flask) tabanlı REST API sunucusu, PostgreSQL ilişkisel veritabanı, TMDB (The Movie Database) v3 dış API entegrasyonu ve HTML/CSS/JavaScript (Jinja2) tek sayfa arayüzünden oluşmaktadır.

### 1.3 Tanımlar ve Kısaltmalar
* **TMDB:** The Movie Database — film, tür, afiş ve oyuncu kadrosu verilerinin çekildiği harici REST API.
* **RBAC:** Role-Based Access Control (Rol Tabanlı Yetkilendirme).
* **Watchlist:** Kullanıcının izlemek istediği filmleri eklediği tekil varsayılan izleme listesi.
* **Spoiler:** Filmin sürpriz gelişmelerini açığa çıkaran inceleme içeriği (`contains_spoiler = TRUE`).

---

## 2. Sistem Aktörleri

| Aktör | Açıklama | Temel Yetkiler |
| :--- | :--- | :--- |
| **Ziyaretçi (Guest)** | Oturum açmamış kullanıcı | Film arama, popüler/en iyi filmleri listeleme, film detayı ve yayınlanmış incelemeleri okuma, herkese açık listeleri görüntüleme, kayıt olma, giriş yapma. |
| **Üye (Member)** | Kayıtlı ve `active` hesaplı kullanıcı | Ziyaretçi yetkileri + 1–10 puan verme/silme, inceleme yazma/düzenleme/silme, izleme listesi ve özel liste yönetimi, kullanıcı takip etme, sosyal akışı görme, içerik şikâyet etme, profil güncelleme. |
| **Moderatör (Moderator)** | İçerik denetim yetkili kullanıcı | Üye yetkileri + açık şikâyetleri listeleme, inceleme gizleme (`hidden`), listeyi gizliye alma/silme ve şikâyetleri `resolved`/`dismissed` olarak sonuçlandırma. |
| **Yönetici (Admin)** | Tam yetkili sistem yöneticisi | Moderatör yetkileri + tüm kullanıcıları listeleme, kullanıcı rolü (`member`/`moderator`/`admin`) değiştirme ve hesap askıya alma (`suspended`) / aktifleştirme (`active`). |
| **TMDB API (Harici Sistem)** | Dış veri sağlayıcı | Film arama, popüler/en yüksek puanlı film listeleri, türler, film detayları ve oyuncu kadrosu (`credits`) JSON yanıtlarını sağlama. |

---

## 3. Sistem Diyagramları

### 3.1 Bağlam Diyagramı (Context Diagram)

```mermaid
flowchart LR
    Guest["Ziyaretçi"] -->|Arama, Kayıt, Giriş| Sys["CineLog Web Platformu"]
    Member["Üye"] -->|Puan, İnceleme, Liste, Takip, Şikâyet| Sys
    Mod["Moderatör"] -->|Şikâyet İnceleme ve Karar| Sys
    Admin["Yönetici"] -->|Rol ve Hesap Durumu Yönetimi| Sys
    Sys -->|Film Listesi, Detay, Özet, Akış| Guest
    Sys -->|Kişiselleştirilmiş Akış, Profil, Listeler| Member
    Sys -->|Açık Şikâyet Kuyruğu| Mod
    Sys -->|Kullanıcı ve Sistem Yönetimi| Admin
    Sys <-->|Film, Tür, Kadro Verisi REST/JSON| TMDB["TMDB v3 API"]
    Sys <-->|SQL Okuma / Yazma| DB[("PostgreSQL Veritabanı")]
```

### 3.2 Veri Akış Diyagramı (DFD Level-0)

```mermaid
flowchart TB
    U["Kullanıcı / Moderatör / Yönetici"]
    TMDB["TMDB API"]

    P1(("1.0 Kimlik Doğrulama\nve Oturum"))
    P2(("2.0 Film Arama ve\nTMDB Senkronizasyonu"))
    P3(("3.0 Puanlama ve\nİnceleme Yönetimi"))
    P4(("4.0 İzleme ve\nÖzel Liste Yönetimi"))
    P5(("5.0 Sosyal Takip ve\nAktivite Akışı"))
    P6(("6.0 Şikâyet ve\nModerasyon"))

    D1[("D1: users")]
    D2[("D2: movies, genres, actors")]
    D3[("D3: ratings, reviews")]
    D4[("D4: watchlist, user_lists")]
    D5[("D5: follows")]
    D6[("D6: reports")]

    U -->|Kayıt / Giriş / Profil| P1
    P1 <--> D1

    U -->|Arama / Detay İsteği| P2
    P2 <-->|Film & Kadro JSON| TMDB
    P2 <--> D2

    U -->|1-10 Puan / Yorum| P3
    P3 <--> D3
    P3 -->|Yerel film yoksa| P2

    U -->|Watchlist / Özel Liste| P4
    P4 <--> D4

    U -->|Takip / Akış İsteği| P5
    P5 <--> D5
    P5 -->|activity_events görünümü| D3
    P5 -->|activity_events görünümü| D4

    U -->|Şikâyet / Karar / Rol| P6
    P6 <--> D6
    P6 -->|İnceleme gizleme| D3
    P6 -->|Liste gizleme/silme| D4
    P6 -->|Hesap askıya alma| D1
```

### 3.3 Kullanım Durumu Diyagramı (Use Case Diagram)

```mermaid
flowchart LR
    Guest(["Ziyaretçi"])
    Member(["Üye"])
    Mod(["Moderatör"])
    Admin(["Yönetici"])

    subgraph CineLog_Sistemi["CineLog Sistemi"]
        UC1(["Kayıt Ol / Giriş Yap"])
        UC2(["Film Ara ve Detay Görüntüle"])
        UC3(["Filme Puan Ver (1-10)"])
        UC4(["Spoiler Korumalı İnceleme Yaz"])
        UC5(["Watchlist ve Özel Liste Yönet"])
        UC6(["Kullanıcı Takip Et ve Akışı Gör"])
        UC7(["Uygunsuz İçerik Şikâyet Et"])
        UC8(["Şikâyetleri İncele ve Karara Bağla"])
        UC9(["Kullanıcı Rolü ve Durumu Yönet"])
    end

    Guest --> UC1
    Guest --> UC2
    Member --> UC2
    Member --> UC3
    Member --> UC4
    Member --> UC5
    Member --> UC6
    Member --> UC7
    Mod --> UC8
    Admin --> UC8
    Admin --> UC9
```

---

## 4. Temel Kullanım Durumu (Use Case) Senaryoları

| Alan | UC-01: Film Detayı ve Otomatik TMDB Senkronizasyonu |
| :--- | :--- |
| **Aktör** | Ziyaretçi veya Üye |
| **Ön Koşul** | Geçerli bir `tmdb_id` seçilmiş olmalıdır. |
| **Ana Akış** | 1. Kullanıcı film kartına tıklar (`GET /api/movies/<tmdb_id>`).<br>2. Sistem `movies` tablosunda `tmdb_id` arar.<br>3. Kayıt yoksa TMDB API'den detay ve ilk 15 oyuncuyu çekip `movies`, `genres`, `movie_genres`, `actors`, `movie_cast` tablolarına kaydeder.<br>4. `movie_rating_stats` görünümünden yerel ortalama puanı ve varsa kullanıcının puan/watchlist durumunu döndürür. |
| **Alternatif Akış** | TMDB üzerinde film bulunamazsa `404` hata mesajı gösterilir. |

| Alan | UC-02: Şikâyet Gönderme ve Moderasyon Kararı |
| :--- | :--- |
| **Aktör** | Üye (Şikâyetçi), Moderatör/Yönetici |
| **Ön Koşul** | Üye kendi içeriği olmayan yayındaki bir incelemeyi veya herkese açık listeyi seçer. |
| **Ana Akış** | 1. Üye `POST /api/reports` ile sebep (`spam`, `abuse`, `spoiler`, `other`) ve detay gönderir.<br>2. Sistem aynı hedef için açık ikinci şikâyeti `409` ile engeller.<br>3. Moderatör panelden açık şikâyetleri görüntüler (`GET /api/moderation/reports`).<br>4. Moderatör `PUT /api/moderation/reports/<id>/resolve` ile incelemeyi gizler (`hidden`), listeyi gizliye alır/siler veya şikâyeti reddeder (`dismissed`). |

---

## 5. Fonksiyonel Gereksinimler (FR)

| Kod | Modül | Gereksinim Tanımı | API / Tablo Karşılığı |
| :--- | :--- | :--- | :--- |
| **FR-01** | Auth | Kullanıcı benzersiz `username` (`^[a-z0-9_]{3,30}$`), `email` ve en az 8 karakterli şifreyle kayıt olabilmelidir. | `POST /api/auth/register` (`users`) |
| **FR-02** | Auth | Kullanıcı `username` veya `email` ile oturum açabilmeli; askıya alınmış (`suspended`) hesaplar engellenmelidir (`403`). | `POST /api/auth/login` (`users`) |
| **FR-03** | Auth | Oturum açmış kullanıcı profil bilgilerini görüntüleyebilmeli, `display_name` ve `bio` alanlarını güncelleyebilmelidir. | `GET/PUT /api/auth/profile` |
| **FR-04** | Auth/RBAC | Askıya alınan kullanıcının aktif oturumu da korunan uç noktalarda reddedilmelidir (`403`). | `permissions.py` (`login_required`, `role_required`) |
| **FR-05** | Filmler | Kullanıcı film adına göre TMDB üzerinde sayfalama destekli arama yapabilmelidir. | `GET /api/movies/search` |
| **FR-06** | Filmler | Sistem popüler ve en yüksek puanlı filmleri TMDB'den listeleyebilmelidir. | `GET /api/movies/popular`, `/top-rated` |
| **FR-07** | Filmler | Film detayı istendiğinde yerel DB'de yoksa TMDB'den çekilerek `movies`, `genres`, `actors`, `movie_cast` tablolarına kaydedilmelidir. | `GET /api/movies/<tmdb_id>` (`movie_sync.py`) |
| **FR-08** | Puanlama | Üye bir filme 1–10 arası tam sayı puan verebilmeli ve mevcut puanını güncelleyebilmelidir (tekil `(user_id, movie_id)`). | `PUT /api/movies/<tmdb_id>/rating` (`ratings`) |
| **FR-09** | Puanlama | Üye verdiği puanı silebilmeli; yerel ortalama puan yalnızca `ratings` tablosundan hesaplanmalıdır. | `DELETE /api/movies/<tmdb_id>/rating`, `movie_rating_stats` |
| **FR-10** | İnceleme | Üye film başına bir inceleme yazabilmeli (`<= 10000` karakter) ve `contains_spoiler` bayrağını işaretleyebilmelidir. | `POST /api/movies/<tmdb_id>/reviews` (`reviews`) |
| **FR-11** | İnceleme | Üye yalnızca kendi incelemesini güncelleyebilmeli veya silebilmelidir; gizlenen (`hidden`) incelemeler listelenmemelidir. | `PUT/DELETE /api/reviews/<review_id>` |
| **FR-12** | Listeler | Üye izleme listesine (`watchlist`) film ekleyip çıkarabilmeli ve listesini görüntüleyebilmelidir. | `GET/POST/DELETE /api/watchlist...` |
| **FR-13** | Listeler | Üye `public` veya `private` özel listeler oluşturabilmeli, güncelleyebilmeli, silebilmeli ve film ekleyip çıkarabilmelidir. | `/api/lists...` (`user_lists`, `list_items`) |
| **FR-14** | Listeler | Özel (`private`) listelere sahibi dışındaki kullanıcıların erişimi `403` ile engellenmelidir; `public` listeler toplulukta gezilebilmelidir. | `GET /api/lists/<id>`, `GET /api/lists/public` |
| **FR-15** | Sosyal | Kullanıcılar diğer aktif üyeleri arayabilmeli, herkese açık profillerini inceleyebilmeli ve takip edip bırakabilmelidir. | `GET /api/social/users...`, `POST/DELETE /api/social/follow/<id>` |
| **FR-16** | Sosyal | Giriş yapmış üye takip ettiği kullanıcıların puan, inceleme, liste ve takip olaylarını `activity_events` görünümü üzerinden akışta görebilmelidir. | `GET /api/social/feed` (`activity_events`) |
| **FR-17** | Şikâyet | Üye kendi içeriği dışındaki yayındaki bir incelemeyi veya herkese açık listeyi şikâyet edebilmelidir; aynı hedefe mükerrer açık şikâyet `409` ile reddedilir. | `POST /api/reports` (`reports`) |
| **FR-18** | Moderasyon | Moderatör ve yönetici şikâyetleri duruma göre filtreleyebilmeli; incelemeyi gizleyebilmeli, listeyi gizliye alabilmeli/silebilmeli veya şikâyeti reddedebilmelidir. | `GET /api/moderation/reports`, `PUT .../resolve` |
| **FR-19** | Yönetici | Yalnızca yönetici (`admin`) kullanıcı listesini görebilmeli, kullanıcı rolünü değiştirebilmeli ve hesabı askıya alıp aktifleştirebilmelidir. | `GET /api/moderation/users`, `PUT /api/moderation/users/<id>` |

---

## 6. Fonksiyonel Olmayan Gereksinimler (NFR)

1. **Performans:** Arama (`pg_trgm` GIN indeksi `idx_movies_title_trgm`), film detay ve akış sorguları normal ağ koşullarında 2 saniyenin altında yanıt vermelidir. Bağlantı yönetimi `psycopg2.pool.ThreadedConnectionPool` ile sağlanır.
2. **Güvenlik:** Parolalar `werkzeug.security` (`pbkdf2:sha256`) ile özetlenir; tüm SQL sorguları parametreli (`%s`) olarak çalıştırılır; HTML çıktıları istemci tarafında `escapeHtml` ile XSS'e karşı korunur; RBAC ve `account_status` her korumalı istekte veritabanından doğrulanır.
3. **Veri Bütünlüğü:** Tüm kısıtlamalar (`CHECK`, `UNIQUE`, `FOREIGN KEY ... ON DELETE CASCADE`, `set_updated_at` tetikleyicileri) doğrudan PostgreSQL şemasında (`database/schema.sql`) zorlanır.
4. **Kullanılabilirlik:** Spoiler işaretli incelemeler varsayılan olarak bulanık gösterilir; mobil ve masaüstü ekranlara duyarlı (`responsive`) siyah–inci beyazı–armut vurgulu arayüz sunulur.

---

## 7. Kısıtlar ve Varsayımlar
* Harici film görselleri ve metin verileri TMDB v3 API üzerinden çekildiği için geçerli bir `TMDB_API_KEY` gereklidir.
* Veritabanı olarak PostgreSQL 15+ (`pg_trgm` eklentisi destekli) kullanılmaktadır.
* Yerel film ortalama puanı (`movie_rating_stats`) TMDB puanından bağımsız olarak yalnızca platform içi `ratings` kayıtlarından hesaplanır.
