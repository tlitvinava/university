from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field

from ..db import get_pool
from ..security import hash_password, verify_password, create_token
from ..deps import get_current_user

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterIn(BaseModel):
    login: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=8)
    phone: str | None = None


class LoginIn(BaseModel):
    login: str
    password: str


def _public_user(row) -> dict:
    d = dict(row)
    d.pop("password_hash", None)
    d["public_id"] = str(d["public_id"])
    return d


@router.post("/register")
async def register(data: RegisterIn):
    import asyncpg

    pool = await get_pool()
    hashed = hash_password(data.password)
    async with pool.acquire() as conn:
        try:
            row = await conn.fetchrow(
                """
                INSERT INTO users (login, email, phone, password_hash)
                VALUES ($1, $2, $3, $4)
                RETURNING user_id, public_id, login, email, phone, role::text AS role,
                          rating, is_active, created_at
                """,
                data.login,
                data.email,
                data.phone,
                hashed,
            )
        except asyncpg.UniqueViolationError:
            raise HTTPException(status_code=409, detail="Логин или email уже заняты")
        await conn.execute("INSERT INTO profiles (user_id) VALUES ($1)", row["user_id"])
    token = create_token(row["user_id"], row["role"])
    return {"token": token, "user": _public_user(row)}


@router.post("/login")
async def login(data: LoginIn):
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT user_id, public_id, login, email, phone, password_hash,
                   role::text AS role, rating, is_active, created_at
            FROM users
            WHERE login = $1 OR email = $1
            """,
            data.login,
        )
        if row is None or not verify_password(data.password, row["password_hash"]):
            raise HTTPException(status_code=401, detail="Неверный логин или пароль")
        if not row["is_active"]:
            raise HTTPException(status_code=403, detail="Учётная запись заблокирована")
        await conn.execute(
            "SELECT fn_write_audit('USER_LOGIN', $1::bigint, 'users', $1::bigint, NULL::jsonb, NULL::jsonb)",
            row["user_id"],
        )
    token = create_token(row["user_id"], row["role"])
    return {"token": token, "user": _public_user(row)}


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    pool = await get_pool()
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            SELECT user_id, public_id, login, email, phone, role::text AS role,
                   rating, is_active, created_at
            FROM users WHERE user_id = $1
            """,
            user["user_id"],
        )
        if row is None:
            raise HTTPException(status_code=404, detail="Пользователь не найден")
    return _public_user(row)
