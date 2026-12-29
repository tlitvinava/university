from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..db import get_pool
from ..deps import get_current_user

router = APIRouter(prefix="/reviews", tags=["reviews"])


class ReviewIn(BaseModel):
    decision: str  # approved | rejected
    comment: str | None = None


# Отчёты, ожидающие моей проверки (я — напарник-проверяющий)
@router.get("/pending")
async def pending(user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT DISTINCT ON (r.report_id)
                   r.report_id, r.task_id, r.content, r.status::text AS status, r.submitted_at,
                   t.title AS task_title, t.roadmap_id, g.title AS goal_title,
                   u.login AS author_login, u.user_id AS author_id,
                   p.partnership_id, p.next_checkup_at
            FROM reports r
            JOIN tasks t ON t.task_id = r.task_id
            JOIN roadmaps m ON m.roadmap_id = t.roadmap_id
            JOIN goals g ON g.goal_id = m.goal_id
            JOIN users u ON u.user_id = g.user_id
            JOIN partnerships p ON p.user_id = g.user_id AND p.partner_id = $1 AND p.status = 'active'
            WHERE r.status = 'pending'
            ORDER BY r.report_id, r.submitted_at
            """,
            user["user_id"],
        )
    return [dict(r) for r in rows]


@router.post("/reports/{report_id}")
async def review(report_id: int, data: ReviewIn, user: dict = Depends(get_current_user)):
    if data.decision not in ("approved", "rejected"):
        raise HTTPException(status_code=400, detail="Недопустимое решение")
    pool = await get_pool()
    async with pool.acquire() as conn:
        # находим активное напарничество, где я — проверяющий
        p = await conn.fetchrow(
            """
            SELECT p.partnership_id
            FROM reports r
            JOIN tasks t ON t.task_id = r.task_id
            JOIN roadmaps m ON m.roadmap_id = t.roadmap_id
            JOIN goals g ON g.goal_id = m.goal_id
            JOIN partnerships p ON p.user_id = g.user_id AND p.partner_id = $2 AND p.status = 'active'
            WHERE r.report_id = $1 AND r.status = 'pending'
            ORDER BY p.partnership_id
            LIMIT 1
            """,
            report_id,
            user["user_id"],
        )
        if p is None:
            raise HTTPException(
                status_code=404, detail="Отчёт не найден или уже проверен"
            )
        try:
            row = await conn.fetchrow(
                """
                INSERT INTO reviews (report_id, partnership_id, decision, comment)
                VALUES ($1, $2, $3::review_decision, $4)
                RETURNING review_id, report_id, partnership_id,
                          decision::text AS decision, comment, reviewed_at
                """,
                report_id,
                p["partnership_id"],
                data.decision,
                data.comment,
            )
        except Exception:
            raise HTTPException(status_code=409, detail="Отчёт уже проверен")
    return dict(row)
