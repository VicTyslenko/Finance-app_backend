from fastapi import APIRouter, Depends, HTTPException
from psycopg.rows import dict_row

from api.auth import create_access_token, get_current_user, password_hash
from api.database import pool
from api.models import AuthResponse, LoginRequest, User

router = APIRouter(prefix="/auth", tags=["auth"])

USER_COLUMNS = "user_id, email, full_name, created_at, balance"


@router.post("/login", response_model=AuthResponse)
async def login(body: LoginRequest):
    """Check email + password, return a token."""
    async with pool.connection() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                f"""
                SELECT {USER_COLUMNS}, password_hash
                FROM public.users
                WHERE email = %s
                """,
                (body.email.strip().lower(),),
            )
            row = await cur.fetchone()

    # Same message for "no such email" and "wrong password", so the response
    # doesn't reveal which emails have accounts. A NULL hash (the seeded demo
    # user) can't log in.
    if (
        row is None
        or row["password_hash"] is None
        or not password_hash.verify(body.password, row["password_hash"])
    ):
        raise HTTPException(401, "Incorrect email or password")

    return {"access_token": create_access_token(row["user_id"]), "user": row}


@router.get("/me", response_model=User)
async def me(user_id: int = Depends(get_current_user)):
    """Who the token belongs to. The frontend calls this on page load."""
    async with pool.connection() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                f"SELECT {USER_COLUMNS} FROM public.users WHERE user_id = %s",
                (user_id,),
            )
            row = await cur.fetchone()

    if row is None:  # valid token, but the user was deleted since
        raise HTTPException(401, "User no longer exists")
    return row
