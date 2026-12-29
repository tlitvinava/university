import asyncio
import contextlib

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config, db
from .routers import (
    auth,
    users,
    goals,
    roadmaps,
    tasks,
    reports,
    lobbies,
    partnerships,
    reviews,
    admin,
)


async def checkup_loop() -> None:
    """Фоновая задача: периодически обрабатывает истёкшие чекапы."""
    while True:
        await asyncio.sleep(config.CHECKUP_INTERVAL_MINUTES * 60)
        try:
            pool = await db.get_pool()
            async with pool.acquire() as conn:
                await conn.execute("CALL sp_process_checkups()")
        except Exception as exc:  # noqa: BLE001
            print("checkup loop error:", exc)


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    await db.get_pool()
    task = asyncio.create_task(checkup_loop())
    yield
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task
    await db.close_pool()


app = FastAPI(title="Uply API", version="1.0.0", lifespan=lifespan)

# Для Flutter Web (dev) разрешаем любой origin; в проде ограничить список.
# allow_private_network нужен, чтобы Chrome разрешал запросы
# с dev-сервера Flutter (localhost) к API (127.0.0.1) — иначе блокирует
# по политике Private Network Access.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_private_network=True,
)


@app.get("/health")
async def health():
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(goals.router)
app.include_router(roadmaps.router)
app.include_router(tasks.router)
app.include_router(reports.router)
app.include_router(lobbies.router)
app.include_router(partnerships.router)
app.include_router(reviews.router)
app.include_router(admin.router)
