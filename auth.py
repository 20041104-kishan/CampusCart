import hashlib
import hmac
import secrets

from fastapi import APIRouter, Form, Request, HTTPException
from fastapi.responses import RedirectResponse

from db import query, insert


router = APIRouter()

ITERATIONS = 600_000


# --------------------------------------------------
# Password Hashing
# --------------------------------------------------

def hash_password(password: str, salt: bytes) -> bytes:

    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        ITERATIONS
    )


# --------------------------------------------------
# CSRF Protection
# --------------------------------------------------

def generate_csrf_token(request: Request) -> str:

    token = request.session.get("csrf_token")

    if not token:

        token = secrets.token_urlsafe(32)

        request.session["csrf_token"] = token

    return token


def validate_csrf_token(
    request: Request,
    csrf_token: str
):

    session_token = request.session.get("csrf_token")

    if (
        not session_token
        or not csrf_token
        or not hmac.compare_digest(
            session_token,
            csrf_token
        )
    ):

        raise HTTPException(
            status_code=403,
            detail="Invalid CSRF token."
        )


# --------------------------------------------------
# Signup
# --------------------------------------------------

@router.post("/signup")
async def signup(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    csrf_token: str = Form(...)
):

    validate_csrf_token(request, csrf_token)

    username = username.strip()

    if len(username) < 3 or len(username) > 30:

        raise HTTPException(
            status_code=400,
            detail="Username must contain 3-30 characters."
        )

    if len(password) < 8 or len(password) > 128:

        raise HTTPException(
            status_code=400,
            detail="Password must contain 8-128 characters."
        )

    if not all(
        c.isalnum() or c in "_.-"
        for c in username
    ):

        raise HTTPException(
            status_code=400,
            detail="Invalid username."
        )

    existing_user = query(
        "SELECT username FROM users WHERE username = ?",
        (username,)
    )

    if existing_user:

        return RedirectResponse(
            "/signup?error=username_exists",
            status_code=303
        )

    salt = secrets.token_bytes(16)

    hashed_password = hash_password(
        password,
        salt
    )

    insert(
        """
        INSERT INTO users
        (username, salt, password)
        VALUES (?, ?, ?)
        """,
        (username, salt, hashed_password)
    )

    request.session.clear()

    request.session["user"] = username

    return RedirectResponse(
        "/",
        status_code=303
    )


# --------------------------------------------------
# Login
# --------------------------------------------------

@router.post("/login")
async def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    csrf_token: str = Form(...)
):

    validate_csrf_token(request, csrf_token)

    username = username.strip()

    users = query(
        """
        SELECT username, salt, password
        FROM users
        WHERE username = ?
        """,
        (username,)
    )

    if not users:

        return RedirectResponse(
            "/login?error=invalid",
            status_code=303
        )

    user = users[0]

    entered_password = hash_password(
        password,
        user["salt"]
    )

    if not hmac.compare_digest(
        entered_password,
        user["password"]
    ):

        return RedirectResponse(
            "/login?error=invalid",
            status_code=303
        )

    request.session.clear()

    request.session["user"] = username

    return RedirectResponse(
        "/",
        status_code=303
    )


# --------------------------------------------------
# Logout
# --------------------------------------------------

@router.post("/logout")
async def logout(
    request: Request,
    csrf_token: str = Form(...)
):

    validate_csrf_token(request, csrf_token)

    request.session.clear()

    return RedirectResponse(
        "/",
        status_code=303
    )