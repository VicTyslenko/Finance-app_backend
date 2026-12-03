from fastapi import APIRouter, HTTPException, Depends
from psycopg import errors
from psycopg.rows import dict_row

from api.auth import create_access_token, password_hash, get_current_user
from api.database import pool
from api.models import AuthResponse, CreateUser, User

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=AuthResponse, status_code=201)
async def create_user(body: CreateUser):
    """Sign up: store the user with a hashed password, log them straight in."""
    hashed = password_hash.hash(body.password)

    async with pool.connection() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            try:
                await cur.execute(
                    """
                    INSERT INTO public.users (email, full_name, password_hash)
                    VALUES (%s, %s, %s)
                    RETURNING user_id
                    """,
                    (body.email.strip().lower(), body.name.strip(), hashed),
                )
            except errors.UniqueViolation:
                raise HTTPException(409, "An account with this email already exists")

            user_id = (await cur.fetchone())["user_id"]
            await cur.execute("SELECT public.seed_demo_data(%s)", (user_id,))

            await cur.execute(
                """
                SELECT user_id, email, full_name, created_at, balance
                FROM public.users WHERE user_id = %s
                """,
                (user_id,),
            )
            user = await cur.fetchone()
            return {"access_token": create_access_token(user_id), "user": user}


@router.get("", response_model=list[User])
async def list_users():
    """Every user, alphabetically."""
    async with pool.connection() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            await cur.execute("""
                SELECT user_id, email, full_name, created_at,  balance
                FROM public.users
                ORDER BY full_name
            """)
            return await cur.fetchall()


@router.get("/user", response_model=User)
async def get_user(user_id: int = Depends(get_current_user)):
    """One user by id."""
    async with pool.connection() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            await cur.execute(
                """
                SELECT user_id, email, full_name, created_at,  balance
                FROM public.users
                WHERE user_id = %s
                """,
                (user_id,),
            )
            row = await cur.fetchone()
            if row is None:
                raise HTTPException(status_code=404, detail="User not found")
            return row
