# db/users.py
from sqlalchemy import text
from database import get_conn, parse_dt


def _row_to_user(row) -> dict:
    return {
        "id":          row.id,
        "steam_id":    row.steam_id,
        "username":    row.username,
        "avatar":      row.avatar,
        "profile_url": row.profile_url,
        "country":     row.country,
        "balance":     row.balance,
        "is_admin":    bool(row.is_admin),
        "created_at":  parse_dt(row.created_at),
    }


def get_user_by_id(user_id: int) -> dict | None:
    with get_conn() as con:
        row = con.execute(
            text("SELECT * FROM users WHERE id = :id"),
            {"id": user_id}
        ).fetchone()
    return _row_to_user(row) if row else None


def get_user_by_steam_id(steam_id: str) -> dict | None:
    with get_conn() as con:
        row = con.execute(
            text("SELECT * FROM users WHERE steam_id = :steam_id"),
            {"steam_id": steam_id}
        ).fetchone()
    return _row_to_user(row) if row else None


def upsert_user(steam_id: str, username: str, avatar: str,
                profile_url: str, country: str) -> dict:
    with get_conn() as con:
        existing = con.execute(
            text("SELECT id FROM users WHERE steam_id = :steam_id"),
            {"steam_id": steam_id}
        ).fetchone()

        if existing:
            con.execute(text("""
                UPDATE users
                SET username = :username, avatar = :avatar,
                    profile_url = :profile_url, country = :country
                WHERE steam_id = :steam_id
            """), {
                "username": username, "avatar": avatar,
                "profile_url": profile_url, "country": country,
                "steam_id": steam_id,
            })
            user_id = existing.id
        else:
            con.execute(text("""
                INSERT INTO users (steam_id, username, avatar, profile_url, country)
                VALUES (:steam_id, :username, :avatar, :profile_url, :country)
            """), {
                "steam_id": steam_id, "username": username, "avatar": avatar,
                "profile_url": profile_url, "country": country,
            })
            user_id = con.execute(
                text("SELECT id FROM users WHERE steam_id = :steam_id"),
                {"steam_id": steam_id}
            ).fetchone().id

        con.commit()

    return get_user_by_id(user_id)


def get_all_users(page: int = 1, per_page: int = 20) -> tuple[list[dict], int]:
    with get_conn() as con:
        total = con.execute(text("SELECT COUNT(*) FROM users")).scalar()
        offset = (page - 1) * per_page
        rows = con.execute(text("""
            SELECT id, steam_id, username, avatar, profile_url, country,
                   balance, is_admin, created_at
            FROM users ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """), {"limit": per_page, "offset": offset}).fetchall()
    return [_row_to_user(r) for r in rows], total


def get_all_admins() -> list[dict]:
    with get_conn() as con:
        rows = con.execute(text("""
            SELECT id, steam_id, username, avatar, profile_url, country,
                   balance, is_admin, created_at
            FROM users WHERE is_admin = 1 ORDER BY username
        """)).fetchall()
    return [_row_to_user(r) for r in rows]


def grant_admin(steam_id: str) -> dict | None:
    with get_conn() as con:
        row = con.execute(
            text("SELECT id FROM users WHERE steam_id = :steam_id"),
            {"steam_id": steam_id}
        ).fetchone()
        if not row:
            return None
        con.execute(
            text("UPDATE users SET is_admin = 1 WHERE steam_id = :steam_id"),
            {"steam_id": steam_id}
        )
        con.commit()
        user_id = row.id
    return get_user_by_id(user_id)


def revoke_admin(user_id: int) -> None:
    with get_conn() as con:
        con.execute(
            text("UPDATE users SET is_admin = 0 WHERE id = :id"),
            {"id": user_id}
        )
        con.commit()


def get_game_history(user_id: int) -> list[dict]:
    with get_conn() as con:
        rows = con.execute(text("""
            SELECT id, user_id, game_name, tournament_name, result, prize, played_at
            FROM game_history WHERE user_id = :user_id ORDER BY played_at DESC
        """), {"user_id": user_id}).fetchall()
    return [
        {"id": r.id, "user_id": r.user_id, "game_name": r.game_name,
         "tournament_name": r.tournament_name, "result": r.result,
         "prize": r.prize, "played_at": parse_dt(r.played_at)}
        for r in rows
    ]


def get_registrations(user_id: int) -> list[dict]:
    with get_conn() as con:
        rows = con.execute(text("""
            SELECT id, user_id, tournament_name, game_name, status, registered_at
            FROM tournament_registrations WHERE user_id = :user_id
            ORDER BY registered_at DESC
        """), {"user_id": user_id}).fetchall()
    return [
        {"id": r.id, "user_id": r.user_id, "tournament_name": r.tournament_name,
         "game_name": r.game_name, "status": r.status,
         "registered_at": parse_dt(r.registered_at)}
        for r in rows
    ]


def get_transactions(user_id: int) -> list[dict]:
    with get_conn() as con:
        rows = con.execute(text("""
            SELECT id, user_id, amount, transaction_type, description, created_at
            FROM transactions WHERE user_id = :user_id ORDER BY created_at DESC
        """), {"user_id": user_id}).fetchall()
    return [
        {"id": r.id, "user_id": r.user_id, "amount": r.amount,
         "transaction_type": r.transaction_type, "description": r.description,
         "created_at": parse_dt(r.created_at)}
        for r in rows
    ]
