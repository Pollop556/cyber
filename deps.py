# deps.py — общие зависимости: сессия, текущий пользователь, flash
from fastapi import Request, Response
from fastapi.templating import Jinja2Templates
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

from config import settings
import db.users as users_db

templates = Jinja2Templates(directory="templates")
signer = URLSafeTimedSerializer(settings.secret_key)


# ===== СЕССИЯ =====

def get_session(request: Request) -> dict:
    raw = request.cookies.get(settings.session_cookie)
    if not raw:
        return {}
    try:
        return signer.loads(raw, max_age=settings.session_max_age)
    except (BadSignature, SignatureExpired):
        return {}


def set_session(response: Response, data: dict):
    signed = signer.dumps(data)
    response.set_cookie(
        key=settings.session_cookie,
        value=signed,
        max_age=settings.session_max_age,
        httponly=True,
        samesite="lax",
    )


def clear_session(response: Response):
    response.delete_cookie(settings.session_cookie)


# ===== ТЕКУЩИЙ ПОЛЬЗОВАТЕЛЬ =====

def get_current_user(request: Request) -> dict | None:
    session = get_session(request)
    user_id = session.get("user_id")
    if not user_id:
        return None
    return users_db.get_user_by_id(int(user_id))


def require_admin(request: Request) -> dict | None:
    user = get_current_user(request)
    if not user or not user.get("is_admin"):
        return None
    return user


# ===== FLASH-СООБЩЕНИЯ =====

def flash(response: Response, request: Request, message: str, category: str = "info"):
    session = get_session(request)
    flashes = session.get("_flashes", [])
    flashes.append({"category": category, "message": message})
    session["_flashes"] = flashes
    set_session(response, session)


# ===== РЕНДЕР ШАБЛОНА =====

def tmpl(request: Request, template: str, ctx: dict):
    """Рендерит шаблон с пользователем и flash-сообщениями."""
    user = get_current_user(request)
    session = get_session(request)
    flashes = session.pop("_flashes", [])

    html_response = templates.TemplateResponse(template, {
        "request": request,
        "user":    user,
        "flashes": flashes,
        **ctx,
    })

    set_session(html_response, session)
    return html_response
