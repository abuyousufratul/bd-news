
import os
import sqlite3
import secrets
from functools import wraps
from flask import (
    Flask, request, redirect, url_for,
    session, render_template_string, flash
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(32))

DB = "bdnews.db"
ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "ChangeMe123!")

CATEGORIES = [
    "বাংলাদেশ", "আন্তর্জাতিক", "রাজনীতি",
    "খেলাধুলা", "বিনোদন", "প্রযুক্তি", "অর্থনীতি"
]

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = db()
    con.execute("""
        CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            title_en TEXT DEFAULT '',
            category TEXT NOT NULL,
            content TEXT NOT NULL,
            image TEXT DEFAULT '',
            created TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    con.commit()
    con.close()

init_db()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

STYLE = """
*{box-sizing:border-box}
body{margin:0;background:#f3f4f6;color:#222;font-family:Arial,sans-serif}
a{text-decoration:none;color:inherit}
header{background:#bd101d;color:white;padding:20px 5%}
.logo{font-size:30px;font-weight:bold}
nav{background:#222;color:white;padding:13px 5%;display:flex;gap:20px;flex-wrap:wrap}
nav a:hover{color:#ffcf40}
.container{max-width:1150px;margin:22px auto;padding:0 15px}
.breaking{background:#ffe0e0;padding:13px;border-left:5px solid red;margin-bottom:20px}
.grid{display:grid;grid-template-columns:2fr 1fr;gap:20px}
.cards{display:grid;grid-template-columns:repeat(2,1fr);gap:15px}
.card,.panel{background:white;padding:15px;border-radius:8px;box-shadow:0 2px 8px #ddd}
.card img{width:100%;height:190px;object-fit:cover;border-radius:5px}
.card h3{margin:10px 0}
button,.btn{background:#bd101d;color:white;padding:10px 16px;border:0;border-radius:4px;cursor:pointer;display:inline-block}
button:hover,.btn:hover{background:#87000b}
input,textarea,select{width:100%;padding:12px;margin:8px 0 15px;border:1px solid #ccc;border-radius:4px}
textarea{min-height:180px}
.ad{background:#eee;border:1px dashed #aaa;text-align:center;padding:25px;margin:18px 0;color:#666}
footer{background:#222;color:white;text-align:center;padding:30px;margin-top:35px}
small{color:#777}
@media(max-width:700px){
.grid{grid-template-columns:1fr}
.cards{grid-template-columns:1fr}
nav{gap:12px}
}
"""

BASE = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }} | BD NEWS</title>
<style>""" + STYLE + """</style>
</head>
<body>
<header>
<a href="/" class="logo">🔴 BD NEWS</a>
<div>বাংলা ও ইংরেজি সংবাদ | Bangla & English News</div>
</header>
<nav>
<a href="/">Home</a>
<a href="/?cat=বাংলাদেশ">বাংলাদেশ</a>
<a href="/?cat=আন্তর্জাতিক">আন্তর্জাতিক</a>
<a href="/?cat=রাজনীতি">রাজনীতি</a>
<a href="/?cat=খেলাধুলা">খেলাধুলা</a>
<a href="/?cat=বিনোদন">বিনোদন</a>
<a href="/?cat=প্রযুক্তি">প্রযুক্তি</a>
<a href="/?cat=অর্থনীতি">অর্থনীতি</a>
<a href="/?lang=en">English</a>
</nav>
<div class="container">
{% with messages = get_flashed_messages() %}
{% for message in messages %}
<div class="breaking">{{ message }}</div>
{% endfor %}
{% endwith %}
{{ content|safe }}
</div>
<footer>
<h2>BD NEWS</h2>
<p>সত্য সংবাদ, সবার আগে</p>
<a href="/about">About Us</a> |
<a href="/contact">Contact Us</a> |
<a href="/privacy">Privacy Policy</a>
<p>© 2026 BD NEWS. All rights reserved.</p>
</footer>
</body>
</html>
"""

def page(title, template, **data):
    content = render_template_string(template, **data)
    return render_template_string(BASE, title=title, content=content)

HOME = """
<div class="breaking">
🔥 BREAKING NEWS:
{% for p in latest[:3] %}
<a href="/news/{{p.id}}">{{p.title}} | </a>
{% endfor %}
</div>

<form action="/" method="get">
<input name="q" placeholder="Search news..." value="{{q}}">
<button>Search</button>
</form>

<div class="ad">ADVERTISEMENT SPACE<br>Google AdSense Banner</div>

<div class="grid">
<main>
<h2>{{heading}}</h2>
<div class="cards">
{% for p in posts %}
<div class="card">
{% if p.image %}
<img src="{{p.image}}" alt="News image">
{% endif %}
<small>{{p.category}} | {{p.created}}</small>
<h3>
<a href="/news/{{p.id}}">
{{p.title_en if lang=='en' and p.title_en else p.title}}
</a>
</h3>
<a class="btn" href="/news/{{p.id}}">Read More</a>
</div>
{% else %}
<p>No news found.</p>
{% endfor %}
</div>
</main>
<aside>
<div class="panel">
<h3>Popular Categories</h3>
{% for c in categories %}
<p><a href="/?cat={{c}}">➜ {{c}}</a></p>
{% endfor %}
</div>
<div class="ad">ADVERTISEMENT</div>
<div class="panel">
<h3>Admin</h3>
<a href="/admin">Admin Dashboard</a>
</div>
</aside>
</div>
"""

@app.route("/")
def home():
    q = request.args.get("q", "").strip()
    cat = request.args.get("cat", "").strip()
    lang = request.args.get("lang", "bn")

    con = db()
    sql = "SELECT * FROM posts WHERE 1=1"
    args = []

    if q:
        sql += " AND (title LIKE ? OR title_en LIKE ? OR content LIKE ?)"
        args += [f"%{q}%"] * 3

    if cat in CATEGORIES:
        sql += " AND category=?"
        args.append(cat)

    sql += " ORDER BY id DESC"
    posts = con.execute(sql, args).fetchall()
    latest = con.execute(
        "SELECT * FROM posts ORDER BY id DESC LIMIT 5"
    ).fetchall()
    con.close()

    heading = cat or ("Search Results" if q else "সর্বশেষ সংবাদ")
    return page("Home", HOME, posts=posts, latest=latest,
                categories=CATEGORIES, heading=heading,
                q=q, lang=lang)

NEWS = """
<div class="panel">
<small>{{p.category}} | {{p.created}}</small>
<h1>{{p.title}}</h1>
{% if p.title_en %}<h3>{{p.title_en}}</h3>{% endif %}
{% if p.image %}
<img src="{{p.image}}" style="width:100%;max-height:450px;object-fit:cover">
{% endif %}
<div class="ad">ADVERTISEMENT</div>
<p style="white-space:pre-wrap;line-height:1.9">{{p.content}}</p>
</div>
<a class="btn" href="/">← Back to Home</a>
"""

@app.route("/news/<int:post_id>")
def news(post_id):
    con = db()
    p = con.execute(
        "SELECT * FROM posts WHERE id=?", (post_id,)
    ).fetchone()
    con.close()

    if not p:
        return "News not found", 404

    return page(p.title, NEWS, p=p)

LOGIN = """
<div class="panel" style="max-width:450px;margin:auto">
<h2>Admin Login</h2>
<form method="post">
<label>Username</label>
<input name="username" required>
<label>Password</label>
<input type="password" name="password" required>
<button>Login</button>
</form>
</div>
"""

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if (request.form.get("username") == ADMIN_USER and
            check_password_hash(
                generate_password_hash(ADMIN_PASSWORD),
                request.form.get("password", "")
            )):
            session["admin"] = True
            return redirect("/admin")
        flash("Wrong username or password!")

    return page("Login", LOGIN)

ADMIN = """
<div class="panel">
<h2>BD NEWS Admin Dashboard</h2>
<a class="btn" href="/admin/add">+ Add News</a>
<a class="btn" href="/logout">Logout</a>
<h3>All News</h3>
{% for p in posts %}
<div style="border-bottom:1px solid #ddd;padding:12px 0">
<b>{{p.title}}</b> - {{p.category}}
<a class="btn" href="/admin/edit/{{p.id}}">Edit</a>
<form method="post" action="/admin/delete/{{p.id}}"
style="display:inline" onsubmit="return confirm('Delete this news?')">
<button>Delete</button>
</form>
</div>
{% endfor %}
</div>
"""

@app.route("/admin")
@login_required
def admin():
    con = db()
    posts = con.execute(
        "SELECT * FROM posts ORDER BY id DESC"
    ).fetchall()
    con.close()
    return page("Dashboard", ADMIN, posts=posts)

EDITOR = """
<div class="panel">
<h2>{{heading}}</h2>
<form method="post">
<label>News Title (Bangla)</label>
<input name="title" value="{{p.title if p else ''}}" required>
<label>English Title</label>
<input name="title_en" value="{{p.title_en if p else ''}}">
<label>Category</label>
<select name="category">
{% for c in categories %}
<option value="{{c}}" {% if p and p.category==c %}selected{% endif %}>{{c}}</option>
{% endfor %}
</select>
<label>Image URL (optional)</label>
<input name="image" value="{{p.image if p else ''}}">
<label>News Content</label>
<textarea name="content" required>{{p.content if p else ''}}</textarea>
<button type="submit">Save News</button>
</form>
<a href="/admin">Back to Dashboard</a>
</div>
"""

@app.route("/admin/add", methods=["GET", "POST"])
@login_required
def add_news():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        category = request.form.get("category", "")

        if not title or not content or category not in CATEGORIES:
            flash("Please fill all required fields correctly.")
            return redirect("/admin/add")

        con = db()
        con.execute("""
            INSERT INTO posts(title,title_en,category,content,image)
            VALUES(?,?,?,?,?)
        """, (
            title, request.form.get("title_en", ""),
            category, content, request.form.get("image", "")
        ))
        con.commit()
        con.close()
        flash("News published successfully!")
        return redirect("/admin")

    return page("Add News", EDITOR, heading="Publish News",
                p=None, categories=CATEGORIES)

@app.route("/admin/edit/<int:post_id>", methods=["GET", "POST"])
@login_required
def edit_news(post_id):
    con = db()
    p = con.execute(
        "SELECT * FROM posts WHERE id=?", (post_id,)
    ).fetchone()

    if not p:
        con.close()
        return "Not found", 404

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()
        category = request.form.get("category", "")

        if not title or not content or category not in CATEGORIES:
            con.close()
            flash("Invalid news information.")
            return redirect(f"/admin/edit/{post_id}")

        con.execute("""
            UPDATE posts SET title=?,title_en=?,category=?,
            content=?,image=? WHERE id=?
        """, (
            title, request.form.get("title_en", ""),
            category, content, request.form.get("image", ""),
            post_id
        ))
        con.commit()
        con.close()
        flash("News updated!")
        return redirect("/admin")

    con.close()
    return page("Edit News", EDITOR, heading="Edit News",
                p=p, categories=CATEGORIES)

@app.route("/admin/delete/<int:post_id>", methods=["POST"])
@login_required
def delete_news(post_id):
    con = db()
    con.execute("DELETE FROM posts WHERE id=?", (post_id,))
    con.commit()
    con.close()
    flash("News deleted!")
    return redirect("/admin")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

@app.route("/about")
def about():
    return page("About Us", """
    <div class="panel"><h1>About BD NEWS</h1>
    <p>BD NEWS is a Bangla and English digital news portal.</p></div>
    """)

@app.route("/contact")
def contact():
    return page("Contact", """
    <div class="panel"><h1>Contact Us</h1>
    <p>Email: contact@yourdomain.com</p></div>
    """)

@app.route("/privacy")
def privacy():
    return page("Privacy Policy", """
    <div class="panel"><h1>Privacy Policy</h1>
    <p>We respect our visitors' privacy. Cookies and analytics
    may be used to improve our website.</p></div>
    """)

if __name__ == "__main__":
    app.run(debug=True)
