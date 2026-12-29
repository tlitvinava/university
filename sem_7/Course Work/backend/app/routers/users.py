from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..db import get_pool
from ..deps import get_current_user

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me/profile")
async def get_profile(user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT * FROM profiles WHERE user_id = $1", user["user_id"]
        )
    return dict(row) if row else {}


class ProfileIn(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    avatar_url: str | None = None
    about: str | None = None
    timezone: str | None = None


@router.put("/me/profile")
async def update_profile(data: ProfileIn, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO profiles (user_id, first_name, last_name, avatar_url, about, timezone)
            VALUES ($1, $2, $3, $4, $5, COALESCE($6, 'Europe/Minsk'))
            ON CONFLICT (user_id) DO UPDATE SET
                first_name = COALESCE($2, profiles.first_name),
                last_name  = COALESCE($3, profiles.last_name),
                avatar_url = COALESCE($4, profiles.avatar_url),
                about      = COALESCE($5, profiles.about),
                timezone   = COALESCE($6, profiles.timezone)
            """,
            user["user_id"],
            data.first_name,
            data.last_name,
            data.avatar_url,
            data.about,
            data.timezone,
        )
        row = await conn.fetchrow(
            "SELECT * FROM profiles WHERE user_id = $1", user["user_id"]
        )
    return dict(row)


@router.get("/leaderboard")
async def leaderboard(limit: int = 20):
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT u.user_id, u.login, u.rating, p.first_name, p.last_name, p.avatar_url
            FROM users u
            LEFT JOIN profiles p ON p.user_id = u.user_id
            WHERE u.is_active
            ORDER BY u.rating DESC, u.user_id
            LIMIT $1
            """,
            limit,
        )
    return [dict(r) for r in rows]


@router.get("/me/rating")
async def my_rating(user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        total = await conn.fetchval(
            "SELECT rating FROM users WHERE user_id = $1", user["user_id"]
        )
        events = await conn.fetch(
            """
            SELECT rating_event_id, delta, reason::text AS reason, created_at
            FROM rating_events
            WHERE user_id = $1
            ORDER BY created_at DESC
            """,
            user["user_id"],
        )
    return {"rating": total, "events": [dict(e) for e in events]}


@router.get("/me/cups")
async def my_cups(user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT c.cup_id, c.title, c.awarded_at, c.roadmap_id, g.title AS goal_title
            FROM cups c
            JOIN roadmaps r ON r.roadmap_id = c.roadmap_id
            JOIN goals g ON g.goal_id = r.goal_id
            WHERE g.user_id = $1
            ORDER BY c.awarded_at DESC
            """,
            user["user_id"],
        )
    return [dict(r) for r in rows]
