# routers/auth.py
import httpx
from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse

from config import settings
from deps import get_session, set_session, clear_session, flash
import db.users as users_db

router = APIRouter()


async def fetch_steam_profile(steam_id: str) -> dict | None:
    url = (
        "http://api.steampowered.com/ISteamUser/GetPlayerSummaries/v0002/"
        f"?key={settings.steam_api_key}&steamids={steam_id}"
    )
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(url)
            data = resp.json()
        players = data.get("response", {}).get("players", [])
        if players:
            p = players[0]
            return {
                "steam_id":    steam_id,
                "username":    p.get("personaname", "Unknown"),
                "avatar":      p.get("avatarfull", ""),
                "profile_url": p.get("profileurl", ""),
                "country":     p.get("loccountrycode", ""),
            }
    except Exception as e:
        print(f"[Steam API] Error: {e}")
    return None


@router.get("/login")
async def login(request: Request):
    return_to = str(request.base_url).rstrip("/") + "/callback"
    realm     = str(request.base_url).rstrip("/")
    steam_url = (
        "https://steamcommunity.com/openid/login"
        "?openid.ns=http://specs.openid.net/auth/2.0"
        "&openid.mode=checkid_setup"
        f"&openid.return_to={return_to}"
        f"&openid.realm={realm}"
        "&openid.identity=http://specs.openid.net/auth/2.0/identifier_select"
        "&openid.claimed_id=http://specs.openid.net/auth/2.0/identifier_select"
    )
    return RedirectResponse(url=steam_url, status_code=302)


@router.get("/callback")
async def callback(request: Request):
    params = dict(request.query_params)

    if params.get("openid.mode") == "cancel":
        response = RedirectResponse(url="/", status_code=302)
        flash(response, request, "Авторизация отменена", "warning")
        return response

    claimed_id = params.get("openid.claimed_id", "")
    if not claimed_id:
        response = RedirectResponse(url="/", status_code=302)
        flash(response, request, "Ошибка авторизации", "danger")
        return response

    steam_id = claimed_id.split("/")[-1]
    profile_data = await fetch_steam_profile(steam_id)

    if not profile_data:
        response = RedirectResponse(url="/", status_code=302)
        flash(response, request, "Не удалось получить данные из Steam", "danger")
        return response

    user = users_db.upsert_user(
        steam_id    = profile_data["steam_id"],
        username    = profile_data["username"],
        avatar      = profile_data["avatar"],
        profile_url = profile_data["profile_url"],
        country     = profile_data["country"],
    )

    response = RedirectResponse(url="/profile", status_code=302)
    session_data = get_session(request)
    session_data["user_id"] = user["id"]
    session_data["_flashes"] = [
        {"category": "success", "message": f"Добро пожаловать, {user['username']}!"}
    ]
    set_session(response, session_data)
    return response


@router.get("/logout")
async def logout(request: Request):
    from deps import get_current_user
    user = get_current_user(request)
    response = RedirectResponse(url="/", status_code=302)
    if user:
        session_data = {"_flashes": [{"category": "info", "message": "Вы вышли из аккаунта"}]}
        set_session(response, session_data)
    else:
        clear_session(response)
    return response
