from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..db import get_pool
from ..deps import require_role

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_role("admin"))])


@router.get("/users")
async def list_users():
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT u.user_id, u.login, u.email, u.phone, u.role::text AS role,
                   u.rating, u.is_active, u.created_at,
                   p.first_name, p.last_name
            FROM users u
            LEFT JOIN profiles p ON p.user_id = u.user_id
            ORDER BY u.user_id
            """
        )
    return [dict(r) for r in rows]


class UserPatch(BaseModel):
    role: str | None = None
    is_active: bool | None = None


@router.patch("/users/{user_id}")
async def patch_user(user_id: int, data: UserPatch):
    if data.role is not None and data.role not in ("guest", "user", "admin"):
        raise HTTPException(status_code=400, detail="Недопустимая роль")
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            UPDATE users SET
                role = COALESCE($2::user_role, role),
                is_active = COALESCE($3, is_active)
            WHERE user_id = $1
            RETURNING user_id, login, email, role::text AS role, rating, is_active, created_at
            """,
            user_id,
            data.role,
            data.is_active,
        )
        if row is None:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
    return dict(row)


@router.get("/audit")
async def audit(
    user_id: int | None = None,
    event_code: str | None = None,
    entity_name: str | None = None,
    limit: int = 100,
):
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT ae.audit_event_id, et.code, ae.user_id, u.login,
                   ae.entity_name, ae.entity_id, ae.is_success,
                   ae.old_data, ae.new_data, ae.created_at
            FROM audit_events ae
            JOIN event_types et ON et.event_type_id = ae.event_type_id
            LEFT JOIN users u ON u.user_id = ae.user_id
            WHERE ($1::bigint IS NULL OR ae.user_id = $1)
              AND ($2::text IS NULL OR et.code = $2)
              AND ($3::text IS NULL OR ae.entity_name = $3)
            ORDER BY ae.audit_event_id DESC
            LIMIT $4
            """,
            user_id,
            event_code,
            entity_name,
            limit,
        )
    return [dict(r) for r in rows]


class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)


@router.post("/categories")
async def add_category(data: CategoryIn):
    import asyncpg

    pool = await get_pool()
    async with pool.acquire() as conn:
        try:
            row = await conn.fetchrow(
                "INSERT INTO goal_categories (name) VALUES ($1) RETURNING category_id, name",
                data.name,
            )
        except asyncpg.UniqueViolationError:
            raise HTTPException(status_code=409, detail="Категория уже существует")
    return dict(row)


@router.delete("/categories/{category_id}")
async def delete_category(category_id: int):
    pool = await get_pool()
    async with pool.acquire() as conn:
        await conn.execute("DELETE FROM goal_categories WHERE category_id = $1", category_id)
    return {"ok": True}


@router.get("/stats")
async def stats():
    pool = await get_pool()
    async with pool.acquire() as conn:
        pop = await conn.fetch("SELECT * FROM fn_goal_popularity()")
        counts = await conn.fetchrow(
            """
            SELECT (SELECT count(*) FROM users) AS users,
                   (SELECT count(*) FROM goals) AS goals,
                   (SELECT count(*) FROM roadmaps) AS roadmaps,
                   (SELECT count(*) FROM reports) AS reports,
                   (SELECT count(*) FROM cups) AS cups
            """
        )
    return {"popularity": [dict(r) for r in pop], "counts": dict(counts)}
