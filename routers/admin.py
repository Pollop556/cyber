# routers/admin.py
import math
import os
import uuid
from fastapi import APIRouter, Request, Form, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse

from deps import tmpl, require_admin, get_session, set_session
import db.users as users_db
import db.tournaments as tours_db
import db.reviews as reviews_db

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "static", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_MODES = {
    "Dota 2": ["1vs1 Solo Mid", "3vs3", "5vs5", "Mini-Game"],
    "CS2":    ["1vs1 Solo Mid", "3vs3", "5vs5", "Mini-Game"],
}

router = APIRouter(prefix="/admin")


@router.get("", response_class=HTMLResponse)
async def admin_dashboard(request: Request):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/", status_code=302)
    stats = tours_db.get_admin_stats()
    tournaments = tours_db.get_all_tournaments()
    return tmpl(request, "admin.html", {
        "tab": "dashboard",
        "stats": stats,
        "tournaments": tournaments,
    })


@router.get("/users", response_class=HTMLResponse)
async def admin_users(request: Request, page: int = 1):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/", status_code=302)
    users, total = users_db.get_all_users(page=page, per_page=20)
    total_pages = max(1, math.ceil(total / 20))
    return tmpl(request, "admin.html", {
        "tab": "users",
        "users": users,
        "total_users": total,
        "page": page,
        "total_pages": total_pages,
    })


@router.post("/users/{user_id}/revoke", response_class=HTMLResponse)
async def admin_revoke(request: Request, user_id: int):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/", status_code=302)
    if user_id != user["id"]:
        users_db.revoke_admin(user_id)
    return RedirectResponse(url="/admin/users", status_code=303)


@router.get("/tournaments", response_class=HTMLResponse)
async def admin_tournaments(request: Request):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/", status_code=302)
    tournaments = tours_db.get_all_tournaments()
    admins = users_db.get_all_admins()
    return tmpl(request, "admin.html", {
        "tab": "tournaments",
        "tournaments": tournaments,
        "admins": admins,
    })


@router.post("/tournaments/create", response_class=HTMLResponse)
async def admin_tournament_create(
    request:     Request,
    title:       str        = Form(...),
    game:        str        = Form(...),
    mode:        str        = Form(...),
    host:        str        = Form(""),
    start_date:  str        = Form(""),
    description: str        = Form(""),
    image:       UploadFile = File(None),
):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/", status_code=302)

    # Валидация игры и режима
    allowed_games = list(ALLOWED_MODES.keys())
    if game not in allowed_games:
        game = allowed_games[0]
    if mode not in ALLOWED_MODES.get(game, []):
        mode = ALLOWED_MODES[game][0]

    # Парсим дату
    from datetime import datetime
    sd = None
    if start_date:
        try:
            sd = datetime.fromisoformat(start_date)
        except ValueError:
            pass

    # Сохраняем изображение
    image_path: str | None = None
    if image and image.filename:
        ext = os.path.splitext(image.filename)[-1].lower()
        if ext in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
            filename = f"{uuid.uuid4().hex}{ext}"
            dest = os.path.join(UPLOAD_DIR, filename)
            content = await image.read()
            with open(dest, "wb") as f:
                f.write(content)
            image_path = f"/static/uploads/{filename}"

    tours_db.create_tournament(
        title=title.strip()[:200],
        game=game,
        mode=mode,
        image=image_path,
        host=host.strip()[:128],
        start_date=sd,
        description=description.strip()[:2000],
        created_by=user["id"],
    )
    response = RedirectResponse(url="/admin/tournaments", status_code=303)
    session = get_session(request)
    session["_flashes"] = [{"category": "success", "message": f"Турнир «{title}» создан!"}]
    set_session(response, session)
    return response


@router.post("/tournaments/{tournament_id}/status", response_class=HTMLResponse)
async def admin_tournament_status(
    request: Request,
    tournament_id: int,
    status: str = Form(...),
):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/", status_code=302)
    if status in ("upcoming", "active", "finished", "cancelled"):
        tours_db.update_tournament_status(tournament_id, status)
    return RedirectResponse(url="/admin/tournaments", status_code=303)


@router.post("/tournaments/{tournament_id}/delete", response_class=HTMLResponse)
async def admin_tournament_delete(request: Request, tournament_id: int):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/", status_code=302)
    tours_db.delete_tournament(tournament_id)
    return RedirectResponse(url="/admin/tournaments", status_code=303)


@router.get("/reviews", response_class=HTMLResponse)
async def admin_reviews(request: Request):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/", status_code=302)
    return tmpl(request, "admin.html", {"tab": "reviews"})


@router.get("/withdrawals", response_class=HTMLResponse)
async def admin_withdrawals(request: Request):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/", status_code=302)
    return tmpl(request, "admin.html", {"tab": "withdrawals"})


@router.get("/logs", response_class=HTMLResponse)
async def admin_logs(request: Request):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/", status_code=302)
    return tmpl(request, "admin.html", {"tab": "logs"})


@router.get("/settings", response_class=HTMLResponse)
async def admin_settings(request: Request):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/", status_code=302)
    return tmpl(request, "admin.html", {"tab": "settings"})


@router.get("/contacts", response_class=HTMLResponse)
async def admin_contacts(request: Request):
    user = require_admin(request)
    if not user:
        return RedirectResponse(url="/", status_code=302)
    contacts = reviews_db.get_all_contact_requests()
    return tmpl(request, "admin.html", {
        "tab": "contacts",
        "contacts": contacts,
    })
