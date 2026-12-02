# CineLog — UML ve BPMN Diyagramları

**Jira Epik / Görev:** `SCRUM-15` / `SCRUM-30`  
**Modelleme Aracı Notu:** Aşağıdaki diyagramlar Modelio standartlarına (UML 2.5 & BPMN 2.0) birebir uyumlu olacak şekilde Mermaid formatında belgelenmiştir.

---

## 1. Sınıf Diyagramı (Class Diagram)

Veritabanı şeması (`database/schema.sql`) ve Flask servis/rota katmanına karşılık gelen çekirdek alan modeli:

```mermaid
classDiagram
    class User {
        +BigInt user_id
        +String username
        +String email
        +String password_hash
        +String display_name
        +Text bio
        +String avatar_url
        +String role
        +String account_status
        +DateTime created_at
        +register()
        +login()
        +updateProfile()
    }

    class Movie {
        +BigInt movie_id
        +Int tmdb_id
        +String title
        +String original_title
        +Text overview
        +Date release_date
        +SmallInt runtime_minutes
        +String poster_path
        +Numeric tmdb_vote_average
        +DateTime tmdb_synced_at
        +syncFromTMDB()
    }

    class Genre {
        +BigInt genre_id
        +Int tmdb_id
        +String name
    }

    class Actor {
        +BigInt actor_id
        +Int tmdb_id
        +String name
        +String profile_path
    }

    class MovieCast {
        +BigInt cast_id
        +String tmdb_credit_id
        +String character_name
        +Int cast_order
    }

    class Rating {
        +BigInt user_id
        +BigInt movie_id
        +SmallInt score
        +DateTime created_at
        +DateTime updated_at
    }

    class Review {
        +BigInt review_id
        +Text body
        +Boolean contains_spoiler
        +String status
        +BigInt moderated_by
        +DateTime moderated_at
        +Text moderation_reason
        +DateTime created_at
    }

    class Watchlist {
        +BigInt user_id
        +BigInt movie_id
        +DateTime added_at
    }

    class UserList {
        +BigInt list_id
        +String name
        +Text description
        +String visibility
        +DateTime created_at
    }

    class Follow {
        +BigInt follower_id
        +BigInt followed_id
        +DateTime created_at
    }

    class Report {
        +BigInt report_id
        +String reason
        +Text details
        +String status
        +BigInt resolved_by
        +DateTime resolved_at
        +DateTime created_at
    }

    User "1" --> "0..*" Rating : gives
    Movie "1" --> "0..*" Rating : receives
    User "1" --> "0..*" Review : writes
    Movie "1" --> "0..*" Review : has
    User "1" --> "0..*" Watchlist : maintains
    Movie "1" --> "0..*" Watchlist : in
    User "1" --> "0..*" UserList : owns
    UserList "0..*" --> "0..*" Movie : contains
    Movie "0..*" --> "0..*" Genre : belongs to
    Movie "1" --> "0..*" MovieCast : features
    Actor "1" --> "0..*" MovieCast : plays
    User "1" --> "0..*" Follow : follows
    User "1" --> "0..*" Report : submits
    Review "0..1" <-- "0..*" Report : targets
    UserList "0..1" <-- "0..*" Report : targets
```

---

## 2. Sıralama Diyagramları (Sequence Diagrams)

### 2.1 Kullanıcı Kayıt ve Giriş Akışı

```mermaid
sequenceDiagram
    actor U as "Kullanıcı"
    participant UI as "Frontend SPA"
    participant Auth as "auth_bp (/api/auth)"
    participant DB as "PostgreSQL (users)"

    U->>UI: Kayıt bilgilerini girer (username, email, password)
    UI->>Auth: POST /api/auth/register
    Auth->>Auth: Alan & uzunluk doğrulaması + pbkdf2:sha256 hash
    Auth->>DB: INSERT INTO users (...) RETURNING user_id
    alt Benzersizlik ihlali
        DB-->>Auth: UniqueViolation
        Auth-->>UI: 409 Conflict ("Bu kullanıcı adı veya e-posta kullanılıyor")
    else Başarılı
        DB-->>Auth: user kaydı
        Auth-->>UI: 201 Created
    end

    U->>UI: Giriş bilgilerini girer (identifier, password)
    UI->>Auth: POST /api/auth/login
    Auth->>DB: SELECT ... FROM users WHERE username/email
    alt Şifre hatalı
        Auth-->>UI: 401 Unauthorized
    else account_status == suspended
        Auth-->>UI: 403 Forbidden ("Hesabınız askıya alınmıştır")
    else Başarılı
        Auth->>Auth: session["user_id", "username", "role"] oluşturur
        Auth-->>UI: 200 OK (user JSON)
    end
```

### 2.2 Film Arama ve TMDB Senkronizasyonu (`get_or_sync_movie`)

```mermaid
sequenceDiagram
    actor U as "Kullanıcı"
    participant UI as "Frontend SPA"
    participant Movies as "movies_bp (/api/movies)"
    participant Sync as "movie_sync.py"
    participant TMDB as "TMDB v3 API"
    participant DB as "PostgreSQL"

    U->>UI: Film arar ("Inception")
    UI->>Movies: GET /api/movies/search?q=Inception
    Movies->>TMDB: GET /search/movie
    TMDB-->>Movies: Film listesi JSON
    Movies-->>UI: 200 OK (poster_url ile biçimlendirilmiş)

    U->>UI: Film kartına tıklar (tmdb_id=27205)
    UI->>Movies: GET /api/movies/27205
    Movies->>Sync: get_or_sync_movie(27205)
    Sync->>DB: SELECT * FROM movies LEFT JOIN movie_rating_stats
    alt Yerel DB'de yok
        Sync->>TMDB: GET /movie/27205 & /movie/27205/credits
        TMDB-->>Sync: Detay + Türler + Kadro JSON
        Sync->>DB: UPSERT movies, genres, movie_genres, actors, movie_cast
        DB-->>Sync: movie_id
    end
    Sync-->>Movies: Film detayı + yerel ortalama puan + kadro
    Movies-->>UI: 200 OK (user_rating ve in_watchlist dahil)
```

### 2.3 Puanlama ve İnceleme Yazma Akışı

```mermaid
sequenceDiagram
    actor M as "Üye"
    participant UI as "Film Detay Modalı"
    participant Perm as "permissions.py"
    participant Rev as "reviews_bp"
    participant DB as "PostgreSQL"

    M->>UI: 9/10 puan seçer
    UI->>Rev: PUT /api/movies/27205/rating {score: 9}
    Rev->>Perm: _load_active_user()
    Perm->>DB: SELECT role, account_status FROM users
    DB-->>Perm: active
    Rev->>DB: INSERT INTO ratings ... ON CONFLICT DO UPDATE
    Rev->>DB: SELECT rating_count, average_score FROM movie_rating_stats
    Rev-->>UI: 200 OK (güncel ortalama)

    M->>UI: İnceleme yazar (contains_spoiler = true)
    UI->>Rev: POST /api/movies/27205/reviews
    Rev->>DB: INSERT INTO reviews (user_id, movie_id, body, contains_spoiler)
    DB-->>Rev: review_id
    Rev-->>UI: 201 Created
```

### 2.4 Şikâyet Gönderme ve Moderasyon Karar Akışı

```mermaid
sequenceDiagram
    actor U as "Üye"
    actor Mod as "Moderatör / Yönetici"
    participant API as "reports_bp & moderation_bp"
    participant DB as "PostgreSQL"

    U->>API: POST /api/reports {review_id, reason, details}
    API->>DB: INSERT INTO reports (status='open')
    DB-->>API: report_id
    API-->>U: 201 Created

    Mod->>API: GET /api/moderation/reports?status=open
    API->>DB: SELECT reports JOIN users, reviews, user_lists
    DB-->>API: Açık şikâyet listesi
    API-->>Mod: 200 OK

    Mod->>API: PUT /api/moderation/reports/{id}/resolve {status:'resolved', action:'hide_review'}
    API->>DB: UPDATE reviews SET status='hidden', moderated_by=Mod
    API->>DB: UPDATE reports SET status='resolved', resolved_by=Mod
    DB-->>API: Güncel kayıt
    API-->>Mod: 200 OK
```

---

## 3. Aktivite Diyagramları (Activity Diagrams)

### 3.1 Film Keşfetme, Puanlama ve Liste Akışı

```mermaid
flowchart TD
    Start(["Başla"]) --> Search["Film Ara veya Popüler/En İyiler Listesini Aç"]
    Search --> SelectFilm["Film Kartına Tıkla"]
    SelectFilm --> SyncCheck{"Film Yerel DB'de Var mı?"}
    SyncCheck -- "Hayır" --> SyncTMDB["TMDB'den Çek ve DB'ye Kaydet"]
    SyncCheck -- "Evet" --> ShowDetail["Film Detayını Göster"]
    SyncTMDB --> ShowDetail
    ShowDetail --> AuthCheck{"Üye Oturumu Açık mı?"}
    AuthCheck -- "Hayır" --> ViewOnly["Yorumları Oku / Giriş Yapmaya Yönlendir"]
    AuthCheck -- "Evet" --> MemberAction{"Kullanıcı İşlemi"}
    MemberAction -->|"Puan Ver (1-10)"| SaveRating["ratings Tablosunu Güncelle"]
    MemberAction -->|"İnceleme Yaz"| SaveReview["reviews Tablosuna Kaydet (Spoiler Kontrollü)"]
    MemberAction -->|"Watchlist / Özel Liste"| SaveList["watchlist veya list_items'a Ekle"]
    SaveRating --> End(["Bitiş"])
    SaveReview --> End
    SaveList --> End
    ViewOnly --> End
```

### 3.2 Sosyal Takip ve Akış Oluşturma

```mermaid
flowchart TD
    S(["Sosyal Akış Sekmesi"]) --> Browse["Kullanıcı Rehberinde Ara veya İnceleme Yazarını Seç"]
    Browse --> Follow["Takip Et (POST /api/social/follow/id)"]
    Follow --> StoreFollow["follows Tablosuna Kaydet"]
    StoreFollow --> QueryFeed["activity_events Görünümünü Sorgula"]
    QueryFeed --> FilterFollowed["Takip Edilenlerin Olaylarını Kronolojik Sırala"]
    FilterFollowed --> Render["Keşfet Şeridinde ve Akış Sayfasında Göster"]
```

---

## 4. Durum Diyagramları (State Diagrams)

### 4.1 Şikâyet (`Report.status`) ve İnceleme (`Review.status`) Durum Geçişleri

```mermaid
stateDiagram-v2
    [*] --> open : Üye şikâyet gönderir
    open --> resolved : Moderatör onaylar (hide_review / privatize_list / delete_list)
    open --> dismissed : Moderatör şikâyeti reddeder
    resolved --> [*]
    dismissed --> [*]
```

```mermaid
stateDiagram-v2
    [*] --> published : Üye inceleme yayınlar
    published --> hidden : Moderatör gizler (moderated_by atanır)
    published --> [*] : Yazar incelemeyi siler
    hidden --> [*] : Yazar incelemeyi siler
```

### 4.2 Kullanıcı Hesabı (`User.account_status`) ve Liste Görünürlüğü (`UserList.visibility`)

```mermaid
stateDiagram-v2
    [*] --> active : Yeni kayıt
    active --> suspended : Yönetici hesabı askıya alır (Oturum & giriş engellenir)
    suspended --> active : Yönetici hesabı yeniden aktifleştirir
```

```mermaid
stateDiagram-v2
    [*] --> private : Varsayılan liste oluşturma
    private --> public : Sahibi herkese açık yapar (Akışta görünür)
    public --> private : Sahibi gizler veya moderatör gizliye alır
```

---

## 5. BPMN 2.0 Süreç Diyagramı — Şikâyet ve Moderasyon İş Akışı

```mermaid
flowchart TB
    subgraph LaneMember["Üye (Şikâyetçi)"]
        E1(("Başlangıç:\nUygunsuz İçerik Görülür")) --> T1["Şikâyet Sebebi ve Detay Gir"]
        T1 --> T2["POST /api/reports Gönder"]
    end

    subgraph LaneSystem["CineLog Sistemi"]
        T2 --> G1{"Aynı Hedefte Açık\nŞikâyet Var mı?"}
        G1 -- "Evet (409)" --> E2(("Mükerrer Şikâyet\nReddedilir"))
        G1 -- "Hayır (201)" --> T3["reports Tablosuna 'open'\nOlarak Kaydet"]
    end

    subgraph LaneMod["Moderatör / Yönetici"]
        T3 --> T4["Moderasyon Panelinde\nAçık Şikâyeti İncele"]
        T4 --> G2{"İçerik İhlali\nMevcut mu?"}
        G2 -- "Hayır" --> T5["Şikâyeti Reddet\n(status = dismissed)"]
        G2 -- "Evet (İnceleme)" --> T6["İncelemeyi Gizle\n(status = hidden, resolved)"]
        G2 -- "Evet (Liste)" --> T7["Listeyi Gizliye Al veya Sil\n(resolved)"]
        T5 --> E3(("Süreç Tamamlandı"))
        T6 --> E3
        T7 --> E3
    end
```
