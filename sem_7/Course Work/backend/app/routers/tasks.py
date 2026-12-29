from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..db import get_pool
from ..deps import get_current_user

router = APIRouter(prefix="/tasks", tags=["tasks"])


class TaskIn(BaseModel):
    roadmap_id: int
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    due_date: date | None = None


class TaskPatch(BaseModel):
    title: str | None = None
    description: str | None = None
    due_date: date | None = None


class MoveIn(BaseModel):
    new_position: int


async def _roadmap_of_task(conn, task_id: int) -> int | None:
    return await conn.fetchval(
        "SELECT roadmap_id FROM tasks WHERE task_id = $1", task_id
    )


async def _owns_roadmap(conn, roadmap_id: int, user: dict) -> bool:
    ok = await conn.fetchval(
        """
        SELECT EXISTS (
            SELECT 1 FROM roadmaps rm
            JOIN goals g ON g.goal_id = rm.goal_id
            WHERE rm.roadmap_id = $1 AND g.user_id = $2
        )
        """,
        roadmap_id,
        user["user_id"],
    )
    return bool(ok)


@router.post("")
async def create_task(data: TaskIn, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        if not await _owns_roadmap(conn, data.roadmap_id, user):
            raise HTTPException(status_code=404, detail="Роадмап не найден")
        pos = await conn.fetchval(
            "SELECT COALESCE(MAX(position), 0) + 1 FROM tasks WHERE roadmap_id = $1",
            data.roadmap_id,
        )
        row = await conn.fetchrow(
            """
            INSERT INTO tasks (roadmap_id, position, title, description, due_date)
            VALUES ($1, $2, $3, $4, $5)
            RETURNING task_id, roadmap_id, position, title, description,
                      status::text AS status, due_date, completed_at
            """,
            data.roadmap_id,
            pos,
            data.title,
            data.description,
            data.due_date,
        )
    return dict(row)


@router.patch("/{task_id}")
async def update_task(task_id: int, data: TaskPatch, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        roadmap_id = await _roadmap_of_task(conn, task_id)
        if roadmap_id is None or not await _owns_roadmap(conn, roadmap_id, user):
            raise HTTPException(status_code=404, detail="Задача не найдена")
        row = await conn.fetchrow(
            """
            UPDATE tasks SET
                title       = COALESCE($2, title),
                description = COALESCE($3, description),
                due_date    = COALESCE($4, due_date)
            WHERE task_id = $1
            RETURNING task_id, roadmap_id, position, title, description,
                      status::text AS status, due_date, completed_at
            """,
            task_id,
            data.title,
            data.description,
            data.due_date,
        )
    return dict(row)


@router.post("/{task_id}/move")
async def move_task(task_id: int, data: MoveIn, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        roadmap_id = await _roadmap_of_task(conn, task_id)
        if roadmap_id is None or not await _owns_roadmap(conn, roadmap_id, user):
            raise HTTPException(status_code=404, detail="Задача не найдена")
        if data.new_position < 1:
            raise HTTPException(status_code=400, detail="Позиция должна быть >= 1")
        async with conn.transaction():
            await conn.execute(
                "CALL sp_move_task($1::bigint, $2::smallint)", task_id, data.new_position
            )
    return {"ok": True}


@router.delete("/{task_id}")
async def delete_task(task_id: int, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        roadmap_id = await _roadmap_of_task(conn, task_id)
        if roadmap_id is None or not await _owns_roadmap(conn, roadmap_id, user):
            raise HTTPException(status_code=404, detail="Задача не найдена")
        await conn.execute("DELETE FROM tasks WHERE task_id = $1", task_id)
    return {"ok": True}
