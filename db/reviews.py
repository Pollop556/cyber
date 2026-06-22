# db/reviews.py
from sqlalchemy import text
from database import get_conn, parse_dt


def get_reviews(page: int = 1, per_page: int = 6) -> tuple[list[dict], int]:
    with get_conn() as con:
        total = con.execute(text("SELECT COUNT(*) FROM reviews")).scalar()
        offset = (page - 1) * per_page
        rows = con.execute(text("""
            SELECT r.id, r.user_id, u.username, u.avatar, r.rating, r.text, r.created_at
            FROM reviews r
            JOIN users u ON u.id = r.user_id
            ORDER BY r.created_at DESC
            LIMIT :limit OFFSET :offset
        """), {"limit": per_page, "offset": offset}).fetchall()
    return [
        {"id": r.id, "user_id": r.user_id, "username": r.username, "avatar": r.avatar,
         "rating": r.rating, "text": r.text, "created_at": parse_dt(r.created_at)}
        for r in rows
    ], total


def add_review(user_id: int, rating: int, text_: str) -> None:
    with get_conn() as con:
        con.execute(text("""
            INSERT INTO reviews (user_id, rating, text)
            VALUES (:user_id, :rating, :text)
        """), {"user_id": user_id, "rating": rating, "text": text_})
        con.commit()


def user_already_reviewed(user_id: int) -> bool:
    with get_conn() as con:
        count = con.execute(
            text("SELECT COUNT(*) FROM reviews WHERE user_id = :user_id"),
            {"user_id": user_id}
        ).scalar()
    return count > 0


def get_leaderboard(limit: int = 10) -> list[dict]:
    with get_conn() as con:
        rows = con.execute(text("""
            SELECT u.id, u.username, u.avatar, u.country,
                   COUNT(*) AS wins,
                   SUM(COALESCE(g.prize, 0)) AS total_prize
            FROM game_history g
            JOIN users u ON u.id = g.user_id
            WHERE g.result = 'win'
            GROUP BY u.id, u.username, u.avatar, u.country
            ORDER BY wins DESC, total_prize DESC
            LIMIT :limit
        """), {"limit": limit}).fetchall()
    return [
        {"rank": i + 1, "id": r.id, "username": r.username, "avatar": r.avatar,
         "country": r.country, "wins": r.wins, "total_prize": r.total_prize}
        for i, r in enumerate(rows)
    ]


def add_contact_request(name: str, contact_type: str, contact_val: str, message: str) -> None:
    with get_conn() as con:
        con.execute(text("""
            INSERT INTO contact_requests (name, contact_type, contact_val, message)
            VALUES (:name, :contact_type, :contact_val, :message)
        """), {
            "name": name, "contact_type": contact_type,
            "contact_val": contact_val, "message": message,
        })
        con.commit()


def get_all_contact_requests() -> list[dict]:
    with get_conn() as con:
        rows = con.execute(text("""
            SELECT id, name, contact_type, contact_val, message, created_at
            FROM contact_requests ORDER BY created_at DESC
        """)).fetchall()
    return [
        {"id": r.id, "name": r.name, "contact_type": r.contact_type,
         "contact_val": r.contact_val, "message": r.message,
         "created_at": parse_dt(r.created_at)}
        for r in rows
    ]
