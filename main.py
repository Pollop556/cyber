# main.py
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

import database as db
from routers import auth, pages, admin


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Запуск
    print("🚀 Запуск приложения...")
    db.init_db()
    yield
    # Остановка
    print("🛑 Остановка приложения...")


app = FastAPI(title="CyberArena", lifespan=lifespan)

app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(auth.router)
app.include_router(pages.router)
app.include_router(admin.router)