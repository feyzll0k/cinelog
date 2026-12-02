"""
TMDB Toplu Veri Aktarım Scripti (SCRUM-18)

TMDB API'sinden tüm resmi türleri, popüler filmleri ve en yüksek puanlı filmleri
çekerek yerel PostgreSQL veritabanına (genres, movies, movie_genres, actors, movie_cast)
kaydeder.

Kullanım (sanal ortam aktifken):
    python scripts/seed_tmdb.py
    python scripts/seed_tmdb.py --pages 2
"""
import argparse
import os
import sys

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.db import get_db_cursor
from backend.services.movie_sync import sync_movie_to_db
from backend.services.tmdb import get_genres, get_popular_movies, get_top_rated_movies


def sync_all_genres() -> int:
    """TMDB üzerindeki tüm resmi film türlerini genres tablosuna kaydeder."""
    genres = get_genres()
    if not genres:
        return 0

    with get_db_cursor(commit=True) as cursor:
        for genre in genres:
            tmdb_id = genre.get("id")
            name = (genre.get("name") or "").strip()
            if not tmdb_id or not name:
                continue
            cursor.execute(
                """
                INSERT INTO genres (tmdb_id, name)
                VALUES (%s, %s)
                ON CONFLICT (tmdb_id) DO UPDATE SET name = EXCLUDED.name
                """,
                (tmdb_id, name),
            )
    return len(genres)


def collect_tmdb_ids(pages: int) -> list:
    """Popüler ve en yüksek puanlı sayfalardan benzersiz TMDB film ID'lerini toplar."""
    seen = set()
    ordered_ids = []

    for page in range(1, pages + 1):
        for fetcher in (get_popular_movies, get_top_rated_movies):
            data = fetcher(page=page) or {}
            for item in data.get("results", []):
                tmdb_id = item.get("id")
                if tmdb_id and tmdb_id not in seen:
                    seen.add(tmdb_id)
                    ordered_ids.append(tmdb_id)

    return ordered_ids


def main():
    parser = argparse.ArgumentParser(description="TMDB'den filmleri ve türleri toplu olarak DB'ye aktarır.")
    parser.add_argument("--pages", type=int, default=1, help="Popüler/En iyi listelerinden çekilecek sayfa sayısı (varsayılan: 1)")
    args = parser.parse_args()
    pages = max(1, args.pages)

    print("=" * 60)
    print("🎬 CINELOG - TMDB TOPLU VERİ AKTARIMI (SCRUM-18)")
    print("=" * 60)

    genre_count = sync_all_genres()
    print(f"✅ {genre_count} film türü senkronize edildi.")

    tmdb_ids = collect_tmdb_ids(pages)
    print(f"📦 {len(tmdb_ids)} benzersiz film bulundu ({pages} sayfa). Aktarım başlıyor...\n")

    success = 0
    failed = 0
    for idx, tmdb_id in enumerate(tmdb_ids, start=1):
        try:
            movie_id = sync_movie_to_db(tmdb_id)
            success += 1
            print(f"  [{idx}/{len(tmdb_ids)}] TMDB:{tmdb_id} -> yerel movie_id:{movie_id}")
        except Exception as exc:
            failed += 1
            print(f"  [{idx}/{len(tmdb_ids)}] ⚠️ TMDB:{tmdb_id} atlandı ({exc})")

    print("\n" + "=" * 60)
    print(f"🎉 Aktarım tamamlandı! Başarılı: {success}, Hatalı: {failed}")
    print("=" * 60)


if __name__ == "__main__":
    main()
