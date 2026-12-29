import asyncpg

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..db import get_pool
from ..deps import get_current_user

router = APIRouter(prefix="/partnerships", tags=["partnerships"])


class ProposeIn(BaseModel):
    lobby_id: int
    partner_id: int
    checkup_period: str = "1_day"


class AcceptIn(BaseModel):
    checkup_period: str = "1_day"


# Лента анкет для подбора напарника: активные пользователи (кроме меня)
@router.get("/feed")
async def feed(user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT u.user_id, u.login, u.rating, p.first_name, p.last_name, p.avatar_url, p.about,
                   array_agg(DISTINCT c.name) FILTER (WHERE c.name IS NOT NULL) AS categories,
                   count(DISTINCT g.goal_id) AS goals_total,
                   count(DISTINCT g.goal_id) FILTER (WHERE g.status = 'completed') AS goals_completed
            FROM users u
            LEFT JOIN profiles p ON p.user_id = u.user_id
            LEFT JOIN goals g ON g.user_id = u.user_id
            LEFT JOIN goal_categories c ON c.category_id = g.category_id
            WHERE u.is_active AND u.user_id <> $1
            GROUP BY u.user_id, u.login, u.rating, p.first_name, p.last_name, p.avatar_url, p.about
            ORDER BY u.rating DESC
            """,
            user["user_id"],
        )
    return [dict(r) for r in rows]


@router.get("")
async def list_mine(user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT p.partnership_id, p.lobby_id, l.name AS lobby_name,
                   p.user_id, u.login AS user_login,
                   p.partner_id, pu.login AS partner_login,
                   p.checkup_period::text AS checkup_period,
                   p.next_checkup_at, p.status::text AS status, p.created_at
            FROM partnerships p
            JOIN lobbies l ON l.lobby_id = p.lobby_id
            JOIN users u ON u.user_id = p.user_id
            JOIN users pu ON pu.user_id = p.partner_id
            WHERE p.user_id = $1 OR p.partner_id = $1
            ORDER BY p.created_at DESC
            """,
            user["user_id"],
        )
    return [dict(r) for r in rows]


@router.post("")
async def propose(data: ProposeIn, user: dict = Depends(get_current_user)):
    if data.partner_id == user["user_id"]:
        raise HTTPException(status_code=400, detail="Нельзя стать напарником самому себе")
    pool = await get_pool()
    async with pool.acquire() as conn:
        # оба должны быть участниками лобби
        both = await conn.fetchval(
            """
            SELECT (
                SELECT count(*) FROM lobby_members WHERE lobby_id=$1 AND user_id=$2
            ) + (
                SELECT count(*) FROM lobby_members WHERE lobby_id=$1 AND user_id=$3
            )
            """,
            data.lobby_id,
            user["user_id"],
            data.partner_id,
        )
        if both != 2:
            raise HTTPException(status_code=400, detail="Оба пользователя должны состоять в лобби")
        try:
            row = await conn.fetchrow(
                """
                INSERT INTO partnerships (lobby_id, user_id, partner_id, checkup_period, status)
                VALUES ($1, $2, $3, $4::checkup_period, 'invited')
                RETURNING partnership_id, lobby_id, user_id, partner_id,
                          checkup_period::text AS checkup_period, next_checkup_at,
                          status::text AS status, created_at
                """,
                data.lobby_id,
                user["user_id"],
                data.partner_id,
                data.checkup_period,
            )
        except asyncpg.UniqueViolationError:
            raise HTTPException(status_code=409, detail="Напарничество уже существует")
    return dict(row)


@router.post("/{partnership_id}/accept")
async def accept(partnership_id: int, data: AcceptIn, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        # принять может только напарник (partner_id)
        p = await conn.fetchrow(
            "SELECT * FROM partnerships WHERE partnership_id=$1 AND partner_id=$2",
            partnership_id,
            user["user_id"],
        )
        if p is None:
            raise HTTPException(status_code=404, detail="Приглашение не найдено")
        row = await conn.fetchrow(
            """
            UPDATE partnerships SET
                status = 'active',
                checkup_period = $2::checkup_period,
                next_checkup_at = now() + make_interval(days => split_part($2::text, '_', 1)::int)
            WHERE partnership_id = $1
            RETURNING partnership_id, lobby_id, user_id, partner_id,
                      checkup_period::text AS checkup_period, next_checkup_at,
                      status::text AS status, created_at
            """,
            partnership_id,
            data.checkup_period,
        )
    return dict(row)


@router.post("/{partnership_id}/decline")
async def decline(partnership_id: int, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        res = await conn.execute(
            """
            UPDATE partnerships SET status = 'ended'
            WHERE partnership_id = $1 AND (user_id = $2 OR partner_id = $2)
            """,
            partnership_id,
            user["user_id"],
        )
    if res == "UPDATE 0":
        raise HTTPException(status_code=404, detail="Напарничество не найдено")
    return {"ok": True}
