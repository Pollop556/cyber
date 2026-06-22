# db/tournaments.py
from sqlalchemy import text
from database import get_conn, parse_dt


def _row_to_tournament(row) -> dict:
    return {
        "id":          row.id,
        "title":       row.title,
        "game":        row.game,
        "mode":        row.mode,
        "image":       row.image,
        "status":      row.status,
        "prize_pool":  row.prize_pool,
        "max_players": row.max_players,
        "start_date":  parse_dt(row.start_date),
        "description": row.description,
        "created_by":  row.created_by,
        "created_at":  parse_dt(row.created_at),
        "host":        row.host or "",
    }


def get_all_tournaments() -> list[dict]:
    with get_conn() as con:
        rows = con.execute(text("""
            SELECT id, title, game, mode, image, status, prize_pool, max_players,
                   start_date, description, created_by, created_at,
                   COALESCE(host, '') AS host
            FROM tournaments ORDER BY created_at DESC
        """)).fetchall()
    return [_row_to_tournament(r) for r in rows]


def get_tournaments_page(
    page: int = 1,
    per_page: int = 9,
    game: str = "",
    mode: str = "",
    status: str = "",
    search: str = "",
) -> tuple[list[dict], int]:
    """Возвращает (список, total) с фильтрами, поиском и пагинацией."""
    conditions = []
    params: dict = {}

    if game:
        conditions.append("game = :game")
        params["game"] = game
    if mode:
        conditions.append("mode = :mode")
        params["mode"] = mode
    if status:
        conditions.append("status = :status")
        params["status"] = status
    if search:
        conditions.append("LOWER(title) LIKE :search")
        params["search"] = f"%{search.lower()}%"

    where = ("WHERE " + " AND ".join(conditions)) if conditions else ""

    with get_conn() as con:
        total = con.execute(
            text(f"SELECT COUNT(*) FROM tournaments {where}"), params
        ).scalar()

        offset = (page - 1) * per_page
        rows = con.execute(text(f"""
            SELECT id, title, game, mode, image, status, prize_pool, max_players,
                   start_date, description, created_by, created_at,
                   COALESCE(host, '') AS host
            FROM tournaments {where}
            ORDER BY created_at DESC
            LIMIT :limit OFFSET :offset
        """), {**params, "limit": per_page, "offset": offset}).fetchall()

    return [_row_to_tournament(r) for r in rows], total


def get_tournament_by_id(tournament_id: int) -> dict | None:
    with get_conn() as con:
        row = con.execute(text("""
            SELECT id, title, game, mode, image, status, prize_pool, max_players,
                   start_date, description, created_by, created_at,
                   COALESCE(host, '') AS host
            FROM tournaments WHERE id = :id
        """), {"id": tournament_id}).fetchone()
    return _row_to_tournament(row) if row else None


def get_tournament_with_creator(tournament_id: int) -> dict | None:
    """Возвращает турнир + данные создателя (username, avatar)."""
    with get_conn() as con:
        row = con.execute(text("""
            SELECT t.id, t.title, t.game, t.mode, t.image, t.status, t.prize_pool,
                   t.max_players, t.start_date, t.description, t.created_by, t.created_at,
                   COALESCE(t.host, '') AS host,
                   COALESCE(u.username, 'Администратор') AS creator_name,
                   COALESCE(u.avatar, '') AS creator_avatar,
                   COALESCE(u.steam_id, '') AS creator_steam_id
            FROM tournaments t
            LEFT JOIN users u ON t.created_by = u.id
            WHERE t.id = :id
        """), {"id": tournament_id}).fetchone()

    if not row:
        return None

    t = _row_to_tournament(row)
    t["creator_name"]     = row.creator_name
    t["creator_avatar"]   = row.creator_avatar
    t["creator_steam_id"] = row.creator_steam_id
    return t


def create_tournament(title: str, game: str, mode: str, image: str | None,
                      host: str, start_date, description: str,
                      created_by: int) -> dict:
    with get_conn() as con:
        con.execute(text("""
            INSERT INTO tournaments
                (title, game, mode, image, host, start_date, description, created_by)
            VALUES
                (:title, :game, :mode, :image, :host, :start_date, :description, :created_by)
        """), {
            "title": title, "game": game, "mode": mode, "image": image,
            "host": host, "start_date": start_date,
            "description": description, "created_by": created_by,
        })
        new_id = con.execute(text("SELECT last_insert_rowid()")).scalar()
        con.commit()
    return get_tournament_by_id(new_id)


def update_tournament_status(tournament_id: int, status: str) -> None:
    with get_conn() as con:
        con.execute(
            text("UPDATE tournaments SET status = :status WHERE id = :id"),
            {"status": status, "id": tournament_id}
        )
        con.commit()


def delete_tournament(tournament_id: int) -> None:
    with get_conn() as con:
        con.execute(
            text("DELETE FROM tournaments WHERE id = :id"),
            {"id": tournament_id}
        )
        con.commit()


def get_admin_stats() -> dict:
    with get_conn() as con:
        stats = {
            "users_total":    con.execute(text("SELECT COUNT(*) FROM users")).scalar(),
            "admins_total":   con.execute(text("SELECT COUNT(*) FROM users WHERE is_admin = 1")).scalar(),
            "reviews_total":  con.execute(text("SELECT COUNT(*) FROM reviews")).scalar(),
            "contacts_total": con.execute(text("SELECT COUNT(*) FROM contact_requests")).scalar(),
            "tours_total":    con.execute(text("SELECT COUNT(*) FROM tournaments")).scalar(),
            "games_total":    con.execute(text("SELECT COUNT(*) FROM game_history")).scalar(),
            "wins_total":     con.execute(text("SELECT COUNT(*) FROM game_history WHERE result='win'")).scalar(),
            "prize_total":    con.execute(text("SELECT COALESCE(SUM(prize),0) FROM game_history")).scalar(),
        }
    return stats
