-- CineLog Örnek (Seed) Verisi | SCRUM-18
-- Tüm demo hesapların şifresi: CineLog123! (pbkdf2:sha256)
-- İdempotenttir: Birden fazla kez çalıştırıldığında mevcut kayıtları bozmaz.

BEGIN;
SET LOCAL search_path TO public;

-- 1. Örnek Kullanıcılar (admin, moderator, member)
INSERT INTO users (username, email, password_hash, display_name, bio, role, account_status)
VALUES
    (
        'admin',
        'admin@cinelog.local',
        'pbkdf2:sha256:1000000$pE3MWF4ghmxTeTqD$774acde0f0f1d3bf3eed12aaff1f9a109001f664460c004868a2da605b677705',
        'Sistem Yöneticisi',
        'CineLog platform yöneticisi.',
        'admin',
        'active'
    ),
    (
        'mod_feyza',
        'feyza@cinelog.local',
        'pbkdf2:sha256:1000000$pE3MWF4ghmxTeTqD$774acde0f0f1d3bf3eed12aaff1f9a109001f664460c004868a2da605b677705',
        'Feyzanur Lök',
        'Moderatör ve bilim kurgu tutkunu.',
        'moderator',
        'active'
    ),
    (
        'muratcan',
        'muratcan@cinelog.local',
        'pbkdf2:sha256:1000000$pE3MWF4ghmxTeTqD$774acde0f0f1d3bf3eed12aaff1f9a109001f664460c004868a2da605b677705',
        'Muratcan Asarkaya',
        'Veritabanı mimarisi ve klasik sinema.',
        'member',
        'active'
    ),
    (
        'sidrah',
        'sidrah@cinelog.local',
        'pbkdf2:sha256:1000000$pE3MWF4ghmxTeTqD$774acde0f0f1d3bf3eed12aaff1f9a109001f664460c004868a2da605b677705',
        'Sidrah Süleyman',
        'Psikolojik gerilim ve dünya sineması.',
        'member',
        'active'
    ),
    (
        'bilal',
        'bilal@cinelog.local',
        'pbkdf2:sha256:1000000$pE3MWF4ghmxTeTqD$774acde0f0f1d3bf3eed12aaff1f9a109001f664460c004868a2da605b677705',
        'Bilal Hoser',
        'Görsel yönetmenlik ve siberpunk sever.',
        'member',
        'active'
    ),
    (
        'dogukan',
        'dogukan@cinelog.local',
        'pbkdf2:sha256:1000000$pE3MWF4ghmxTeTqD$774acde0f0f1d3bf3eed12aaff1f9a109001f664460c004868a2da605b677705',
        'Doğukan Karakışlak',
        'Detaycı eleştirmen ve aksiyon meraklısı.',
        'member',
        'active'
    )
ON CONFLICT (username) DO NOTHING;

-- 2. Temel Film Türleri (TMDB ID'leri ile uyumlu)
INSERT INTO genres (tmdb_id, name)
VALUES
    (28, 'Aksiyon'),
    (12, 'Macera'),
    (18, 'Dram'),
    (80, 'Suç'),
    (53, 'Gerilim'),
    (878, 'Bilim-Kurgu')
ON CONFLICT (tmdb_id) DO NOTHING;

-- 3. Örnek Filmler (Çevrimdışı ortamda da test edilebilmesi için)
INSERT INTO movies (
    tmdb_id, title, original_title, overview,
    release_date, runtime_minutes, original_language,
    poster_path, tmdb_vote_average, tmdb_vote_count, tmdb_synced_at
)
VALUES
    (
        27205,
        'Başlangıç',
        'Inception',
        'Dom Cobb çok yetenekli bir hırsızdır. Uzmanlık alanı, zihnin en savunmasız olduğu rüya görme anında bilinçaltının derinliklerindeki değerli sırları çekip çıkarmaktır.',
        '2010-07-15', 148, 'en',
        '/9gk7adHYeDvHkCSEqAvQNLV5Uge.jpg', 8.367, 36000, CURRENT_TIMESTAMP
    ),
    (
        157336,
        'Yıldızlararası',
        'Interstellar',
        'Dünya''nın kuraklık ve kıtlıkla yok oluşun eşiğine geldiği bir gelecekte, eski bir NASA pilotu insanlık için yeni bir yuva bulmak üzere solucan deliğinden geçer.',
        '2014-11-05', 169, 'en',
        '/xbiycuc84TrieEWwkkuH2hoEa9S.jpg', 8.440, 35000, CURRENT_TIMESTAMP
    ),
    (
        603,
        'Matrix',
        'The Matrix',
        'Bir bilgisayar programcısı olan Thomas Anderson, gerçek dünyanın aslında makineler tarafından oluşturulmuş bir simülasyon olduğunu keşfeder.',
        '1999-03-31', 136, 'en',
        '/f89U3ADr1oiB1s9GkdPOEpXUk5H.jpg', 8.216, 25000, CURRENT_TIMESTAMP
    ),
    (
        496243,
        'Parazit',
        'Gisaengchung',
        'Yoksul Kim ailesinin tüm üyeleri, varlıklı Park ailesinin evine tek tek sızarak beklenmedik bir olaylar zincirini başlatır.',
        '2019-05-30', 132, 'ko',
        '/7IiTTgloJzvGI1TAYymCfbfl3vT.jpg', 8.508, 18000, CURRENT_TIMESTAMP
    ),
    (
        155,
        'Kara Şövalye',
        'The Dark Knight',
        'Batman, Teğmen Gordon ve Savcı Harvey Dent, Gotham sokaklarını suçtan temizlemeye çalışırken Joker şehri kaosa sürükler.',
        '2008-07-16', 152, 'en',
        '/qJ2tW6WMUDux911r6m7haRef0WH.jpg', 8.516, 32000, CURRENT_TIMESTAMP
    )
ON CONFLICT (tmdb_id) DO NOTHING;

-- Film - Tür İlişkileri
INSERT INTO movie_genres (movie_id, genre_id)
SELECT m.movie_id, g.genre_id
FROM (VALUES
    (27205, 28), (27205, 878), (27205, 12),
    (157336, 12), (157336, 18), (157336, 878),
    (603, 28), (603, 878),
    (496243, 18), (496243, 53),
    (155, 28), (155, 80), (155, 18)
) AS pairs(m_tmdb, g_tmdb)
JOIN movies m ON m.tmdb_id = pairs.m_tmdb
JOIN genres g ON g.tmdb_id = pairs.g_tmdb
ON CONFLICT DO NOTHING;

-- 4. Örnek Puanlamalar (1-10)
INSERT INTO ratings (user_id, movie_id, score)
SELECT u.user_id, m.movie_id, v.score
FROM (VALUES
    ('mod_feyza', 27205, 9),
    ('mod_feyza', 157336, 10),
    ('muratcan', 27205, 8),
    ('muratcan', 603, 9),
    ('sidrah', 496243, 10),
    ('sidrah', 157336, 9),
    ('bilal', 603, 10),
    ('bilal', 155, 9),
    ('dogukan', 155, 10),
    ('dogukan', 27205, 9)
) AS v(uname, tmdb_id, score)
JOIN users u ON u.username = v.uname
JOIN movies m ON m.tmdb_id = v.tmdb_id
ON CONFLICT (user_id, movie_id) DO NOTHING;

-- 5. Örnek İncelemeler (Spoilerlı ve spoilersız)
INSERT INTO reviews (user_id, movie_id, body, contains_spoiler, status)
SELECT u.user_id, m.movie_id, v.body, v.contains_spoiler, 'published'
FROM (VALUES
    (
        'mod_feyza',
        157336,
        'Hans Zimmer''ın müzikleri ve zaman genişlemesi sahneleri sinema tarihinin zirvelerinden biri.',
        FALSE
    ),
    (
        'sidrah',
        496243,
        'Sınıf ayrımını hem kara mizah hem de gerilimle kusursuz işliyor. Bodrum katındaki gizli sığınak sahnesi filmin tüm tonunu bir anda değiştiriyor.',
        TRUE
    ),
    (
        'bilal',
        603,
        'Renk paleti, aksiyon koreografisi ve felsefi alt metniyle yıllar geçse de eskimeyen bir başyapıt.',
        FALSE
    ),
    (
        'dogukan',
        155,
        'Heath Ledger''ın Joker performansı tek başına filmi unutulmaz kılıyor. Kurgu temposu hiç düşmüyor.',
        FALSE
    ),
    (
        'muratcan',
        27205,
        'Finaldeki topacın dönüp durduğu son sahne hala tartışılıyor; bence Cobb artık rüyada değil, çocuklarına kavuşuyor.',
        TRUE
    )
) AS v(uname, tmdb_id, body, contains_spoiler)
JOIN users u ON u.username = v.uname
JOIN movies m ON m.tmdb_id = v.tmdb_id
ON CONFLICT (user_id, movie_id) DO NOTHING;

-- 6. İzleme Listeleri (Watchlist)
INSERT INTO watchlist (user_id, movie_id)
SELECT u.user_id, m.movie_id
FROM (VALUES
    ('mod_feyza', 496243),
    ('mod_feyza', 603),
    ('muratcan', 155),
    ('sidrah', 27205),
    ('bilal', 157336)
) AS v(uname, tmdb_id)
JOIN users u ON u.username = v.uname
JOIN movies m ON m.tmdb_id = v.tmdb_id
ON CONFLICT DO NOTHING;

-- 7. Özel Kullanıcı Listeleri (Public ve Private)
INSERT INTO user_lists (user_id, name, description, visibility)
SELECT u.user_id, v.list_name, v.list_desc, v.visibility
FROM (VALUES
    ('mod_feyza', 'Bilim Kurgu Başyapıtları', 'Zihin açan uzay ve zaman filmleri.', 'public'),
    ('sidrah', 'Oscar ve Festival Favorileri', 'Mutlaka izlenmesi gereken ödüllü yapımlar.', 'public'),
    ('bilal', 'Karanlık Atmosfer Arşivi', 'Kişisel izleme notlarım için gizli liste.', 'private')
) AS v(uname, list_name, list_desc, visibility)
JOIN users u ON u.username = v.uname
WHERE NOT EXISTS (
    SELECT 1 FROM user_lists ul
    WHERE ul.user_id = u.user_id AND ul.name = v.list_name
);

-- Özel Liste Öğeleri
INSERT INTO list_items (list_id, movie_id)
SELECT ul.list_id, m.movie_id
FROM (VALUES
    ('mod_feyza', 'Bilim Kurgu Başyapıtları', 27205),
    ('mod_feyza', 'Bilim Kurgu Başyapıtları', 157336),
    ('mod_feyza', 'Bilim Kurgu Başyapıtları', 603),
    ('sidrah', 'Oscar ve Festival Favorileri', 496243),
    ('sidrah', 'Oscar ve Festival Favorileri', 155),
    ('bilal', 'Karanlık Atmosfer Arşivi', 155),
    ('bilal', 'Karanlık Atmosfer Arşivi', 603)
) AS v(uname, list_name, tmdb_id)
JOIN users u ON u.username = v.uname
JOIN user_lists ul ON ul.user_id = u.user_id AND ul.name = v.list_name
JOIN movies m ON m.tmdb_id = v.tmdb_id
ON CONFLICT DO NOTHING;

-- 8. Takip İlişkileri (Follows)
INSERT INTO follows (follower_id, followed_id)
SELECT f1.user_id, f2.user_id
FROM (VALUES
    ('mod_feyza', 'sidrah'),
    ('mod_feyza', 'bilal'),
    ('mod_feyza', 'muratcan'),
    ('sidrah', 'mod_feyza'),
    ('sidrah', 'dogukan'),
    ('bilal', 'mod_feyza'),
    ('dogukan', 'muratcan')
) AS v(follower_uname, followed_uname)
JOIN users f1 ON f1.username = v.follower_uname
JOIN users f2 ON f2.username = v.followed_uname
ON CONFLICT DO NOTHING;

-- 9. Örnek Açık Şikayetler (Moderatör Paneli Testi İçin)
INSERT INTO reports (reporter_id, review_id, reason, details, status)
SELECT rep.user_id, rev.review_id, 'spoiler', 'Final sahnesiyle ilgili spoiler etiketi konulmuş ama yine de incelenebilir.', 'open'
FROM users rep
JOIN users author ON author.username = 'muratcan'
JOIN movies m ON m.tmdb_id = 27205
JOIN reviews rev ON rev.user_id = author.user_id AND rev.movie_id = m.movie_id
WHERE rep.username = 'dogukan'
  AND NOT EXISTS (
      SELECT 1 FROM reports r
      WHERE r.reporter_id = rep.user_id AND r.review_id = rev.review_id AND r.status = 'open'
  );

INSERT INTO reports (reporter_id, list_id, reason, details, status)
SELECT rep.user_id, ul.list_id, 'other', 'Liste açıklaması kontrol talebi (örnek açık şikayet).', 'open'
FROM users rep
JOIN users owner ON owner.username = 'sidrah'
JOIN user_lists ul ON ul.user_id = owner.user_id AND ul.name = 'Oscar ve Festival Favorileri'
WHERE rep.username = 'bilal'
  AND NOT EXISTS (
      SELECT 1 FROM reports r
      WHERE r.reporter_id = rep.user_id AND r.list_id = ul.list_id AND r.status = 'open'
  );

COMMIT;
