import os
import sqlite3

from io import BytesIO
from pathlib import Path

from fastapi import (
    FastAPI,
    Request,
    Form,
    File,
    UploadFile,
    HTTPException
)

from fastapi.responses import RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from starlette.middleware.sessions import SessionMiddleware

from PIL import Image, UnidentifiedImageError

from db import insert
from auth import (
    router as auth_router,
    generate_csrf_token,
    validate_csrf_token
)


# --------------------------------------------------
# Application Setup
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "campuscart.db"

app = FastAPI(title="CampusCart")


# --------------------------------------------------
# Production Security Configuration
# --------------------------------------------------

ENVIRONMENT = os.environ.get("ENVIRONMENT", "development")

SESSION_SECRET = os.environ.get("SESSION_SECRET")

if ENVIRONMENT == "production" and not SESSION_SECRET:
    raise RuntimeError(
        "SESSION_SECRET environment variable must be configured."
    )

if not SESSION_SECRET:
    SESSION_SECRET = "development-only-secret-key-change-me"

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    https_only=(ENVIRONMENT == "production"),
    same_site="lax"
)


# --------------------------------------------------
# Routers and Static Files
# --------------------------------------------------

app.include_router(auth_router)

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static"
)

templates = Jinja2Templates(
    directory=str(BASE_DIR / "templates")
)


# --------------------------------------------------
# Database Connection
# --------------------------------------------------

def get_db_connection():

    connection = sqlite3.connect(
        DATABASE,
        timeout=10
    )

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# --------------------------------------------------
# Database Setup
# --------------------------------------------------

def create_tables():

    connection = get_db_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                salt BLOB,
                password BLOB
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS listings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                price REAL NOT NULL,
                category TEXT NOT NULL,
                owner TEXT NOT NULL,
                sold INTEGER DEFAULT 0,
                description TEXT DEFAULT '',
                condition TEXT DEFAULT 'Used',
                whatsapp TEXT DEFAULT ''
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS photos (
                listing_id INTEGER PRIMARY KEY,
                content_type TEXT,
                data BLOB,
                FOREIGN KEY (listing_id)
                    REFERENCES listings(id)
                    ON DELETE CASCADE
            )
        """)

        connection.commit()

    finally:
        connection.close()


create_tables()


# --------------------------------------------------
# Helper: Template Response
# --------------------------------------------------

def render_template(
    request: Request,
    template_name: str,
    context: dict,
    status_code: int = 200
):

    context["user"] = request.session.get("user")
    context["csrf_token"] = generate_csrf_token(request)

    return templates.TemplateResponse(
        request=request,
        name=template_name,
        context=context,
        status_code=status_code
    )


# --------------------------------------------------
# Homepage
# --------------------------------------------------

@app.get("/")
async def home(request: Request):

    connection = get_db_connection()

    try:

        featured_products = connection.execute("""
            SELECT
                listings.*,
                CASE
                    WHEN photos.listing_id IS NOT NULL THEN 1
                    ELSE 0
                END AS has_photo
            FROM listings
            LEFT JOIN photos
                ON listings.id = photos.listing_id
            WHERE listings.sold = 0
            ORDER BY listings.id DESC
            LIMIT 8
        """).fetchall()

    finally:
        connection.close()

    return render_template(
        request,
        "index.html",
        {
            "featured_products": featured_products
        }
    )


# --------------------------------------------------
# Products Page
# --------------------------------------------------

@app.get("/products")
async def products(
    request: Request,
    q: str = "",
    cat: str = ""
):

    connection = get_db_connection()

    try:

        sql = """
            SELECT
                listings.*,
                CASE
                    WHEN photos.listing_id IS NOT NULL THEN 1
                    ELSE 0
                END AS has_photo
            FROM listings
            LEFT JOIN photos
                ON listings.id = photos.listing_id
            WHERE listings.sold = 0
        """

        parameters = []

        if q:

            sql += """
                AND (
                    listings.title LIKE ?
                    OR listings.description LIKE ?
                )
            """

            parameters.extend([
                f"%{q}%",
                f"%{q}%"
            ])

        if cat:

            sql += " AND listings.category = ?"

            parameters.append(cat)

        sql += " ORDER BY listings.id DESC"

        product_list = connection.execute(
            sql,
            parameters
        ).fetchall()

    finally:
        connection.close()

    return render_template(
        request,
        "products.html",
        {
            "products": product_list,
            "search_query": q,
            "selected_category": cat
        }
    )

# --------------------------------------------------
# About Page
# --------------------------------------------------

@app.get("/about")
async def about(request: Request):

    return render_template(
        request,
        "about.html",
        {}
    )


# --------------------------------------------------
# Login Page
# --------------------------------------------------

@app.get("/login")
async def login_page(request: Request):

    if request.session.get("user"):
        return RedirectResponse(
            "/",
            status_code=303
        )

    return render_template(
        request,
        "login.html",
        {}
    )


# --------------------------------------------------
# Signup Page
# --------------------------------------------------

@app.get("/signup")
async def signup_page(request: Request):

    if request.session.get("user"):
        return RedirectResponse(
            "/",
            status_code=303
        )

    return render_template(
        request,
        "signup.html",
        {}
    )


# --------------------------------------------------
# Add Product Page
# --------------------------------------------------

@app.get("/add")
async def add_product_page(request: Request):

    user = request.session.get("user")

    if not user:

        return RedirectResponse(
            "/login",
            status_code=303
        )

    return render_template(
        request,
        "add_product.html",
        {}
    )


# --------------------------------------------------
# Product Details Page
# --------------------------------------------------

@app.get("/product/{product_id}")
async def product_details(
    request: Request,
    product_id: int
):

    connection = get_db_connection()

    try:

        product = connection.execute("""
            SELECT
                listings.*,
                CASE
                    WHEN photos.listing_id IS NOT NULL THEN 1
                    ELSE 0
                END AS has_photo
            FROM listings
            LEFT JOIN photos
                ON listings.id = photos.listing_id
            WHERE listings.id = ?
        """, (product_id,)).fetchone()

    finally:
        connection.close()

    if not product:

        return RedirectResponse(
            "/products",
            status_code=303
        )

    return render_template(
        request,
        "product_details.html",
        {
            "product": product
        }
    )


# --------------------------------------------------
# Image Validation Helper
# --------------------------------------------------

MAX_IMAGE_SIZE = 2 * 1024 * 1024

ALLOWED_IMAGE_FORMATS = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp"
}


def validate_image(image_data: bytes):

    try:

        with Image.open(BytesIO(image_data)) as image:

            image_format = image.format

            if image_format not in ALLOWED_IMAGE_FORMATS:
                return None

            image.verify()

        return ALLOWED_IMAGE_FORMATS[image_format]

    except (
        UnidentifiedImageError,
        OSError,
        ValueError
    ):

        return None


# --------------------------------------------------
# Save New Product
# --------------------------------------------------

@app.post("/add")
async def create_product(
    request: Request,
    csrf_token: str = Form(...),
    title: str = Form(...),
    price: float = Form(...),
    category: str = Form(...),
    condition: str = Form(...),
    description: str = Form(...),
    whatsapp: str = Form(""),
    photo: UploadFile = File(None)
):

    validate_csrf_token(request, csrf_token)

    user = request.session.get("user")

    if not user:

        return RedirectResponse(
            "/login",
            status_code=303
        )

    title = title.strip()
    description = description.strip()
    whatsapp = whatsapp.strip()

    # Product validation
    if (
        not title
        or not description
        or price <= 0
    ):

        return render_template(
            request,
            "add_product.html",
            {
                "error": "Please enter valid product information."
            },
            status_code=400
        )

    if len(title) > 150 or len(description) > 2000:

        return render_template(
            request,
            "add_product.html",
            {
                "error": "Product title or description is too long."
            },
            status_code=400
        )

    # Category validation
    allowed_categories = [
        "Books",
        "Electronics",
        "Furniture",
        "Other"
    ]

    allowed_conditions = [
        "New",
        "Like New",
        "Used"
    ]

    if (
        category not in allowed_categories
        or condition not in allowed_conditions
    ):

        return render_template(
            request,
            "add_product.html",
            {
                "error": "Please select a valid category and condition."
            },
            status_code=400
        )

    # Image processing
    image_data = None
    content_type = None

    if photo and photo.filename:

        try:

            # Read maximum 2 MB + 1 byte
            image_data = await photo.read(
                MAX_IMAGE_SIZE + 1
            )

        finally:
            await photo.close()

        if len(image_data) > MAX_IMAGE_SIZE:

            return render_template(
                request,
                "add_product.html",
                {
                    "error": "Image size must not exceed 2 MB."
                },
                status_code=400
            )

        if not image_data:

            image_data = None

        else:

            content_type = validate_image(image_data)

            if not content_type:

                return render_template(
                    request,
                    "add_product.html",
                    {
                        "error": "Please upload a valid JPG, PNG or WEBP image."
                    },
                    status_code=400
                )

    # Insert product and image in one transaction
    connection = get_db_connection()

    try:
        connection.execute("BEGIN")

        cursor = connection.execute(
            """
            INSERT INTO listings
            (
                title, price, category, owner,
                description, condition, whatsapp
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                title, price, category, user,
                description, condition, whatsapp
            )
        )

        product_id = cursor.lastrowid

        if image_data:
            connection.execute(
                """
                INSERT INTO photos
                (listing_id, content_type, data)
                VALUES (?, ?, ?)
                """,
                (product_id, content_type, image_data)
            )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

    return RedirectResponse(
        "/dashboard",
        status_code=303
    )

# --------------------------------------------------
# User Dashboard
# --------------------------------------------------

@app.get("/dashboard")
async def dashboard(request: Request):

    user = request.session.get("user")

    if not user:

        return RedirectResponse(
            "/login",
            status_code=303
        )

    connection = get_db_connection()

    try:

        my_products = connection.execute("""
            SELECT
                listings.*,
                CASE
                    WHEN photos.listing_id IS NOT NULL THEN 1
                    ELSE 0
                END AS has_photo
            FROM listings
            LEFT JOIN photos
                ON listings.id = photos.listing_id
            WHERE listings.owner = ?
            ORDER BY listings.id DESC
        """, (user,)).fetchall()

    finally:
        connection.close()

    total_listings = len(my_products)

    available_listings = sum(
        1
        for product in my_products
        if product["sold"] == 0
    )

    sold_listings = sum(
        1
        for product in my_products
        if product["sold"] == 1
    )

    return render_template(
        request,
        "dashboard.html",
        {
            "my_products": my_products,
            "total_listings": total_listings,
            "available_listings": available_listings,
            "sold_listings": sold_listings
        }
    )


# --------------------------------------------------
# Mark Product as Sold
# --------------------------------------------------

@app.post("/sold/{product_id}")
async def mark_as_sold(
    request: Request,
    product_id: int,
    csrf_token: str = Form(...)
):

    validate_csrf_token(request, csrf_token)

    user = request.session.get("user")

    if not user:

        return RedirectResponse(
            "/login",
            status_code=303
        )

    connection = get_db_connection()

    try:

        connection.execute("""
            UPDATE listings
            SET sold = 1
            WHERE id = ?
            AND owner = ?
        """, (product_id, user))

        connection.commit()

    finally:
        connection.close()

    return RedirectResponse(
        "/dashboard",
        status_code=303
    )


# --------------------------------------------------
# Delete Product
# --------------------------------------------------

@app.post("/delete/{product_id}")
async def delete_product(
    request: Request,
    product_id: int,
    csrf_token: str = Form(...)
):

    validate_csrf_token(request, csrf_token)

    user = request.session.get("user")

    if not user:

        return RedirectResponse(
            "/login",
            status_code=303
        )

    connection = get_db_connection()

    try:

        # Start transaction
        connection.execute("BEGIN")

        # Check product ownership
        product = connection.execute(
            """
            SELECT id
            FROM listings
            WHERE id = ? AND owner = ?
            """,
            (product_id, user)
        ).fetchone()

        if product:

            # Delete associated photo first
            connection.execute(
                "DELETE FROM photos WHERE listing_id = ?",
                (product_id,)
            )

            # Delete product
            connection.execute(
                """
                DELETE FROM listings
                WHERE id = ? AND owner = ?
                """,
                (product_id, user)
            )

        connection.commit()

    except Exception:

        connection.rollback()
        raise

    finally:
        connection.close()

    return RedirectResponse(
        "/dashboard",
        status_code=303
    )


# --------------------------------------------------
# Display Product Images
# --------------------------------------------------

@app.get("/photo/{product_id}")
async def get_product_photo(product_id: int):

    connection = get_db_connection()

    try:

        photo = connection.execute("""
            SELECT content_type, data
            FROM photos
            WHERE listing_id = ?
        """, (product_id,)).fetchone()

    finally:
        connection.close()

    if not photo:

        return RedirectResponse(
            "/static/images/no-image.png"
        )

    return Response(
        content=photo["data"],
        media_type=photo["content_type"],
        headers={
            "X-Content-Type-Options": "nosniff"
        }
    )