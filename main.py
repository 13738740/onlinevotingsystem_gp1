from flask import Flask, request, jsonify, render_template_string
from werkzeug.security import generate_password_hash, check_password_hash
from cryptography.fernet import Fernet
import sqlite3, os, time

app = Flask(__name__)
app.secret_key = "dev-secret-key"


# ========== DATABASE SETUP ==========
def get_db():
    conn = sqlite3.connect("voting.db")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    password_hash TEXT
                )""")
    c.execute("""CREATE TABLE IF NOT EXISTS votes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    voter TEXT,
                    encrypted_vote TEXT,
                    timestamp INTEGER
                )""")
    conn.commit()
    conn.close()


# ========== ENCRYPTION ==========
KEY_FILE = "secret.key"
if not os.path.exists(KEY_FILE):
    open(KEY_FILE, "wb").write(Fernet.generate_key())
fernet = Fernet(open(KEY_FILE, "rb").read())


def encrypt_vote(vote):
    return fernet.encrypt(vote.encode()).decode()


# HTML templates stored in the file for simplicity
INDEX_HTML = """
<h1>Online Voting System</h1>
<ul>
  <li><a href='/register'>Register</a></li>
  <li><a href='/login'>Login</a></li>
  <li><a href='/vote'>Vote</a></li>
  <li><a href='/results'>View Results</a></li>
</ul>
"""

REGISTER_HTML = """
<h2>Register</h2>
<form method='POST'>
  Username: <input name='username'><br>
  Password: <input name='password' type='password'><br>
  <button type='submit'>Register</button>
</form>
"""

LOGIN_HTML = """
<h2>Login</h2>
<form method='POST'>
  Username: <input name='username'><br>
  Password: <input name='password' type='password'><br>
  <button type='submit'>Login</button>
</form>
"""

VOTE_HTML = """
<h2>Cast Your Vote</h2>
<form method='POST'>
  Voter ID: <input name='voter'><br>
  Choice: <input name='choice'><br>
  <button type='submit'>Submit Vote</button>
</form>
"""


# ROUTES
@app.route("/")
def index():
    return render_template_string(INDEX_HTML)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = get_db()
        try:
            conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, generate_password_hash(password)),
            )
            conn.commit()
            return "Registration successful! <a href='/'>Back</a>"
        except sqlite3.IntegrityError:
            return "User already exists! <a href='/register'>Try again</a>"
        finally:
            conn.close()
    return render_template_string(REGISTER_HTML)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user["password_hash"], password):
            return "Login successful! <a href='/vote'>Go vote</a>"
        else:
            return "Invalid login! <a href='/login'>Try again</a>"
    return render_template_string(LOGIN_HTML)


@app.route("/vote", methods=["GET", "POST"])
def vote():
    if request.method == "POST":
        voter = request.form["voter"]
        choice = request.form["choice"]
        enc_vote = encrypt_vote(choice)
        conn = get_db()
        conn.execute(
            "INSERT INTO votes (voter, encrypted_vote, timestamp) VALUES (?, ?, ?)",
            (voter, enc_vote, int(time.time())),
        )
        conn.commit()
        conn.close()
        return "Vote submitted! <a href='/'>Back</a>"
    return render_template_string(VOTE_HTML)


@app.route("/results")
def results():
    conn = get_db()
    votes = conn.execute("SELECT encrypted_vote FROM votes").fetchall()
    conn.close()
    tally = {}
    for v in votes:
        e = v["encrypted_vote"]
        tally[e] = tally.get(e, 0) + 1
    return jsonify(tally)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)


# This is a sample Python script.

# Press ⌃R to execute it or replace it with your code.
# Press Double ⇧ to search everywhere for classes, files, tool windows, actions, and settings.


def print_hi(name):
    # Use a breakpoint in the code line below to debug your script.
    print(f'Hi, {name}')  # Press ⌘F8 to toggle the breakpoint.


# Press the green button in the gutter to run the script.
if __name__ == '__main__':
    print_hi('PyCharm')

# See PyCharm help at https://www.jetbrains.com/help/pycharm/
