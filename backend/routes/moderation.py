from flask import Blueprint, jsonify, request, session
from psycopg2.errors import UniqueViolation

from backend.db import get_db_cursor
from backend.routes.permissions import login_required, role_required

moderation_bp = Blueprint("moderation", __name__)
reports_bp = Blueprint("reports", __name__)

VALID_REASONS = ("spam", "abuse", "spoiler", "other")
VALID_ACTIONS = ("none", "hide_review", "privatize_list", "delete_list")


# Kullanıcı şikâyet gönderme (inceleme veya herkese açık liste)
@reports_bp.route("/reports", methods=["POST"])
@login_required
def create_report():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Geçersiz istek."}), 400

    review_id = data.get("review_id")
    list_id = data.get("list_id")
    reason = data.get("reason")
    details = data.get("details")

    has_review = review_id is not None
    has_list = list_id is not None
    if has_review == has_list:
        return jsonify({"error": "İnceleme (review_id) veya liste (list_id) alanlarından tam biri belirtilmelidir."}), 400

    if has_review and (isinstance(review_id, bool) or not isinstance(review_id, int) or review_id <= 0):
        return jsonify({"error": "Geçerli bir review_id belirtilmelidir."}), 400

    if has_list and (isinstance(list_id, bool) or not isinstance(list_id, int) or list_id <= 0):
        return jsonify({"error": "Geçerli bir list_id belirtilmelidir."}), 400

    if not isinstance(reason, str) or reason not in VALID_REASONS:
        return jsonify({"error": "Şikâyet sebebi spam, abuse, spoiler veya other olmalıdır."}), 400

    if details is not None:
        if not isinstance(details, str):
            return jsonify({"error": "Açıklama metin olmalıdır."}), 400
        details = details.strip() or None
        if details and len(details) > 2000:
            return jsonify({"error": "Açıklama en fazla 2000 karakter olabilir."}), 400

    reporter_id = session["user_id"]

    try:
        with get_db_cursor(commit=True) as cursor:
            if has_review:
                cursor.execute(
                    "SELECT review_id, user_id, status FROM reviews WHERE review_id = %s",
                    (review_id,),
                )
                target = cursor.fetchone()
                if not target or target["status"] != "published":
                    return jsonify({"error": "Şikâyet edilecek yayında inceleme bulunamadı."}), 404
                if target["user_id"] == reporter_id:
                    return jsonify({"error": "Kendi incelemenizi şikâyet edemezsiniz."}), 400
            else:
                cursor.execute(
                    "SELECT list_id, user_id, visibility FROM user_lists WHERE list_id = %s",
                    (list_id,),
                )
                target = cursor.fetchone()
                if not target or target["visibility"] != "public":
                    return jsonify({"error": "Şikâyet edilecek herkese açık liste bulunamadı."}), 404
                if target["user_id"] == reporter_id:
                    return jsonify({"error": "Kendi listenizi şikâyet edemezsiniz."}), 400

            cursor.execute(
                """
                INSERT INTO reports (reporter_id, review_id, list_id, reason, details)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING report_id, reporter_id, review_id, list_id, reason, details, status, created_at
                """,
                (reporter_id, review_id, list_id, reason, details),
            )
            report = dict(cursor.fetchone())

        return jsonify({
            "message": "Şikâyetiniz moderasyon ekibine iletildi.",
            "report": report,
        }), 201
    except UniqueViolation:
        return jsonify({"error": "Bu içerik için zaten açık bir şikâyetiniz bulunuyor."}), 409
    except Exception:
        return jsonify({"error": "Şikâyet gönderilemedi."}), 500


# Şikâyetleri görüntüleme (varsayılan: open; ?status=open|resolved|dismissed|all)
@moderation_bp.route("/reports", methods=["GET"])
@role_required("moderator", "admin")
def get_reports():
    status_filter = (request.args.get("status") or "open").strip().lower()
    if status_filter not in ("open", "resolved", "dismissed", "all"):
        return jsonify({"error": "Geçersiz durum filtresi."}), 400

    where_clause = "" if status_filter == "all" else "WHERE r.status = %s"
    params = () if status_filter == "all" else (status_filter,)

    try:
        with get_db_cursor() as cursor:
            cursor.execute(
                f"""
                SELECT
                    r.report_id,
                    r.reporter_id,
                    reporter.username AS reporter_username,
                    r.review_id,
                    rev.body AS review_body,
                    rev.status AS review_status,
                    rev_author.username AS review_author_username,
                    m.title AS movie_title,
                    m.tmdb_id AS movie_tmdb_id,
                    r.list_id,
                    ul.name AS list_name,
                    ul.visibility AS list_visibility,
                    ul_owner.username AS list_owner_username,
                    r.reason,
                    r.details,
                    r.status,
                    r.resolved_by,
                    resolver.username AS resolved_by_username,
                    r.resolved_at,
                    r.created_at
                FROM reports r
                JOIN users reporter ON reporter.user_id = r.reporter_id
                LEFT JOIN reviews rev ON rev.review_id = r.review_id
                LEFT JOIN users rev_author ON rev_author.user_id = rev.user_id
                LEFT JOIN movies m ON m.movie_id = rev.movie_id
                LEFT JOIN user_lists ul ON ul.list_id = r.list_id
                LEFT JOIN users ul_owner ON ul_owner.user_id = ul.user_id
                LEFT JOIN users resolver ON resolver.user_id = r.resolved_by
                {where_clause}
                ORDER BY
                    CASE WHEN r.status = 'open' THEN 0 ELSE 1 END,
                    r.created_at ASC
                """,
                params,
            )

            reports = cursor.fetchall()

        return jsonify({
            "reports": [dict(report) for report in reports]
        }), 200

    except Exception:
        return jsonify({
            "error": "Şikâyetler alınamadı."
        }), 500


# Şikâyeti sonuçlandırma veya reddetme (ve gerekirse içeriği gizleme / silme)
@moderation_bp.route("/reports/<int:report_id>/resolve", methods=["PUT"])
@role_required("moderator", "admin")
def resolve_report(report_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "error": "Geçersiz istek."
        }), 400

    status = data.get("status")
    action = data.get("action")
    moderation_reason = data.get("moderation_reason")

    if not isinstance(status, str) or status not in ("resolved", "dismissed"):
        return jsonify({
            "error": "Durum resolved veya dismissed olmalıdır."
        }), 400

    if action is not None and (not isinstance(action, str) or action not in VALID_ACTIONS):
        return jsonify({
            "error": "Geçersiz moderasyon aksiyonu."
        }), 400

    if moderation_reason is not None:
        if not isinstance(moderation_reason, str):
            return jsonify({"error": "Moderasyon nedeni metin olmalıdır."}), 400
        moderation_reason = moderation_reason.strip() or None

    moderator_id = session["user_id"]

    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                """
                SELECT report_id, review_id, list_id
                FROM reports
                WHERE report_id = %s AND status = 'open'
                """,
                (report_id,),
            )
            existing = cursor.fetchone()
            if existing is None:
                return jsonify({
                    "error": "Şikâyet bulunamadı veya daha önce sonuçlandırıldı."
                }), 404

            effective_action = action
            if status == "resolved" and effective_action is None and existing["review_id"]:
                effective_action = "hide_review"

            if status == "resolved":
                if effective_action == "delete_list" and existing["list_id"]:
                    cursor.execute(
                        "DELETE FROM user_lists WHERE list_id = %s",
                        (existing["list_id"],),
                    )
                    return jsonify({
                        "message": "Liste silindi ve ilgili şikâyetler kapatıldı.",
                        "action": "delete_list",
                    }), 200

                if effective_action == "hide_review" and existing["review_id"]:
                    cursor.execute(
                        """
                        UPDATE reviews
                        SET status = 'hidden',
                            moderated_by = %s,
                            moderated_at = CURRENT_TIMESTAMP,
                            moderation_reason = COALESCE(%s, moderation_reason)
                        WHERE review_id = %s
                        """,
                        (moderator_id, moderation_reason, existing["review_id"]),
                    )
                elif effective_action == "privatize_list" and existing["list_id"]:
                    cursor.execute(
                        """
                        UPDATE user_lists
                        SET visibility = 'private'
                        WHERE list_id = %s
                        """,
                        (existing["list_id"],),
                    )

            cursor.execute(
                """
                UPDATE reports
                SET status = %s,
                    resolved_by = %s,
                    resolved_at = CURRENT_TIMESTAMP
                WHERE report_id = %s
                  AND status = 'open'
                RETURNING report_id, status, resolved_by, resolved_at
                """,
                (status, moderator_id, report_id),
            )

            report = cursor.fetchone()

        return jsonify({
            "message": "Şikâyet başarıyla sonuçlandırıldı.",
            "action": effective_action or "none",
            "report": dict(report) if report else None,
        }), 200

    except Exception:
        return jsonify({
            "error": "Şikâyet sonuçlandırılırken hata oluştu."
        }), 500


# Yönetici: Kullanıcı listesi
@moderation_bp.route("/users", methods=["GET"])
@role_required("admin")
def list_users():
    try:
        with get_db_cursor() as cursor:
            cursor.execute(
                """
                SELECT user_id, username, email, display_name, role, account_status, created_at
                FROM users
                ORDER BY created_at DESC
                """
            )
            users = [dict(row) for row in cursor.fetchall()]

        return jsonify({"users": users}), 200
    except Exception:
        return jsonify({"error": "Kullanıcı listesi alınamadı."}), 500


# Yönetici: Kullanıcı rolü veya hesap durumunu güncelleme
@moderation_bp.route("/users/<int:target_user_id>", methods=["PUT"])
@role_required("admin")
def update_user_admin(target_user_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Geçersiz istek."}), 400

    new_role = data.get("role")
    new_status = data.get("account_status")

    if new_role is None and new_status is None:
        return jsonify({"error": "Güncellenecek role veya account_status belirtilmelidir."}), 400

    if new_role is not None and new_role not in ("member", "moderator", "admin"):
        return jsonify({"error": "Rol member, moderator veya admin olmalıdır."}), 400

    if new_status is not None and new_status not in ("active", "suspended"):
        return jsonify({"error": "Hesap durumu active veya suspended olmalıdır."}), 400

    if target_user_id == session["user_id"]:
        if new_status == "suspended":
            return jsonify({"error": "Kendi hesabınızı askıya alamazsınız."}), 400
        if new_role is not None and new_role != "admin":
            return jsonify({"error": "Kendi yönetici rolünüzü düşüremezsiniz."}), 400

    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                "SELECT role, account_status FROM users WHERE user_id = %s",
                (target_user_id,),
            )
            existing = cursor.fetchone()
            if not existing:
                return jsonify({"error": "Kullanıcı bulunamadı."}), 404

            cursor.execute(
                """
                UPDATE users
                SET role = %s,
                    account_status = %s
                WHERE user_id = %s
                RETURNING user_id, username, email, display_name, role, account_status, updated_at
                """,
                (
                    new_role if new_role is not None else existing["role"],
                    new_status if new_status is not None else existing["account_status"],
                    target_user_id,
                ),
            )
            updated = dict(cursor.fetchone())

        return jsonify({
            "message": "Kullanıcı bilgileri güncellendi.",
            "user": updated,
        }), 200
    except Exception:
        return jsonify({"error": "Kullanıcı güncellenemedi."}), 500
