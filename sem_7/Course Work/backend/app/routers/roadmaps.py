from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..db import get_pool
from ..deps import get_current_user
from .. import ai

router = APIRouter(prefix="/roadmaps", tags=["roadmaps"])


class GenerateIn(BaseModel):
    ai_model: str = "mock"
    tasks: list[dict] | None = None


async def _get_roadmap_with_access(conn, roadmap_id: int, user: dict):
    row = await conn.fetchrow(
        """
        SELECT rm.*, g.user_id AS goal_user, g.title AS goal_title,
               g.category_id, c.name AS category_name,
               fn_roadmap_progress(rm.roadmap_id) AS progress
        FROM roadmaps rm
        JOIN goals g ON g.goal_id = rm.goal_id
        LEFT JOIN goal_categories c ON c.category_id = g.category_id
        WHERE rm.roadmap_id = $1
        """,
        roadmap_id,
    )
    if row is None or (row["goal_user"] != user["user_id"] and user["role"] != "admin"):
        raise HTTPException(status_code=404, detail="Роадмап не найден")
    return row


@router.post("/generate/{goal_id}")
async def generate(goal_id: int, data: GenerateIn, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        goal = await conn.fetchrow(
            "SELECT goal_id, title, description, category_id FROM goals WHERE goal_id = $1 AND user_id = $2",
            goal_id,
            user["user_id"],
        )
        if goal is None:
            raise HTTPException(status_code=404, detail="Цель не найдена")

        category = None
        if goal["category_id"] is not None:
            category = await conn.fetchval(
                "SELECT name FROM goal_categories WHERE category_id = $1",
                goal["category_id"],
            )

        tasks = data.tasks if data.tasks else ai.generate_roadmap(
            goal["title"], goal["description"] or "", category
        )
        if not tasks:
            raise HTTPException(status_code=400, detail="Список задач пуст")

        roadmap_id = await conn.fetchval(
            "SELECT fn_create_roadmap($1::bigint, $2::varchar, $3::jsonb)",
            goal_id,
            data.ai_model,
            tasks,
        )
    return {"roadmap_id": roadmap_id}


@router.get("/{roadmap_id}")
async def detail(roadmap_id: int, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        rm = await _get_roadmap_with_access(conn, roadmap_id, user)
        tasks = await conn.fetch(
            """
            SELECT task_id, roadmap_id, position, title, description,
                   status::text AS status, due_date, completed_at
            FROM tasks WHERE roadmap_id = $1 ORDER BY position
            """,
            roadmap_id,
        )
    return {**dict(rm), "tasks": [dict(t) for t in tasks]}


@router.get("/{roadmap_id}/album")
async def album(roadmap_id: int, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        await _get_roadmap_with_access(conn, roadmap_id, user)
        rows = await conn.fetch("SELECT * FROM fn_roadmap_album($1)", roadmap_id)
    return [dict(r) for r in rows]
