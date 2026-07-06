import json
import os
import sqlite3
from collections import defaultdict
from datetime import datetime
from typing import Dict, List, Optional

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from fpdf import FPDF

app = Flask(__name__)
app.config["SECRET_KEY"] = "legal-drafting-management-system"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("LEGAL_DRAFTING_DB_PATH", os.path.join(BASE_DIR, "legal_docs.db"))

TEMPLATES: List[Dict[str, object]] = [
    {
        "slug": "civil-plaint",
        "title": "Civil Plaint",
        "category": "Civil Litigation",
        "description": "A structured plaint for civil suits covering facts, cause of action, and relief sought.",
        "fields": [
            {"name": "court_name", "label": "Court Name", "type": "text", "placeholder": "Court of Civil Judge"},
            {"name": "case_number", "label": "Case Number", "type": "text", "placeholder": "CS No. 123/2026"},
            {"name": "plaintiff_name", "label": "Plaintiff Name", "type": "text", "placeholder": "Mr. Rahul Sharma"},
            {"name": "plaintiff_address", "label": "Plaintiff Address", "type": "textarea", "rows": 3, "placeholder": "Full address of the plaintiff"},
            {"name": "defendant_name", "label": "Defendant Name", "type": "text", "placeholder": "Mr. Anand Verma"},
            {"name": "defendant_address", "label": "Defendant Address", "type": "textarea", "rows": 3, "placeholder": "Full address of the defendant"},
            {"name": "facts", "label": "Facts of the Case", "type": "textarea", "rows": 5, "placeholder": "Describe the case facts in a clear sequence"},
            {"name": "cause_of_action", "label": "Cause of Action", "type": "textarea", "rows": 4, "placeholder": "Set out the cause of action"},
            {"name": "relief_sought", "label": "Relief Sought", "type": "textarea", "rows": 4, "placeholder": "State the relief requested"},
        ],
        "body_template": """
IN THE COURT OF {court_name}
Case No. {case_number}

PLAINT UNDER ORDER VII RULE 1 OF THE CODE OF CIVIL PROCEDURE, 1908

Between:
{plaintiff_name}
{plaintiff_address}

And:
{defendant_name}
{defendant_address}

The plaintiff states as follows:
1. The plaintiff is a resident of the above address.
2. {facts}
3. The cause of action arose on account of {cause_of_action}.
4. The plaintiff prays for the following reliefs:
   {relief_sought}

Place:
Date:

Signature of Plaintiff
""",
    },
    {
        "slug": "written-statement",
        "title": "Written Statement",
        "category": "Civil Litigation",
        "description": "A formal written statement for responding to a plaint in civil proceedings.",
        "fields": [
            {"name": "court_name", "label": "Court Name", "type": "text", "placeholder": "Court of Civil Judge"},
            {"name": "case_number", "label": "Case Number", "type": "text", "placeholder": "CS No. 123/2026"},
            {"name": "defendant_name", "label": "Defendant Name", "type": "text", "placeholder": "Mr. Anand Verma"},
            {"name": "plaintiff_name", "label": "Plaintiff Name", "type": "text", "placeholder": "Mr. Rahul Sharma"},
            {"name": "denial", "label": "Denial and Defence", "type": "textarea", "rows": 6, "placeholder": "State the facts denied and the defence"},
            {"name": "counter_claim", "label": "Counter Claim, if any", "type": "textarea", "rows": 4, "placeholder": "Mention any counter claim"},
            {"name": "prayer", "label": "Prayer", "type": "textarea", "rows": 4, "placeholder": "State the prayer made"},
        ],
        "body_template": """
IN THE COURT OF {court_name}
Case No. {case_number}

WRITTEN STATEMENT ON BEHALF OF THE DEFENDANT

The defendant, {defendant_name}, states as under:
1. The defendant denies the allegations made by the plaintiff, {plaintiff_name}, in the plaint.
2. {denial}
3. The defendant further submits that {counter_claim}
4. The defendant therefore prays that {prayer}

Place:
Date:

Signature of Defendant
""",
    },
    {
        "slug": "affidavit",
        "title": "Affidavit",
        "category": "Evidence / Verification",
        "description": "An affidavit template for sworn statements and verification before a court or authority.",
        "fields": [
            {"name": "deponent_name", "label": "Deponent Name", "type": "text", "placeholder": "Mr. Suresh Kumar"},
            {"name": "deponent_address", "label": "Deponent Address", "type": "textarea", "rows": 3, "placeholder": "Address of the deponent"},
            {"name": "matter", "label": "Matter of the Affidavit", "type": "textarea", "rows": 6, "placeholder": "Describe the sworn facts"},
            {"name": "authority", "label": "Authority / Court", "type": "text", "placeholder": "Before the Hon'ble Court"},
            {"name": "verification", "label": "Verification Statement", "type": "textarea", "rows": 4, "placeholder": "Verification clause"},
        ],
        "body_template": """
AFFIDAVIT

I, {deponent_name}, aged about ______ years, resident of {deponent_address}, do hereby solemnly affirm and state as under:

1. That {matter}
2. That the contents stated above are true to my knowledge and belief.
3. {verification}

Verified at _________ on this ______ day of ______, 20__.

Deponent
{deponent_name}

Sworn before me
Authority: {authority}
""",
    },
    {
        "slug": "vakalatnama",
        "title": "Vakalatnama",
        "category": "Representation",
        "description": "Authority letter appointing an advocate to represent the client in court.",
        "fields": [
            {"name": "client_name", "label": "Client Name", "type": "text", "placeholder": "Mr. Ramesh Patel"},
            {"name": "client_address", "label": "Client Address", "type": "textarea", "rows": 3, "placeholder": "Address of the client"},
            {"name": "advocate_name", "label": "Advocate Name", "type": "text", "placeholder": "Adv. Priya Mehta"},
            {"name": "court_name", "label": "Court / Forum", "type": "text", "placeholder": "District Court"},
            {"name": "matter", "label": "Matter / Case", "type": "text", "placeholder": "Civil Suit No. 123/2026"},
        ],
        "body_template": """
VAKALATNAMA

I, {client_name}, resident of {client_address}, hereby appoint and authorize Advocate {advocate_name} to appear, plead, and act on my behalf in the matter {matter} before the {court_name}.

I authorize the advocate to file pleadings, applications, affidavits, and to do all acts necessary for the conduct of the said matter.

Place:
Date:

Signature of Client
{client_name}
""",
    },
    {
        "slug": "bail-application",
        "title": "Bail Application",
        "category": "Criminal Litigation",
        "description": "An application seeking bail in criminal proceedings.",
        "fields": [
            {"name": "court_name", "label": "Court Name", "type": "text", "placeholder": "Sessions Court"},
            {"name": "case_number", "label": "Case Number", "type": "text", "placeholder": "Criminal Case No. 45/2026"},
            {"name": "accused_name", "label": "Accused Name", "type": "text", "placeholder": "Mr. Amit Rao"},
            {"name": "offence", "label": "Offence", "type": "text", "placeholder": "Section 379 IPC"},
            {"name": "grounds", "label": "Grounds for Bail", "type": "textarea", "rows": 5, "placeholder": "State the grounds for seeking bail"},
            {"name": "prayer", "label": "Prayer", "type": "textarea", "rows": 4, "placeholder": "State the prayer clearly"},
        ],
        "body_template": """
IN THE COURT OF {court_name}
Case No. {case_number}

APPLICATION FOR BAIL ON BEHALF OF {accused_name}

The applicant, {accused_name}, submits that he is accused in the above case under {offence}. The applicant respectfully submits that {grounds}.

The applicant therefore prays that he may be released on bail on such terms and conditions as this Hon'ble Court may deem fit and proper.

{prayer}

Place:
Date:

Advocate for Applicant
""",
    },
    {
        "slug": "criminal-complaint",
        "title": "Criminal Complaint",
        "category": "Criminal Litigation",
        "description": "A complaint for initiating criminal proceedings before a magistrate.",
        "fields": [
            {"name": "court_name", "label": "Court Name", "type": "text", "placeholder": "Chief Judicial Magistrate"},
            {"name": "complainant_name", "label": "Complainant Name", "type": "text", "placeholder": "Ms. Neha Kapoor"},
            {"name": "accused_name", "label": "Accused Name", "type": "text", "placeholder": "Mr. Rohan Sethi"},
            {"name": "offence", "label": "Offence", "type": "text", "placeholder": "Section 406 IPC"},
            {"name": "incident", "label": "Incident Details", "type": "textarea", "rows": 6, "placeholder": "Describe the incident and facts"},
            {"name": "relief", "label": "Relief Sought", "type": "textarea", "rows": 4, "placeholder": "State the relief sought"},
        ],
        "body_template": """
IN THE COURT OF {court_name}

COMPLAINT UNDER SECTION 200 OF THE CRPC

Complainant: {complainant_name}
Accused: {accused_name}
Offence: {offence}

The complainant states that {incident}

The complainant therefore prays that {relief}

Place:
Date:

Signature of Complainant
""",
    },
    {
        "slug": "legal-notice",
        "title": "Legal Notice",
        "category": "Notice / Demand",
        "description": "A formal notice for demand, breach, or intention to sue.",
        "fields": [
            {"name": "sender_name", "label": "Sender Name", "type": "text", "placeholder": "Mr. Vivek Jain"},
            {"name": "sender_address", "label": "Sender Address", "type": "textarea", "rows": 3, "placeholder": "Address of sender"},
            {"name": "recipient_name", "label": "Recipient Name", "type": "text", "placeholder": "Mr. Deepak Singh"},
            {"name": "recipient_address", "label": "Recipient Address", "type": "textarea", "rows": 3, "placeholder": "Address of recipient"},
            {"name": "default_detail", "label": "Default / Breach Details", "type": "textarea", "rows": 5, "placeholder": "Describe the default or breach"},
            {"name": "demand", "label": "Demand", "type": "textarea", "rows": 4, "placeholder": "State the demand or compliance sought"},
        ],
        "body_template": """
LEGAL NOTICE

To,
{recipient_name}
{recipient_address}

Sir/Madam,

Under instructions from my client, {sender_name}, residing at {sender_address}, I hereby serve you with the following notice:

That {default_detail}

You are therefore called upon to {demand} within seven days from the receipt of this notice, failing which my client shall be constrained to take legal proceedings against you.

Yours faithfully,
Advocate for the Sender
""",
    },
    {
        "slug": "memorandum-of-appeal",
        "title": "Memorandum of Appeal",
        "category": "Appellate Proceedings",
        "description": "A memorandum of appeal challenging an order or judgment.",
        "fields": [
            {"name": "court_name", "label": "Appellate Court", "type": "text", "placeholder": "High Court"},
            {"name": "case_number", "label": "Case Number", "type": "text", "placeholder": "Appeal No. 120/2026"},
            {"name": "appellant_name", "label": "Appellant Name", "type": "text", "placeholder": "Mr. Arjun Rao"},
            {"name": "respondent_name", "label": "Respondent Name", "type": "text", "placeholder": "Ms. Kiran Bhatia"},
            {"name": "judgment_details", "label": "Judgment / Order Details", "type": "textarea", "rows": 5, "placeholder": "Summarize the impugned judgment"},
            {"name": "grounds", "label": "Grounds of Appeal", "type": "textarea", "rows": 5, "placeholder": "State the grounds of appeal"},
            {"name": "prayer", "label": "Prayer", "type": "textarea", "rows": 4, "placeholder": "State the relief sought"},
        ],
        "body_template": """
IN THE {court_name}
Appeal No. {case_number}

MEMORANDUM OF APPEAL

The appellant, {appellant_name}, being aggrieved by the judgment/order dated ______ passed in the above matter against the respondent, {respondent_name}, submits as follows:

1. The impugned judgment/order is erroneous because {judgment_details}
2. The appellant is aggrieved on the following grounds: {grounds}
3. The appellant therefore prays that {prayer}

Place:
Date:

Advocate for Appellant
""",
    },
    {
        "slug": "injunction-application",
        "title": "Injunction Application",
        "category": "Interim Relief",
        "description": "An application for temporary injunction pending adjudication of the main matter.",
        "fields": [
            {"name": "court_name", "label": "Court Name", "type": "text", "placeholder": "Civil Court"},
            {"name": "case_number", "label": "Case Number", "type": "text", "placeholder": "CS No. 500/2026"},
            {"name": "applicant_name", "label": "Applicant Name", "type": "text", "placeholder": "Mr. Nikhil Desai"},
            {"name": "opponent_name", "label": "Opponent Name", "type": "text", "placeholder": "Mr. Sanjay Khanna"},
            {"name": "irreparable_harm", "label": "Irreparable Harm", "type": "textarea", "rows": 5, "placeholder": "Explain the irreparable harm"},
            {"name": "balance_of_convenience", "label": "Balance of Convenience", "type": "textarea", "rows": 4, "placeholder": "Explain balance of convenience"},
            {"name": "prayer", "label": "Prayer", "type": "textarea", "rows": 4, "placeholder": "State the interim relief sought"},
        ],
        "body_template": """
IN THE COURT OF {court_name}
Case No. {case_number}

APPLICATION FOR TEMPORARY INJUNCTION

The applicant, {applicant_name}, respectfully submits that irreparable harm will be caused if the relief is not granted. {irreparable_harm}

The balance of convenience also lies in favour of the applicant because {balance_of_convenience}

The applicant therefore prays that {prayer}

Place:
Date:

Advocate for Applicant
""",
    },
    {
        "slug": "property-sale-agreement",
        "title": "Property Sale Agreement",
        "category": "Contracts / Conveyancing",
        "description": "A sale agreement for transfer of immovable property between parties.",
        "fields": [
            {"name": "seller_name", "label": "Seller Name", "type": "text", "placeholder": "Mr. Ashok Kumar"},
            {"name": "buyer_name", "label": "Buyer Name", "type": "text", "placeholder": "Ms. Pooja Singh"},
            {"name": "property_details", "label": "Property Details", "type": "textarea", "rows": 4, "placeholder": "Describe the property fully"},
            {"name": "consideration", "label": "Sale Consideration", "type": "text", "placeholder": "Rs. 25,00,000/-"},
            {"name": "payment_terms", "label": "Payment Terms", "type": "textarea", "rows": 4, "placeholder": "State the payment schedule"},
            {"name": "possession_date", "label": "Possession Date", "type": "text", "placeholder": "10th July 2026"},
        ],
        "body_template": """
SALE AGREEMENT

This agreement is made on ________ between {seller_name} and {buyer_name}.

The property described as {property_details} shall be sold for a total consideration of {consideration}.

The payment shall be made as under:
{payment_terms}

The possession of the property shall be delivered on {possession_date}.

Both parties agree to abide by the terms of this agreement.

Date:
Place:

Seller
Buyer
""",
    },
]


def init_db() -> None:
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                slug TEXT NOT NULL,
                content TEXT NOT NULL,
                data TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS cases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                client_name TEXT NOT NULL,
                case_title TEXT NOT NULL,
                case_number TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
            """
        )
        conn.commit()


init_db()


def get_db_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def login_required(view):
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    wrapped.__name__ = view.__name__
    return wrapped


def get_template(slug: str) -> Optional[Dict[str, object]]:
    for template in TEMPLATES:
        if template["slug"] == slug:
            return template
    return None


def render_document(template: Dict[str, object], values: Dict[str, str]) -> str:
    fields = template.get("fields", [])
    safe_values = {field["name"]: values.get(field["name"], "") for field in fields}
    safe_values.update(values)
    return template["body_template"].format_map(defaultdict(str, safe_values))


@app.route("/")
def index() -> str:
    return render_template("index.html", templates=TEMPLATES, user=session.get("user_id"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "").strip()

        if not username or not email or not password:
            flash("All fields are required.", "error")
            return redirect(url_for("register"))

        with get_db_connection() as conn:
            existing = conn.execute("SELECT id FROM users WHERE username = ? OR email = ?", (username, email)).fetchone()
            if existing:
                flash("Username or email already exists.", "error")
                return redirect(url_for("register"))

            conn.execute(
                "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                (username, email, generate_password_hash(password)),
            )
            user_id = conn.execute("SELECT last_insert_rowid() as id").fetchone()["id"]

        session["user_id"] = user_id
        session["username"] = username
        session["email"] = email
        flash("Account created successfully. Welcome!", "success")
        return redirect(url_for("index"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        with get_db_connection() as conn:
            user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["email"] = user["email"]
            flash("Welcome back.", "success")
            return redirect(url_for("index"))

        flash("Invalid username or password.", "error")
        return redirect(url_for("login"))

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))


@app.route("/template/<slug>", methods=["GET", "POST"])
def template_detail(slug: str):
    template = get_template(slug)
    if template is None:
        abort(404)

    saved_id = request.args.get("saved_id")
    values: Dict[str, str] = {}
    preview_content = ""

    if request.method == "POST":
        values = request.form.to_dict()
        preview_content = render_document(template, values)

        if request.form.get("action") == "save":
            if "user_id" not in session:
                flash("Please log in first.", "error")
                return redirect(url_for("login"))

            title = values.get("document_title") or template["title"]
            data_json = json.dumps(values, ensure_ascii=False)
            with get_db_connection() as conn:
                existing_id = request.args.get("saved_id")
                if existing_id:
                    conn.execute(
                        "UPDATE saved_documents SET title = ?, slug = ?, content = ?, data = ? WHERE id = ? AND user_id = ?",
                        (title, slug, preview_content, data_json, existing_id, session["user_id"]),
                    )
                    flash("Draft updated successfully.", "success")
                else:
                    conn.execute(
                        "INSERT INTO saved_documents (user_id, title, slug, content, data, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                        (session["user_id"], title, slug, preview_content, data_json, datetime.utcnow().isoformat()),
                    )
                    flash("Draft saved successfully.", "success")
            return redirect(url_for("saved_documents"))

    elif saved_id:
        with get_db_connection() as conn:
            document = conn.execute("SELECT * FROM saved_documents WHERE id = ?", (saved_id,)).fetchone()
        if document is not None:
            values = json.loads(document["data"])
            preview_content = document["content"]

    return render_template(
        "template_detail.html",
        template=template,
        values=values,
        preview_content=preview_content,
        user=session.get("user_id"),
    )


@app.route("/saved-documents")
@login_required
def saved_documents() -> str:
    search = request.args.get("search", "").strip()
    with get_db_connection() as conn:
        if search:
            documents = conn.execute(
                "SELECT * FROM saved_documents WHERE user_id = ? AND (title LIKE ? OR content LIKE ? OR slug LIKE ?) ORDER BY id DESC",
                (session["user_id"], f"%{search}%", f"%{search}%", f"%{search}%"),
            ).fetchall()
        else:
            documents = conn.execute(
                "SELECT * FROM saved_documents WHERE user_id = ? ORDER BY id DESC",
                (session["user_id"],),
            ).fetchall()
    return render_template("saved_documents.html", documents=documents, user=session.get("user_id"), search=search)


@app.route("/case", methods=["GET", "POST"])
@login_required
def manage_case():
    if request.method == "POST":
        client_name = request.form.get("client_name", "").strip()
        case_title = request.form.get("case_title", "").strip()
        case_number = request.form.get("case_number", "").strip()

        if client_name and case_title and case_number:
            with get_db_connection() as conn:
                conn.execute(
                    "INSERT INTO cases (user_id, client_name, case_title, case_number) VALUES (?, ?, ?, ?)",
                    (session["user_id"], client_name, case_title, case_number),
                )
            flash("Case added successfully.", "success")
            return redirect(url_for("case_list"))

        flash("All case fields are required.", "error")

    return render_template("case_form.html", user=session.get("user_id"))


@app.route("/cases")
@login_required
def case_list():
    with get_db_connection() as conn:
        cases = conn.execute(
            "SELECT * FROM cases WHERE user_id = ? ORDER BY id DESC",
            (session["user_id"],),
        ).fetchall()
    return render_template("case_list.html", cases=cases, user=session.get("user_id"))


@app.route("/draft/<int:document_id>/delete", methods=["POST"])
@login_required
def delete_draft(document_id: int):
    with get_db_connection() as conn:
        conn.execute(
            "DELETE FROM saved_documents WHERE id = ? AND user_id = ?",
            (document_id, session["user_id"]),
        )
    flash("Draft deleted successfully.", "success")
    return redirect(url_for("saved_documents"))


@app.route("/draft/<int:document_id>/duplicate", methods=["POST"])
@login_required
def duplicate_draft(document_id: int):
    with get_db_connection() as conn:
        document = conn.execute(
            "SELECT * FROM saved_documents WHERE id = ? AND user_id = ?",
            (document_id, session["user_id"]),
        ).fetchone()

        if document is None:
            abort(404)

        conn.execute(
            "INSERT INTO saved_documents (user_id, title, slug, content, data, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (
                session["user_id"],
                f"Copy of {document['title']}",
                document["slug"],
                document["content"],
                document["data"],
                datetime.utcnow().isoformat(),
            ),
        )

    flash("Draft duplicated successfully.", "success")
    return redirect(url_for("saved_documents"))


@app.route("/export-pdf/<int:document_id>")
@login_required
def export_pdf(document_id: int):
    with get_db_connection() as conn:
        document = conn.execute(
            "SELECT * FROM saved_documents WHERE id = ? AND user_id = ?",
            (document_id, session["user_id"]),
        ).fetchone()

    if document is None:
        abort(404)

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(0, 8, document["content"])
    response = pdf.output(dest="S")
    return response, 200, {"Content-Type": "application/pdf", "Content-Disposition": f"attachment; filename={document['title']}.pdf"}


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
