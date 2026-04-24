from flask import Flask, render_template, request, redirect, session
import sqlite3
import os
import threading
import telebot

app = Flask(__name__)
app.secret_key = "secret123"

# ================= DATABASE =================
def db():
    return sqlite3.connect("data.db")

def init_db():
    conn = db()
    c = conn.cursor()

    c.execute("CREATE TABLE IF NOT EXISTS users (user_id TEXT PRIMARY KEY, balance REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS tasks (id INTEGER PRIMARY KEY, title TEXT, reward REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS withdraws (id INTEGER PRIMARY KEY, user_id TEXT, amount REAL, status TEXT)")

    conn.commit()
    conn.close()

init_db()

# ================= ADMIN =================
ADMIN_USER = "admin"
ADMIN_PASS = "1234"

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        if request.form["username"] == ADMIN_USER and request.form["password"] == ADMIN_PASS:
            session["admin"] = True
            return redirect("/admin")
    return render_template("login.html")

@app.route("/admin")
def admin():
    if not session.get("admin"):
        return redirect("/login")

    conn = db()
    c = conn.cursor()

    c.execute("SELECT * FROM users")
    users = c.fetchall()

    c.execute("SELECT * FROM tasks")
    tasks = c.fetchall()

    c.execute("SELECT * FROM withdraws")
    withdraws = c.fetchall()

    conn.close()

    return render_template("admin.html", users=users, tasks=tasks, withdraws=withdraws)

@app.route("/tasks", methods=["GET","POST"])
def tasks():
    if not session.get("admin"):
        return redirect("/login")

    conn = db()
    c = conn.cursor()

    if request.method == "POST":
        title = request.form["title"]
        reward = request.form["reward"]
        c.execute("INSERT INTO tasks (title, reward) VALUES (?,?)",(title,reward))
        conn.commit()

    c.execute("SELECT * FROM tasks")
    data = c.fetchall()
    conn.close()

    return render_template("tasks.html", tasks=data)

@app.route("/approve/<int:id>")
def approve(id):
    conn = db()
    c = conn.cursor()
    c.execute("UPDATE withdraws SET status='approved' WHERE id=?",(id,))
    conn.commit()
    conn.close()
    return redirect("/admin")

# ================= USER APP =================
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/app")
def app_page():
    return render_template("index.html")

# ================= TELEGRAM BOT =================
TOKEN = os.environ.get("TOKEN")
WEB_URL = os.environ.get("WEB_URL")

bot = telebot.TeleBot(TOKEN)

@bot.message_handler(commands=['start'])
def start(msg):
    uid = str(msg.chat.id)

    conn = db()
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (user_id, balance) VALUES (?,0)",(uid,))
    conn.commit()
    conn.close()

    markup = telebot.types.InlineKeyboardMarkup()
    markup.add(
        telebot.types.InlineKeyboardButton(
            "🚀 Open EasyEarn",
            web_app=telebot.types.WebAppInfo(url=WEB_URL + "/app")
        )
    )

    bot.send_message(uid,"Welcome!", reply_markup=markup)

def run_bot():
    bot.infinity_polling()

threading.Thread(target=run_bot).start()

# ================= RUN =================
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)