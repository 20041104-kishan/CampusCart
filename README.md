# CampusCart 🛒

### A Student-to-Student Marketplace Platform

CampusCart is a web-based marketplace designed for university and college students. It allows students to buy and sell second-hand items within their student community.

The platform provides a simple and user-friendly environment where students can list products, browse available items, search for products, and contact sellers directly through WhatsApp.

## 🎯 Project Objective

The main objective of CampusCart is to create a convenient online marketplace that helps students exchange affordable products while promoting reuse and reducing unnecessary spending.


## 🛠️ Technologies Used

### Backend
- Python
- FastAPI
- PostgreSQL (Neon Database)
- SQLite (Original local database)

### Frontend
- HTML5
- CSS3
- JavaScript
- Jinja2 Templates

### Tools & Platforms
- Visual Studio Code
- Git & GitHub
- Neon PostgreSQL
- Uvicorn

## ✨ Key Features

- **User Registration:** Students can create their own accounts.
- **User Authentication:** Secure login and logout functionality.
- **Product Listings:** Users can create product listings with images.
- **Product Categories:** Browse products by Books, Electronics, Furniture and Other.
- **Product Search:** Search for available products.
- **Product Details:** View product descriptions, prices and images.
- **WhatsApp Contact:** Contact sellers directly through WhatsApp.
- **User Dashboard:** Manage personal product listings.
- **Mark as Sold:** Update product availability.
- **Delete Listings:** Users can delete their own listings.
- **Image Upload:** Upload product images with file validation.

## 📁 Project Structure

```text
CampusCart/
│
├── main.py
├── auth.py
├── db.py
├── requirements.txt
├── README.md
│
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── signup.html
│   ├── products.html
│   ├── product_details.html
│   ├── add_product.html
│   ├── dashboard.html
│   └── about.html
│
└── static/
    ├── css/
    │   └── style.css
    │
    ├── js/
    │   └── script.js
    │
    └── images/
```

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/20041104-kishan/CampusCart.git
```

### 2. Navigate to the Project Folder

```bash
cd CampusCart
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

### 4. Activate the Virtual Environment

**Windows:**

```bash
venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure Environment Variables

Create a `.env` file in the project root directory.

Add your PostgreSQL connection string and a secure session secret:

```env
DATABASE_URL=your_neon_database_connection_string
SESSION_SECRET=your_secure_random_secret
```

Never share your `.env` file or commit it to GitHub.

### 7. Run the Application

```bash
uvicorn main:app --reload
```

### 8. Open in Browser

Visit:

```text
http://127.0.0.1:8000
```

## 🗄️ Database

CampusCart uses **Neon PostgreSQL** as its database management system.

The database stores:

- User account information.
- Product listing details.
- Product prices and categories.
- Product descriptions and conditions.
- Seller contact information.
- Uploaded product images.

### Database Tables

| Table | Purpose |
|---|---|
| users | Stores user account details |
| listings | Stores product listing information |
| photos | Stores uploaded product images |


## 🚀 Project Status

CampusCart has been developed with user authentication, product management, image uploads, search functionality and PostgreSQL database integration.

The application is currently running locally for testing and demonstration purposes.

## 👨‍💻 Developer

**Developed by:** Thevarajah Kirushangan

**GitHub Repository:**  
https://github.com/20041104-kishan/CampusCart

## 📄 License

This project was developed for educational and portfolio purposes.