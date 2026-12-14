import os
import secrets
from dotenv import load_dotenv

load_dotenv()
from datetime import datetime, date
from pathlib import Path
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from werkzeug.security import check_password_hash

BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
PDF_DIR = INSTANCE_DIR / "issued_pdfs"
INSTANCE_DIR.mkdir(exist_ok=True)
PDF_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY") or secrets.token_hex(32)

database_url = os.getenv("DATABASE_URL", f"sqlite:///{(INSTANCE_DIR / 'etunes_portal.db').as_posix()}")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
elif database_url.startswith("postgresql://"):
    database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "etuneshr")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
ADMIN_PASSWORD_HASH = os.getenv("ADMIN_PASSWORD_HASH", "")

class OfferRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(40), unique=True, nullable=False)
    employee_id = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(140), nullable=False)
    email = db.Column(db.String(180), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    designation = db.Column(db.String(120), nullable=False)
    department = db.Column(db.String(120), nullable=False)
    joining_date = db.Column(db.Date, nullable=False)
    issue_date = db.Column(db.Date, nullable=False)
    monthly_salary = db.Column(db.Float, nullable=False)
    work_location = db.Column(db.String(300), nullable=False)
    address = db.Column(db.String(500), nullable=False)
    status = db.Column(db.String(20), default="Pending", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime)
    pdf_filename = db.Column(db.String(255))

def hr_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("hr_logged_in"):
            return redirect(url_for("admin_login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        required = ["employee_id", "name", "email", "phone", "designation",
                    "department", "joining_date", "monthly_salary", "work_location", "address"]
        missing = [key for key in required if not request.form.get(key, "").strip()]
        if missing:
            flash("Please complete every field before submitting.", "error")
            return render_template("index.html", form=request.form)
        try:
            joining = date.fromisoformat(request.form["joining_date"])
            salary = float(request.form["monthly_salary"])
            if salary <= 0:
                raise ValueError
        except (ValueError, TypeError):
            flash("Please enter a valid joining date and monthly salary.", "error")
            return render_template("index.html", form=request.form)

        employee_id = request.form["employee_id"].strip()
        if OfferRequest.query.filter_by(employee_id=employee_id).first():
            flash("This Employee ID is already registered. Please contact HR.", "error")
            return render_template("index.html", form=request.form)

        record = OfferRequest(
            reference=f"EEM-{datetime.now():%y%m%d}-{secrets.token_hex(3).upper()}",
            employee_id=employee_id,
            name=request.form["name"].strip(),
            email=request.form["email"].strip(),
            phone=request.form["phone"].strip(),
            designation=request.form["designation"].strip(),
            department=request.form["department"].strip(),
            joining_date=joining,
            issue_date=date.today(),
            monthly_salary=salary,
            work_location=request.form["work_location"].strip(),
            address=request.form["address"].strip()
        )
        db.session.add(record)
        db.session.commit()
        return redirect(url_for("submitted", reference=record.reference))
    return render_template("index.html", form={})

@app.route("/submitted/<reference>")
def submitted(reference):
    item = OfferRequest.query.filter_by(reference=reference).first_or_404()
    return render_template("submitted.html", item=item)

@app.route("/hr/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        valid_password = False
        if ADMIN_PASSWORD_HASH:
            try:
                valid_password = check_password_hash(ADMIN_PASSWORD_HASH, password)
            except ValueError:
                valid_password = False
        elif ADMIN_PASSWORD:
            valid_password = secrets.compare_digest(ADMIN_PASSWORD, password)
        if username == ADMIN_USERNAME and valid_password:
            session.clear()
            session["hr_logged_in"] = True
            return redirect(url_for("admin_dashboard"))
        flash("Incorrect HR login details.", "error")
    return render_template("login.html")

@app.route("/hr/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("admin_login"))

@app.route("/hr")
@hr_required
def admin_dashboard():
    status = request.args.get("status", "All")
    query = OfferRequest.query
    if status in ("Pending", "Approved", "Rejected", "Issued"):
        query = query.filter_by(status=status)
    items = query.order_by(OfferRequest.created_at.desc()).all()
    return render_template("dashboard.html", items=items, active=status)

@app.route("/hr/<int:item_id>/review", methods=["POST"])
@hr_required
def review(item_id):
    item = OfferRequest.query.get_or_404(item_id)
    action = request.form.get("action")
    if action == "reject":
        item.status = "Rejected"
        item.reviewed_at = datetime.utcnow()
        db.session.commit()
        flash(f"Request {item.reference} rejected.", "success")
    elif action == "approve":
        item.status = "Approved"
        item.reviewed_at = datetime.utcnow()
        db.session.commit()
        flash(f"Request {item.reference} approved. You can now issue the appointment letter.", "success")
    return redirect(url_for("admin_dashboard", status="Pending"))

def create_pdf(item):
    from offer_letter_generator import generate
    filename = f"{secure_filename(item.employee_id)}_Appointment_Letter.pdf"
    path = PDF_DIR / filename
    generate({
        "employee_id": item.employee_id,
        "name": item.name,
        "designation": item.designation,
        "department": item.department,
        "joining_date": item.joining_date,
        "issue_date": item.issue_date,
        "monthly_salary": item.monthly_salary,
        "work_location": item.work_location,
        "email": item.email,
        "phone": item.phone,
        "address": item.address,
    }, path)
    item.pdf_filename = filename
    if item.status != "Rejected":
        item.status = "Issued"
    db.session.commit()
    return path

@app.route("/hr/<int:item_id>/issue", methods=["POST"])
@hr_required
def issue_pdf(item_id):
    item = OfferRequest.query.get_or_404(item_id)
    if item.status != "Approved":
        abort(403)
    path = create_pdf(item)
    return send_file(path, as_attachment=True, download_name=path.name)

@app.route("/hr/<int:item_id>/download")
@hr_required
def download_pdf(item_id):
    item = OfferRequest.query.get_or_404(item_id)
    if item.status not in ("Issued", "Approved"):
        abort(404)
    filename = secure_filename(item.pdf_filename or f"{item.employee_id}_Appointment_Letter.pdf")
    path = PDF_DIR / filename
    # Render's free filesystem may be reset after a restart/redeploy.
    # Rebuild the PDF from the employee record when the file is absent.
    if not path.exists():
        path = create_pdf(item)
    return send_file(path, as_attachment=True, download_name=path.name)

@app.get("/health")
def health():
    return {"status": "ok"}

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)), debug=os.getenv("FLASK_DEBUG") == "1")
