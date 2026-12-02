from fastapi import APIRouter, HTTPException
from psycopg import errors
from psycopg.rows import dict_row
from pwdlib import PasswordHash

from api.database import pool
from api.models import CreateUser, User

router = APIRouter(prefix="/users", tags=["users"])

password_hash = PasswordHash.recommended()  # Argon2, created once at import


@router.post("", response_model=User, status_code=201)
async def create_user(body: CreateUser):
    """Sign up: store the user with a hashed password."""
    hashed = password_hash.hash(body.password)

    async with pool.connection() as conn:
        async with conn.cursor(row_factory=dict_row) as cur:
            try:
                await cur.execute(
                    """
                    INSERT INTO public.users (email, full_name, password_hash)
                    VALUES (%s, %s, %s)
                    RETURNING user_id, email, full_name, created_at, balance
                    """,
                    (body.email.strip().lower(), body.name.strip(), hashed),
                )
            except errors.UniqueViolation:
                raise HTTPException(409, "An account with this email already exists")

            return await cur.fetchone()


@router.get("/", response_model=list[User])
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


@router.get("/{user_id}", response_model=User)
async def get_user(user_id: int):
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
