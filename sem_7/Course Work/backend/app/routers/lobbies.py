from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..db import get_pool
from ..deps import get_current_user

router = APIRouter(prefix="/lobbies", tags=["lobbies"])


class LobbyIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    mode: str = "team"  # solo | team
    goal_id: int | None = None


class JoinIn(BaseModel):
    invite_code: str
    goal_id: int | None = None


@router.post("")
async def create_lobby(data: LobbyIn, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            row = await conn.fetchrow(
                """
                INSERT INTO lobbies (owner_id, name, mode)
                VALUES ($1, $2, $3::lobby_mode)
                RETURNING lobby_id, owner_id, name, mode::text AS mode, invite_code, created_at
                """,
                user["user_id"],
                data.name,
                data.mode,
            )
            await conn.execute(
                "INSERT INTO lobby_members (lobby_id, user_id, goal_id) VALUES ($1, $2, $3)",
                row["lobby_id"],
                user["user_id"],
                data.goal_id,
            )
    row = dict(row)
    row["invite_code"] = str(row["invite_code"])
    return row


@router.get("")
async def list_lobbies(user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT l.lobby_id, l.owner_id, l.name, l.mode::text AS mode, l.invite_code,
                   l.created_at, lm.goal_id, (l.owner_id = $1) AS is_owner
            FROM lobbies l
            JOIN lobby_members lm ON lm.lobby_id = l.lobby_id AND lm.user_id = $1
            ORDER BY l.created_at DESC
            """,
            user["user_id"],
        )
    result = []
    for r in rows:
        d = dict(r)
        d["invite_code"] = str(d["invite_code"])
        result.append(d)
    return result


@router.post("/join")
async def join_lobby(data: JoinIn, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        async with conn.transaction():
            l = await conn.fetchrow(
                "SELECT lobby_id, owner_id, name, mode::text AS mode, invite_code, created_at "
                "FROM lobbies WHERE invite_code::text = $1",
                data.invite_code,
            )
            if l is None:
                raise HTTPException(status_code=404, detail="Лобби не найдено")
            await conn.execute(
                """
                INSERT INTO lobby_members (lobby_id, user_id, goal_id)
                VALUES ($1, $2, $3)
                ON CONFLICT (lobby_id, user_id) DO NOTHING
                """,
                l["lobby_id"],
                user["user_id"],
                data.goal_id,
            )
    d = dict(l)
    d["invite_code"] = str(d["invite_code"])
    return d


@router.get("/{lobby_id}/members")
async def members(lobby_id: int, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        is_member = await conn.fetchval(
            "SELECT EXISTS (SELECT 1 FROM lobby_members WHERE lobby_id=$1 AND user_id=$2)",
            lobby_id,
            user["user_id"],
        )
        if not is_member and user["role"] != "admin":
            raise HTTPException(status_code=403, detail="Нет доступа")
        rows = await conn.fetch(
            """
            SELECT u.user_id, u.login, u.rating, p.first_name, p.last_name, p.avatar_url,
                   lm.joined_at, lm.goal_id
            FROM lobby_members lm
            JOIN users u ON u.user_id = lm.user_id
            LEFT JOIN profiles p ON p.user_id = u.user_id
            WHERE lm.lobby_id = $1
            ORDER BY lm.joined_at
            """,
            lobby_id,
        )
    return [dict(r) for r in rows]
