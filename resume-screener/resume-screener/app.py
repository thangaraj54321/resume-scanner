import os, secrets
from functools import wraps
from flask import Flask, request, session, redirect, url_for, render_template, flash, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from scorer import extract_text, score

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
    SQLALCHEMY_DATABASE_URI=os.getenv("DATABASE_URL", "sqlite:///screener.db"),
    MAX_CONTENT_LENGTH=2 * 1024 * 1024,
    SESSION_COOKIE_SAMESITE="Lax")
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)

class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=False)

class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.ForeignKey("job.id"), nullable=False)
    user_id = db.Column(db.ForeignKey("user.id"), nullable=False)
    score = db.Column(db.Integer)
    matched = db.Column(db.Text)
    missing = db.Column(db.Text)
    user = db.relationship(User)
    __table_args__ = (db.UniqueConstraint("job_id", "user_id"),)

with app.app_context():
    db.create_all()

def current_user():
    return db.session.get(User, session.get("uid", 0))

@app.context_processor
def inject():
    session.setdefault("csrf", secrets.token_hex(16))
    return {"me": current_user(), "csrf": session["csrf"]}

@app.before_request
def check_csrf():
    if request.method == "POST" and request.form.get("csrf") != session.get("csrf"):
        abort(400)

def login_required(f):
    @wraps(f)
    def wrapper(*a, **k):
        return f(*a, **k) if current_user() else redirect(url_for("login"))
    return wrapper

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        pw = request.form["password"]
        user = User.query.filter_by(email=email).first()
        if request.form["action"] == "register":
            role = request.form["role"]
            if user or len(pw) < 8 or role not in ("recruiter", "candidate"):
                flash("Use a new email and a password of at least 8 characters.")
                return redirect(url_for("login"))
            user = User(email=email, password=generate_password_hash(pw), role=role)
            db.session.add(user)
            db.session.commit()
        elif not user or not check_password_hash(user.password, pw):
            flash("Email or password is incorrect.")
            return redirect(url_for("login"))
        session["uid"] = user.id
        return redirect(url_for("home"))
    return render_template("login.html")

@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/", methods=["GET", "POST"])
@login_required
def home():
    me = current_user()
    if request.method == "POST":
        if me.role != "recruiter":
            abort(403)
        title = request.form["title"].strip()
        description = request.form["description"].strip()
        if title and description:
            db.session.add(Job(owner_id=me.id, title=title[:120], description=description))
            db.session.commit()
        return redirect(url_for("home"))
    q = Job.query.filter_by(owner_id=me.id) if me.role == "recruiter" else Job.query
    return render_template("home.html", jobs=q.order_by(Job.id.desc()).all())

@app.route("/jobs/<int:job_id>", methods=["GET", "POST"])
@login_required
def job(job_id):
    me, item = current_user(), db.get_or_404(Job, job_id)
    if me.role == "recruiter" and item.owner_id != me.id:
        abort(403)
    mine = Application.query.filter_by(job_id=job_id, user_id=me.id).first()
    if request.method == "POST":
        if me.role != "candidate":
            abort(403)
        f = request.files.get("resume")
        if not f or not f.filename.lower().endswith((".pdf", ".docx")):
            flash("Choose a PDF or DOCX file.")
            return redirect(request.path)
        try:
            text = extract_text(f.stream, f.filename)
        except Exception:
            text = ""
        if not text.strip():
            flash("No text could be read. Scanned image resumes are not supported.")
            return redirect(request.path)
        total, matched, missing = score(item.description, text)
        mine = mine or Application(job_id=job_id, user_id=me.id)
        mine.score, mine.matched, mine.missing = total, ", ".join(matched), ", ".join(missing)
        db.session.add(mine)
        db.session.commit()
        flash("Resume submitted.")
        return redirect(request.path)
    ranked = []
    if me.role == "recruiter":
        ranked = Application.query.filter_by(job_id=job_id).order_by(Application.score.desc()).all()
    return render_template("job.html", job=item, ranked=ranked, mine=mine)

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
