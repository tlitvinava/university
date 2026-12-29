from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..db import get_pool
from ..deps import get_current_user

router = APIRouter(prefix="/goals", tags=["goals"])


@router.get("/categories")
async def categories():
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "SELECT category_id, name FROM goal_categories ORDER BY category_id"
        )
    return [dict(r) for r in rows]


class GoalIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    category_id: int | None = None
    deadline: date | None = None


class GoalPatch(BaseModel):
    title: str | None = None
    description: str | None = None
    category_id: int | None = None
    deadline: date | None = None
    status: str | None = None


@router.post("")
async def create_goal(data: GoalIn, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO goals (user_id, category_id, title, description, deadline)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING goal_id, user_id, category_id, title, description, deadline,
                      status::text AS status, created_at, updated_at
            """,
            user["user_id"],
            data.category_id,
            data.title,
            data.description,
            data.deadline,
        )
    return dict(row)


@router.get("")
async def list_goals(user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT g.goal_id, g.user_id, g.category_id, g.title, g.description, g.deadline,
                   g.status::text AS status, g.created_at, g.updated_at,
                   c.name AS category_name,
                   r.roadmap_id AS active_roadmap_id,
                   COALESCE(latest.roadmap_id, r.roadmap_id) AS latest_roadmap_id,
                   COALESCE(fn_roadmap_progress(COALESCE(latest.roadmap_id, r.roadmap_id)), 0) AS progress
            FROM goals g
            LEFT JOIN goal_categories c ON c.category_id = g.category_id
            LEFT JOIN roadmaps r ON r.goal_id = g.goal_id AND r.status = 'active'
            LEFT JOIN LATERAL (
                SELECT rm.roadmap_id FROM roadmaps rm
                WHERE rm.goal_id = g.goal_id
                ORDER BY rm.generated_at DESC
                LIMIT 1
            ) latest ON true
            WHERE g.user_id = $1
            ORDER BY g.created_at DESC
            """,
            user["user_id"],
        )
    return [dict(r) for r in rows]


async def _get_owned_goal(conn, goal_id: int, user: dict):
    row = await conn.fetchrow(
        "SELECT * FROM goals WHERE goal_id = $1 AND user_id = $2",
        goal_id,
        user["user_id"],
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Цель не найдена")
    return row


@router.get("/{goal_id}")
async def get_goal(goal_id: int, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        goal = await _get_owned_goal(conn, goal_id, user)
        roads = await conn.fetch(
            """
            SELECT roadmap_id, ai_model, status::text AS status, generated_at, completed_at
            FROM roadmaps WHERE goal_id = $1 ORDER BY generated_at DESC
            """,
            goal_id,
        )
    return {**dict(goal), "status": goal["status"], "roadmaps": [dict(r) for r in roads]}


@router.patch("/{goal_id}")
async def update_goal(
    goal_id: int, data: GoalPatch, user: dict = Depends(get_current_user)
):
    pool = await get_pool()
    async with pool.acquire() as conn:
        await _get_owned_goal(conn, goal_id, user)
        row = await conn.fetchrow(
            """
            UPDATE goals SET
                title       = COALESCE($2, title),
                description = COALESCE($3, description),
                category_id = COALESCE($4, category_id),
                deadline    = COALESCE($5, deadline),
                status      = COALESCE($6::goal_status, status)
            WHERE goal_id = $1
            RETURNING goal_id, user_id, category_id, title, description, deadline,
                      status::text AS status, created_at, updated_at
            """,
            goal_id,
            data.title,
            data.description,
            data.category_id,
            data.deadline,
            data.status,
        )
    return dict(row)


@router.delete("/{goal_id}")
async def delete_goal(goal_id: int, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        await _get_owned_goal(conn, goal_id, user)
        await conn.execute("DELETE FROM goals WHERE goal_id = $1", goal_id)
    return {"ok": True}
