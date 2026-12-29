from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..db import get_pool
from ..deps import get_current_user

router = APIRouter(prefix="/reports", tags=["reports"])


class AttachmentIn(BaseModel):
    type: str
    url: str
    metadata: dict = {}


class ReportIn(BaseModel):
    content: str = Field(min_length=1)
    attachments: list[AttachmentIn] = []


async def _owns_task(conn, task_id: int, user: dict) -> bool:
    ok = await conn.fetchval(
        """
        SELECT EXISTS (
            SELECT 1 FROM tasks t
            JOIN roadmaps rm ON rm.roadmap_id = t.roadmap_id
            JOIN goals g ON g.goal_id = rm.goal_id
            WHERE t.task_id = $1 AND g.user_id = $2
        )
        """,
        task_id,
        user["user_id"],
    )
    return bool(ok)


@router.post("/tasks/{task_id}")
async def submit_report(task_id: int, data: ReportIn, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        if not await _owns_task(conn, task_id, user):
            raise HTTPException(status_code=404, detail="Задача не найдена")
        async with conn.transaction():
            row = await conn.fetchrow(
                """
                INSERT INTO reports (task_id, content)
                VALUES ($1, $2)
                RETURNING report_id, task_id, content, status::text AS status, submitted_at
                """,
                task_id,
                data.content,
            )
            for i, a in enumerate(data.attachments, start=1):
                await conn.execute(
                    """
                    INSERT INTO attachments (report_id, type, url, metadata, position)
                    VALUES ($1, $2::attachment_type, $3, $4, $5)
                    """,
                    row["report_id"],
                    a.type,
                    a.url,
                    a.metadata,
                    i,
                )
    return dict(row)


@router.get("/{report_id}")
async def get_report(report_id: int, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT r.report_id, r.task_id, r.content, r.status::text AS status, r.submitted_at,
                   t.title AS task_title, t.roadmap_id, g.title AS goal_title
            FROM reports r
            JOIN tasks t ON t.task_id = r.task_id
            JOIN roadmaps rm ON rm.roadmap_id = t.roadmap_id
            JOIN goals g ON g.goal_id = rm.goal_id
            WHERE r.report_id = $1
            """,
            report_id,
        )
        if row is None:
            raise HTTPException(status_code=404, detail="Отчёт не найден")
        # автор отчёта или напарник-проверяющий или админ
        owner = await conn.fetchval(
            "SELECT g.user_id FROM reports r JOIN tasks t ON t.task_id=r.task_id "
            "JOIN roadmaps rm ON rm.roadmap_id=t.roadmap_id JOIN goals g ON g.goal_id=rm.goal_id "
            "WHERE r.report_id=$1",
            report_id,
        )
        checker = await conn.fetchval(
            "SELECT p.partner_id FROM reviews rv JOIN partnerships p ON p.partnership_id=rv.partnership_id "
            "WHERE rv.report_id=$1",
            report_id,
        )
        if user["user_id"] not in (owner, checker) and user["role"] != "admin":
            raise HTTPException(status_code=403, detail="Нет доступа")
        attachments = await conn.fetch(
            """
            SELECT attachment_id, type::text AS type, url, metadata, position, uploaded_at
            FROM attachments WHERE report_id = $1 ORDER BY position
            """,
            report_id,
        )
    return {**dict(row), "attachments": [dict(a) for a in attachments]}


@router.get("/tasks/{task_id}/list")
async def task_reports(task_id: int, user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        if not await _owns_task(conn, task_id, user):
            raise HTTPException(status_code=404, detail="Задача не найдена")
        rows = await conn.fetch(
            """
            SELECT report_id, task_id, content, status::text AS status, submitted_at
            FROM reports WHERE task_id = $1 ORDER BY submitted_at DESC
            """,
            task_id,
        )
    return [dict(r) for r in rows]
