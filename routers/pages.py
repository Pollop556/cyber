# routers/pages.py
import math
from fastapi import APIRouter, Request, Form, Query
from fastapi.responses import HTMLResponse, RedirectResponse

from deps import tmpl, get_current_user, get_session, set_session
import db.users as users_db
import db.reviews as reviews_db
import db.tournaments as tours_db

router = APIRouter()

PER_PAGE = 6


@router.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return tmpl(request, "index.html", {})


TOURS_PER_PAGE = 9


@router.get("/tournaments", response_class=HTMLResponse)
async def tournaments(
    request: Request,
    page:   int = Query(1, ge=1),
    game:   str = Query(""),
    mode:   str = Query(""),
    status: str = Query(""),
    search: str = Query(""),
):
    tour_list, total = tours_db.get_tournaments_page(
        page=page, per_page=TOURS_PER_PAGE,
        game=game, mode=mode, status=status, search=search,
    )
    total_pages = max(1, math.ceil(total / TOURS_PER_PAGE))
    return tmpl(request, "tournaments.html", {
        "tour_list":     tour_list,
        "total":         total,
        "page":          page,
        "total_pages":   total_pages,
        "filter_game":   game,
        "filter_mode":   mode,
        "filter_status": status,
        "filter_search": search,
    })


@router.get("/tournaments/{tournament_id}", response_class=HTMLResponse)
async def tournament_detail(request: Request, tournament_id: int):
    tour = tours_db.get_tournament_with_creator(tournament_id)
    if not tour:
        return RedirectResponse(url="/tournaments", status_code=302)
    return tmpl(request, "tournament_detail.html", {"tour": tour})


@router.get("/how-it-works", response_class=HTMLResponse)
async def how_it_works(request: Request):
    return tmpl(request, "how-it-works.html", {})


@router.get("/leaders", response_class=HTMLResponse)
async def leaders(request: Request):
    leaderboard = reviews_db.get_leaderboard(limit=10)
    return tmpl(request, "leaders.html", {"leaderboard": leaderboard})


@router.get("/rules", response_class=HTMLResponse)
async def rules(request: Request):
    return tmpl(request, "rules.html", {})


@router.get("/privacy", response_class=HTMLResponse)
async def privacy(request: Request):
    return tmpl(request, "privacy.html", {})


@router.get("/reviews", response_class=HTMLResponse)
async def reviews(request: Request, page: int = 1):
    review_list, total = reviews_db.get_reviews(page=page, per_page=PER_PAGE)
    total_pages = max(1, math.ceil(total / PER_PAGE))
    user = get_current_user(request)
    already_reviewed = reviews_db.user_already_reviewed(user["id"]) if user else False
    return tmpl(request, "reviews.html", {
        "review_list":      review_list,
        "total":            total,
        "page":             page,
        "total_pages":      total_pages,
        "already_reviewed": already_reviewed,
    })


@router.post("/reviews", response_class=HTMLResponse)
async def reviews_post(
    request: Request,
    rating:  int = Form(...),
    text:    str = Form(...),
):
    user = get_current_user(request)
    response = RedirectResponse(url="/reviews", status_code=303)
    if not user:
        session = get_session(request)
        session["_flashes"] = [{"category": "warning", "message": "Войдите через Steam, чтобы оставить отзыв"}]
        set_session(response, session)
        return response
    if reviews_db.user_already_reviewed(user["id"]):
        session = get_session(request)
        session["_flashes"] = [{"category": "warning", "message": "Вы уже оставили отзыв"}]
        set_session(response, session)
        return response
    rating = max(1, min(5, rating))
    text = text.strip()[:1000]
    if text:
        reviews_db.add_review(user["id"], rating, text_=text)
        session = get_session(request)
        session["_flashes"] = [{"category": "success", "message": "Спасибо за ваш отзыв!"}]
        set_session(response, session)
    return response


@router.get("/contact", response_class=HTMLResponse)
async def contact(request: Request):
    return tmpl(request, "contact.html", {})


@router.post("/contact", response_class=HTMLResponse)
async def contact_post(
    request:      Request,
    name:         str = Form(...),
    contact_type: str = Form(...),
    contact_val:  str = Form(...),
    message:      str = Form(...),
):
    response = RedirectResponse(url="/contact", status_code=303)
    name        = name.strip()[:128]
    contact_val = contact_val.strip()[:256]
    message     = message.strip()[:2000]
    if name and contact_val and message and contact_type in ("email", "telegram", "vk", "discord", "phone"):
        reviews_db.add_contact_request(name, contact_type, contact_val, message)
        session = get_session(request)
        session["_flashes"] = [{"category": "success", "message": "Сообщение отправлено! Мы свяжемся с вами в ближайшее время."}]
        set_session(response, session)
    else:
        session = get_session(request)
        session["_flashes"] = [{"category": "danger", "message": "Пожалуйста, заполните все поля корректно"}]
        set_session(response, session)
    return response


@router.get("/profile", response_class=HTMLResponse)
async def profile(request: Request):
    user = get_current_user(request)
    if not user:
        return RedirectResponse(url="/", status_code=302)
    if user.get("is_admin"):
        return RedirectResponse(url="/admin", status_code=302)
    game_history  = users_db.get_game_history(user["id"])
    registrations = users_db.get_registrations(user["id"])
    transactions  = users_db.get_transactions(user["id"])
    return tmpl(request, "profile.html", {
        "game_history":  game_history,
        "registrations": registrations,
        "transactions":  transactions,
    })
