"""
SchoolHub - School Management System (works for any school)
Streamlit UI  |  Analytics dashboard  |  "Guru" AI chatbot (24x7)

Run:  python -m streamlit run app.py
"""
import html
import json
import os
import random
import re
import time
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

try:
    import anthropic
except ImportError:  # Guru still works in offline mode
    anthropic = None

# ----------------------------------------------------------------------------
# Config  (school name / year / pass mark are editable from the Settings page)
# ----------------------------------------------------------------------------
APP_NAME = "SchoolHub"
AUTHOR = "Aniket Tanwar"
DB_PATH = Path("School_data.json")
MODEL = "claude-sonnet-5-5"
SUBJECTS = ["Mathematics", "Science", "English", "Hindi", "Computer Science", "Social Science"]
PALETTE = ["#243B6B", "#FFB400", "#FF6B6B", "#2EC4B6", "#7C5CFC", "#4CAF50"]
GRADE_ORDER = ["A+", "A", "B", "C", "D", "F"]
GRADE_COLORS = {"A+": "#2E7D32", "A": "#66BB6A", "B": "#F59E0B", "C": "#F97316", "D": "#EF5350", "F": "#B71C1C"}
PAGES = ["🏠 Dashboard", "🎓 Students", "👩‍🏫 Teachers", "📝 Grades", "🤖 Ask Guru", "⚙️ Settings"]

# Make sure the light theme file exists (takes effect the next time the app starts)
try:
    _cfg = Path(".streamlit/config.toml")
    if not _cfg.exists():
        _cfg.parent.mkdir(exist_ok=True)
        _cfg.write_text(
            '[theme]\nbase = "light"\nprimaryColor = "#243B6B"\nbackgroundColor = "#F4F7FB"\n'
            'secondaryBackgroundColor = "#FFFFFF"\ntextColor = "#1F2937"\n', encoding="utf-8")
except OSError:
    pass

st.set_page_config(page_title=f"{APP_NAME} | School Management", page_icon="🎓", layout="wide")


# ----------------------------------------------------------------------------
# Database layer (same JSON schema as the original console project)
# ----------------------------------------------------------------------------
def load_data():
    if DB_PATH.exists():
        try:
            content = DB_PATH.read_text(encoding="utf-8").strip()
            if content:
                d = json.loads(content)
                d.setdefault("Students", [])
                d.setdefault("Teachers", [])
                d.setdefault("Settings", {})
                return d
        except json.JSONDecodeError:
            pass
    return {"Students": [], "Teachers": [], "Settings": {}}


def save_data(data):
    DB_PATH.write_text(json.dumps(data, indent=4), encoding="utf-8")


if "data" not in st.session_state:
    st.session_state.data = load_data()


def D():
    return st.session_state.data


def _default_year():
    n = datetime.now()
    y = n.year if n.month >= 4 else n.year - 1
    return f"{y}-{str(y + 1)[-2:]}"


def settings():
    s = D().setdefault("Settings", {})
    s.setdefault("school_name", "Your School Name")
    s.setdefault("academic_year", _default_year())
    s.setdefault("pass_mark", 40)
    return s


def school_name():
    return settings()["school_name"].strip() or "Your School Name"


# ----------------------------------------------------------------------------
# OOP domain layer (Person -> Student / Teacher)
# ----------------------------------------------------------------------------
class Person(ABC):
    @abstractmethod
    def get_role(self):
        ...

    @abstractmethod
    def register(self, data, **details):
        ...

    @staticmethod
    def valid_email(email):
        return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip()))


class Student(Person):
    def get_role(self):
        return "Student"

    def register(self, data, name, age, email, roll_no):
        name, email, roll_no = name.strip(), email.strip(), roll_no.strip()
        if not name or not roll_no:
            return False, "Name and roll number are required."
        if not self.valid_email(email):
            return False, "Please enter a valid email address."
        if any(s["roll_no"].lower() == roll_no.lower() for s in data["Students"]):
            return False, f"Roll number {roll_no} already exists."
        data["Students"].append(
            {"name": name, "age": int(age), "email": email, "roll_no": roll_no, "grades": {}}
        )
        save_data(data)
        return True, f"Student {name} registered 🎉"

    def add_grade(self, data, roll_no, subject, marks):
        subject = subject.strip()
        if not subject:
            return False, "Please enter a subject."
        for s in data["Students"]:
            if s["roll_no"] == roll_no:
                s["grades"][subject] = float(marks)
                save_data(data)
                return True, f"{subject}: {marks:g} saved for {s['name']} ✅"
        return False, "Student not found."

    def delete(self, data, roll_no):
        data["Students"] = [s for s in data["Students"] if s["roll_no"] != roll_no]
        save_data(data)


class Teacher(Person):
    def get_role(self):
        return "Teacher"

    def register(self, data, name, age, email, subject, emp_id):
        name, email, subject, emp_id = name.strip(), email.strip(), subject.strip(), emp_id.strip()
        if not name or not emp_id or not subject:
            return False, "Name, subject and employee ID are required."
        if not self.valid_email(email):
            return False, "Please enter a valid email address."
        if any(t["emp_id"].lower() == emp_id.lower() for t in data["Teachers"]):
            return False, f"Employee ID {emp_id} already exists."
        data["Teachers"].append(
            {"name": name, "age": int(age), "email": email, "emp_id": emp_id, "subject": subject}
        )
        save_data(data)
        return True, f"Teacher {name} registered 🎉"

    def delete(self, data, emp_id):
        data["Teachers"] = [t for t in data["Teachers"] if t["emp_id"] != emp_id]
        save_data(data)


student_svc, teacher_svc = Student(), Teacher()


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------
def avg_of(rec):
    g = rec.get("grades", {})
    return round(sum(g.values()) / len(g), 1) if g else 0.0


def letter(avg):
    if not avg or avg <= 0:
        return "—"
    for cut, g in [(90, "A+"), (80, "A"), (70, "B"), (60, "C"), (40, "D")]:
        if avg >= cut:
            return g
    return "F"


def students_df(data):
    rows = [
        {"Roll No": s["roll_no"], "Name": s["name"], "Age": s["age"], "Email": s["email"],
         "Subjects": len(s.get("grades", {})), "Average": avg_of(s), "Grade": letter(avg_of(s))}
        for s in data["Students"]
    ]
    return pd.DataFrame(rows, columns=["Roll No", "Name", "Age", "Email", "Subjects", "Average", "Grade"])


def teachers_df(data):
    rows = [{"Emp ID": t["emp_id"], "Name": t["name"], "Age": t["age"], "Email": t["email"],
             "Subject": t.get("subject", "—")} for t in data["Teachers"]]
    return pd.DataFrame(rows, columns=["Emp ID", "Name", "Age", "Email", "Subject"])


def grades_df(data):
    rows = [
        {"Student": f"{s['name']} ({s['roll_no']})", "Name": s["name"], "Subject": sub, "Marks": m}
        for s in data["Students"] for sub, m in s.get("grades", {}).items()
    ]
    return pd.DataFrame(rows, columns=["Student", "Name", "Subject", "Marks"])


def html_block(s):
    """Collapse indentation so Streamlit markdown never treats HTML as a code block."""
    return "".join(line.strip() for line in s.splitlines())


def esc(x):
    return html.escape(str(x))


def html_table(df, bar_col=None, max_h=430):
    """Theme-proof table (plain HTML, so text colour can never turn white-on-white)."""
    if df.empty:
        return '<div class="empty-box">No records found.</div>'
    head = "".join(f"<th>{esc(c)}</th>" for c in df.columns)
    body = ""
    for _, r in df.iterrows():
        tds = ""
        for c in df.columns:
            v = r[c]
            if c == bar_col:
                pct = max(0.0, min(100.0, float(v)))
                tds += f'<td><div class="bar"><span style="width:{pct}%"></span></div><b>{pct:.1f}</b></td>'
            elif c == "Grade":
                tds += f'<td><span class="gbadge" style="background:{GRADE_COLORS.get(v, "#94a3b8")}">{esc(v)}</span></td>'
            else:
                tds += f"<td>{esc(v)}</td>"
        body += f"<tr>{tds}</tr>"
    return html_block(
        f'<div class="tbl-wrap" style="max-height:{max_h}px"><table class="tbl">'
        f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>")


def show_fig(fig, height=320, legend=False):
    fig.update_layout(
        template="plotly_white", height=height, margin=dict(l=10, r=10, t=30, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Nunito, sans-serif", color="#374151", size=13), showlegend=legend)
    st.plotly_chart(fig, width="stretch", theme=None)


def hero(title, subtitle, tag=None):
    tag = tag or f"🏫 {school_name()} · {settings()['academic_year']}"
    st.markdown(html_block(
        f"""<div class="hero"><span class="hero-tag">{esc(tag)}</span>
        <div class="hero-title">{title}</div><div class="hero-sub">{subtitle}</div>
        <div class="hero-doodle">✏️ 📐 📚 🎒</div></div>"""), unsafe_allow_html=True)


def kpi(icon, label, value, color):
    return html_block(
        f"""<div class="kpi"><div class="kpi-ico" style="background:{color}22;color:{color}">{icon}</div>
        <div><div class="kpi-val">{value}</div><div class="kpi-lbl">{label}</div></div></div>""")


def flash(msg):
    st.session_state["flash"] = msg


def go(page):
    st.session_state.page = page


# ----------------------------------------------------------------------------
# Demo data (so the dashboard looks full in screenshots)
# ----------------------------------------------------------------------------
DEMO_STUDENTS = ["Aarav Sharma", "Ananya Gupta", "Rohan Verma", "Priya Singh", "Kabir Malhotra",
                 "Ishita Jain", "Vihaan Tyagi", "Sneha Rawat", "Arjun Chauhan", "Diya Mittal",
                 "Reyansh Saini", "Meera Kapoor"]
DEMO_TEACHERS = [("Mrs. Sunita Rao", "Mathematics"), ("Mr. Rajesh Kumar", "Science"),
                 ("Ms. Neha Bansal", "English"), ("Mr. Amit Tomar", "Computer Science"),
                 ("Mrs. Kavita Joshi", "Hindi"), ("Mr. Deepak Nagar", "Social Science")]


def load_demo(data):
    rng = random.Random(7)
    added = 0
    slug = lambda n: re.sub(r"[^a-z]+", ".", n.lower()).strip(".")
    for i, name in enumerate(DEMO_STUDENTS):
        roll = f"S{101 + i}"
        if any(s["roll_no"] == roll for s in data["Students"]):
            continue
        base = rng.randint(55, 92)
        grades = {sub: float(min(100, max(30, base + rng.randint(-12, 10)))) for sub in SUBJECTS}
        data["Students"].append({"name": name, "age": rng.randint(11, 16),
                                 "email": f"{slug(name)}@school.edu", "roll_no": roll, "grades": grades})
        added += 1
    for i, (name, subj) in enumerate(DEMO_TEACHERS):
        emp = f"T{201 + i}"
        if any(t["emp_id"] == emp for t in data["Teachers"]):
            continue
        data["Teachers"].append({"name": name, "age": rng.randint(28, 52),
                                 "email": f"{slug(name)}@school.edu", "emp_id": emp, "subject": subj})
        added += 1
    save_data(data)
    return added


# ----------------------------------------------------------------------------
# Styling: modern school theme. Every text / input colour is forced, so the UI
# stays readable in light mode, dark mode or any custom Streamlit theme.
# ----------------------------------------------------------------------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700&family=Fredoka:wght@500;600&display=swap');
:root { color-scheme: light; }
html, body, [class*="css"], .stApp { font-family: 'Nunito', sans-serif; }
.stApp {
  background-color: #F4F7FB;
  background-image: radial-gradient(#dbe4f0 1.2px, transparent 1.2px);
  background-size: 24px 24px;
}
.block-container { padding-top: 2rem; max-width: 1250px; }
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"] * { color: #334155 !important; }

/* ---------- readable text in the main area ---------- */
[data-testid="stMain"] [data-testid="stMarkdownContainer"] :is(p, li, strong, em, h1, h2, h3, h4) { color: #1F2937; }
[data-testid="stMain"] [data-testid="stWidgetLabel"], [data-testid="stMain"] [data-testid="stWidgetLabel"] * { color: #1F2937 !important; font-weight: 600; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * { color: #64748B !important; }
[data-testid="stAlert"] * { color: #1F2937 !important; }
[data-testid="stCheckbox"] * { color: #1F2937 !important; }

/* ---------- inputs: always white box + dark text ---------- */
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {
  background-color: #FFFFFF !important; border-color: #CBD5E1 !important; border-radius: 10px !important;
}
input, textarea { color: #111827 !important; -webkit-text-fill-color: #111827 !important; caret-color: #111827 !important; background: transparent !important; }
input::placeholder, textarea::placeholder { color: #6B7280 !important; -webkit-text-fill-color: #6B7280 !important; opacity: 1 !important; }
[data-baseweb="select"] * { color: #111827 !important; }
[data-baseweb="select"] svg { fill: #475569 !important; }
[data-testid="stNumberInputStepUp"], [data-testid="stNumberInputStepDown"] { background: #F1F5F9 !important; }
[data-testid="stNumberInputStepUp"] *, [data-testid="stNumberInputStepDown"] * { color: #111827 !important; fill: #111827 !important; }
[data-baseweb="popover"] ul, [data-baseweb="popover"] [role="listbox"], [data-baseweb="menu"] { background: #FFFFFF !important; }
[data-baseweb="popover"] li { background: #FFFFFF !important; }
[data-baseweb="popover"] li, [data-baseweb="popover"] li * { color: #111827 !important; }
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] li[aria-selected="true"] { background: #E0E7FF !important; }
[data-testid="stChatInput"], [data-testid="stChatInput"] > div { background: #FFFFFF !important; border-radius: 14px !important; }
[data-testid="stChatInput"] { border: 1px solid #CBD5E1; }
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: transparent !important; }

/* ---------- buttons ---------- */
[data-testid="stMain"] [data-testid^="stBaseButton-secondary"] { background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 10px; }
[data-testid="stMain"] [data-testid^="stBaseButton-secondary"] * { color: #243B6B !important; font-weight: 600; }
[data-testid="stMain"] [data-testid^="stBaseButton-secondary"]:hover { border-color: #FFB400; background: #FFF8E1; }
[data-testid="stMain"] [data-testid^="stBaseButton-primary"] { background: #243B6B; border: none; border-radius: 10px; }
[data-testid="stMain"] [data-testid^="stBaseButton-primary"] * { color: #FFFFFF !important; font-weight: 600; }
[data-testid="stMain"] [data-testid^="stBaseButton-primary"]:hover { background: #1B2D52; }

/* ---------- tabs / expander / containers ---------- */
[data-testid="stMain"] button[data-baseweb="tab"] p { color: #475569 !important; font-weight: 700; }
[data-testid="stMain"] button[data-baseweb="tab"][aria-selected="true"] p { color: #243B6B !important; }
[data-baseweb="tab-highlight"] { background: #FFB400 !important; }
[data-testid="stExpander"] { background: #FFFFFF; border: 1px solid #E2E8F0 !important; border-radius: 12px; }
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary * { color: #1F2937 !important; }
[data-testid="stVerticalBlockBorderWrapper"] {
  background: #FFFFFF; border-radius: 18px !important; border: 1px solid #E2E8F0 !important;
  box-shadow: 0 6px 18px rgba(36,59,107,.07);
}
[data-testid="stForm"] { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 18px; }

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #243B6B 0%, #16264A 100%); }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] * { color: #EAF0FF; }
[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.18); }
[data-testid="stSidebar"] div[role="radiogroup"] label {
  background: rgba(255,255,255,.08); padding: 10px 14px; border-radius: 12px; margin-bottom: 6px; width: 100%; transition: all .15s;
}
[data-testid="stSidebar"] div[role="radiogroup"] label * { color: #EAF0FF !important; }
[data-testid="stSidebar"] div[role="radiogroup"] label:hover { background: rgba(255,180,0,.28); }
[data-testid="stSidebar"] div[role="radiogroup"] label > div:first-child { display: none; }
[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) { background: #FFB400; box-shadow: 0 4px 12px rgba(0,0,0,.28); }
[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) * { color: #16264A !important; font-weight: 700; }
[data-testid="stSidebar"] [data-testid^="stBaseButton"] { background: #FFB400; border: none; border-radius: 10px; width: 100%; }
[data-testid="stSidebar"] [data-testid^="stBaseButton"] * { color: #16264A !important; font-weight: 700; }
.brand { text-align: center; padding: 6px 0 4px; }
.brand .logo { font-size: 2.8rem; line-height: 1.1; }
.brand .name { font-family: 'Fredoka', sans-serif; font-size: 1.7rem; color: #FFB400 !important; }
.brand .sub { font-size: .8rem; opacity: .85; padding: 0 6px; }
.status-pill { font-size: .78rem; background: rgba(255,255,255,.12); padding: 6px 12px; border-radius: 20px; text-align: center; }

/* ---------- hero ---------- */
.hero {
  background: linear-gradient(120deg, #243B6B 0%, #3F5FA8 60%, #5B7FD1 100%);
  border-radius: 22px; padding: 26px 32px; position: relative; overflow: hidden;
  box-shadow: 0 12px 28px rgba(36,59,107,.28); margin-bottom: 22px;
}
.hero:before { content: ""; position: absolute; right: -50px; top: -60px; width: 220px; height: 220px; border-radius: 50%; background: rgba(255,180,0,.22); }
.hero:after { content: ""; position: absolute; right: 120px; bottom: -80px; width: 180px; height: 180px; border-radius: 50%; background: rgba(255,255,255,.10); }
.hero-tag { display: inline-block; background: #FFB400; color: #16264A; padding: 3px 14px; border-radius: 20px; font-weight: 700; font-size: .78rem; margin-bottom: 10px; position: relative; z-index: 1; }
.hero-title { font-family: 'Fredoka', sans-serif; font-size: 2.5rem; color: #FFFFFF; line-height: 1.15; position: relative; z-index: 1; }
.hero-sub { color: #DCE6FF; margin-top: 4px; position: relative; z-index: 1; }
.hero-doodle { position: absolute; right: 28px; bottom: 14px; font-size: 1.9rem; z-index: 1; letter-spacing: 6px; }

/* ---------- KPI ---------- */
.kpi { background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 18px; padding: 16px 18px; display: flex; align-items: center; gap: 14px; box-shadow: 0 6px 18px rgba(36,59,107,.07); height: 100%; }
.kpi-ico { width: 50px; height: 50px; border-radius: 14px; display: flex; align-items: center; justify-content: center; font-size: 1.5rem; flex: none; }
.kpi-val { font-family: 'Fredoka', sans-serif; font-size: 1.7rem; color: #16264A; line-height: 1.1; }
.kpi-lbl { font-size: .74rem; color: #64748B; text-transform: uppercase; letter-spacing: .07em; font-weight: 700; }
.sec-title { font-family: 'Fredoka', sans-serif; font-size: 1.25rem; color: #243B6B; margin-bottom: 2px; }

/* ---------- leaderboard ---------- */
.lb-row { display: flex; align-items: center; gap: 10px; padding: 9px 4px; border-bottom: 1px dashed #E2E8F0; }
.lb-row:last-child { border-bottom: none; }
.lb-name { flex: 1; font-weight: 700; color: #1F2937; }
.lb-score { background: #243B6B; color: #FFB400; padding: 2px 12px; border-radius: 20px; font-weight: 700; font-size: .85rem; }

/* ---------- HTML table ---------- */
.tbl-wrap { overflow: auto; border: 1px solid #E2E8F0; border-radius: 14px; background: #FFFFFF; }
.tbl { width: 100%; border-collapse: collapse; font-size: .9rem; }
.tbl th { position: sticky; top: 0; background: #243B6B; color: #FFFFFF !important; text-align: left; padding: 10px 14px; font-weight: 700; white-space: nowrap; }
.tbl td { padding: 9px 14px; color: #1F2937 !important; border-bottom: 1px solid #EEF2F7; white-space: nowrap; }
.tbl tbody tr:nth-child(even) td { background: #F8FAFD; }
.tbl tbody tr:hover td { background: #FFF8E1; }
.bar { display: inline-block; width: 70px; height: 8px; background: #E2E8F0; border-radius: 6px; margin-right: 8px; vertical-align: middle; overflow: hidden; }
.bar span { display: block; height: 100%; background: linear-gradient(90deg, #2EC4B6, #4CAF50); }
.gbadge { color: #FFFFFF !important; padding: 2px 11px; border-radius: 20px; font-weight: 700; font-size: .8rem; }
.empty-box { padding: 24px; text-align: center; color: #64748B; background: #FFFFFF; border: 1px dashed #CBD5E1; border-radius: 14px; }

/* ---------- teacher + report cards ---------- */
.tcard { background: #FFFFFF; border-radius: 18px; padding: 18px; border: 1px solid #E2E8F0; box-shadow: 0 6px 18px rgba(36,59,107,.07); text-align: center; margin-bottom: 14px; border-top: 6px solid #FFB400; }
.avatar { width: 62px; height: 62px; border-radius: 50%; background: #243B6B; color: #FFB400; display: flex; align-items: center; justify-content: center; font-family: 'Fredoka', sans-serif; font-size: 1.5rem; margin: 0 auto 8px; border: 3px solid #FFB400; }
.tname { font-weight: 700; color: #16264A; }
.chip { display: inline-block; background: #FFF3C4; color: #7A5B00; padding: 2px 12px; border-radius: 20px; font-size: .78rem; font-weight: 700; margin: 6px 0; }
.tmeta { font-size: .82rem; color: #64748B; }
.report { background: #FFFFFF; border: 2px solid #243B6B; border-radius: 16px; padding: 20px 24px; position: relative; color: #1F2937; }
.report:before { content: "REPORT CARD"; position: absolute; top: -13px; left: 20px; background: #FF6B6B; color: #FFFFFF; font-size: .72rem; letter-spacing: .15em; padding: 3px 12px; border-radius: 6px; font-weight: 700; }
.report .rname { font-family: 'Fredoka', sans-serif; font-size: 1.8rem; color: #243B6B; }
.report .rgrade { float: right; font-family: 'Fredoka', sans-serif; font-size: 3rem; color: #FF6B6B; line-height: 1; }

/* ---------- chat ---------- */
[data-testid="stChatMessage"] { background: #FFFFFF; border-radius: 16px; border: 1px solid #E2E8F0; padding: 12px 16px; }
[data-testid="stChatMessage"] :is(p, li, strong, em, span, h1, h2, h3, h4) { color: #1F2937 !important; }
.online { display: inline-block; width: 10px; height: 10px; background: #22C55E; border-radius: 50%; box-shadow: 0 0 0 4px rgba(34,197,94,.25); }
.footer { text-align: center; color: #64748B; font-size: .8rem; margin-top: 30px; }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# Guru - the 24x7 AI assistant
# ----------------------------------------------------------------------------
def guru_system():
    return (f"You are Guru, the friendly 24x7 AI assistant of the School Management System of {school_name()}.\n"
            "You help students, teachers and parents with: school data questions (using the SCHOOL DATA below), "
            "how to use this app (Students / Teachers / Grades / Settings pages), study tips, exam preparation, "
            "time management and general academic doubts.\n"
            "Rules: be warm, concise and encouraging; use simple English (reply in Hinglish if the user writes in "
            "Hinglish); never invent student or teacher records that are not in the SCHOOL DATA; if something is "
            "not in the data, say so.")


def guru_greeting():
    return (f"Namaste! 🙏 I'm **Guru**, the 24×7 assistant of **{school_name()}**.\n\n"
            "Ask me about students, teachers, toppers, averages, study tips or how to use this app.")


SUGGESTIONS = ["Who is the topper?", "How many students and teachers?", "Give me exam study tips",
               "How do I add grades?"]


def get_api_key():
    key = os.getenv("ANTHROPIC_API_KEY")
    if key:
        return key
    try:
        return st.secrets["ANTHROPIC_API_KEY"]
    except Exception:
        return None


def school_context(data):
    lines = [f"School: {school_name()} (academic year {settings()['academic_year']}, "
             f"pass mark {settings()['pass_mark']})",
             f"Total students: {len(data['Students'])}, total teachers: {len(data['Teachers'])}"]
    for s in data["Students"][:80]:
        g = ", ".join(f"{k}: {v:g}" for k, v in s.get("grades", {}).items()) or "no grades yet"
        lines.append(f"- Student {s['name']} (roll {s['roll_no']}, age {s['age']}, {s['email']}) "
                     f"average {avg_of(s)} | {g}")
    for t in data["Teachers"][:40]:
        lines.append(f"- Teacher {t['name']} (id {t['emp_id']}) teaches {t.get('subject', '—')}")
    return "\n".join(lines)


def guru_offline(question, data):
    """Rule-based fallback so Guru works even without an API key."""
    q = question.lower()
    S, T = data["Students"], data["Teachers"]

    for s in S:
        roll = re.escape(s["roll_no"].lower())
        if re.search(rf"\b{roll}\b", q) or s["name"].lower() in q:
            g = s.get("grades", {})
            marks = "\n".join(f"- {k}: **{v:g}**" for k, v in g.items()) or "- No grades added yet"
            return (f"📒 **{s['name']}** (Roll {s['roll_no']})\n\n- Age: {s['age']}\n- Email: {s['email']}\n"
                    f"- Average: **{avg_of(s)}** · Grade **{letter(avg_of(s))}**\n\n**Marks**\n{marks}")

    if re.search(r"\b(hi|hello|hey|namaste)\b", q):
        return "Hello! 👋 How can I help you today? You can ask about toppers, averages, teachers or study tips."
    if any(w in q for w in ["topper", "top ", "best", "highest", "rank"]):
        ranked = sorted([s for s in S if s.get("grades")], key=avg_of, reverse=True)[:3]
        if not ranked:
            return "No grades have been added yet, so there's no topper. Add marks on the **Grades** page. 📝"
        medals = ["🥇", "🥈", "🥉"]
        return "🏆 **Top performers**\n\n" + "\n".join(
            f"{m} **{s['name']}** — {avg_of(s)} ({letter(avg_of(s))})" for m, s in zip(medals, ranked))
    if "average" in q or "avg" in q:
        avgs = [avg_of(s) for s in S if s.get("grades")]
        return (f"📊 The school average is **{sum(avgs) / len(avgs):.1f}** across {len(avgs)} graded students."
                if avgs else "No grades yet, so I can't compute an average.")
    if "teacher" in q or "faculty" in q:
        if not T:
            return "No teachers are registered yet. Add one from the **Teachers** page. 👩‍🏫"
        return f"👩‍🏫 We have **{len(T)} teachers**:\n\n" + "\n".join(
            f"- {t['name']} — {t.get('subject', '—')}" for t in T)
    if any(w in q for w in ["how many", "total", "count", "strength"]):
        return f"🏫 We currently have **{len(S)} students** and **{len(T)} teachers**."
    if any(w in q for w in ["grade", "marks", "add", "register", "how do i", "how to"]):
        return ("🛠️ **Quick guide**\n\n1. **Students / Teachers** page → *Register* tab to add people\n"
                "2. **Grades** page → pick a student, subject and marks, then save\n"
                "3. **Settings** page → set your school name, year and pass mark\n"
                "4. **Dashboard** updates automatically with charts and the leaderboard")
    if any(w in q for w in ["study", "exam", "tip", "focus", "revision", "prepare"]):
        return ("📚 **Exam study tips**\n\n- Study in 25-minute focus blocks with 5-minute breaks (Pomodoro)\n"
                "- Practice previous-year papers, not just reading\n- Revise the same day, next day, then after a week\n"
                "- Sleep 7–8 hours; a rested brain remembers more 😴\n- Teach a topic to a friend to test yourself")
    return ("🤔 I'm not sure about that one in offline mode. Try asking about **toppers**, **averages**, "
            "**teachers**, a **student's name or roll number**, or **study tips**. "
            "Add an `ANTHROPIC_API_KEY` to unlock my full AI brain!")


def guru_stream(question, history, data):
    key = get_api_key()
    if key and anthropic:
        h = history[-12:]
        while h and h[0]["role"] != "user":
            h = h[1:]
        try:
            client = anthropic.Anthropic(api_key=key)
            with client.messages.stream(
                model=MODEL, max_tokens=700,
                system=guru_system() + "\n\nSCHOOL DATA:\n" + school_context(data), messages=h,
            ) as stream:
                for chunk in stream.text_stream:
                    yield chunk
            return
        except Exception:
            yield "⚠️ I couldn't reach my AI brain just now, so I'm answering in offline mode.\n\n"
    for word in guru_offline(question, data).split(" "):
        yield word + " "
        time.sleep(0.02)


# ----------------------------------------------------------------------------
# Pages
# ----------------------------------------------------------------------------
def empty_state():
    st.info("No data yet. Register students and teachers, or load sample data to explore the dashboard.")
    if st.button("✨ Load demo data", key=f"empty_demo_{st.session_state.page}"):
        load_demo(D())
        st.rerun()


def page_dashboard():
    data = D()
    hero("Welcome back! 👋", "Here's what's happening at your school today.",
         f"📅 {datetime.now().strftime('%A, %d %B %Y')}  ·  🏫 {school_name()}")
    sdf, tdf, gdf = students_df(data), teachers_df(data), grades_df(data)
    if sdf.empty and tdf.empty:
        empty_state()
        return

    pass_mark = settings()["pass_mark"]
    graded = sdf[sdf["Average"] > 0]
    school_avg = f"{graded['Average'].mean():.1f}" if not graded.empty else "—"
    pass_rate = f"{(gdf['Marks'] >= pass_mark).mean() * 100:.0f}%" if not gdf.empty else "—"
    topper = esc(graded.sort_values("Average", ascending=False).iloc[0]["Name"].split()[0]) if not graded.empty else "—"

    cols = st.columns(5)
    cards = [("🎓", "Students", len(sdf), PALETTE[0]), ("👩‍🏫", "Teachers", len(tdf), PALETTE[1]),
             ("📊", "School average", school_avg, PALETTE[4]), ("✅", "Pass rate", pass_rate, PALETTE[5]),
             ("🏆", "Top performer", topper, PALETTE[2])]
    for c, args in zip(cols, cards):
        c.markdown(kpi(*args), unsafe_allow_html=True)
    st.write("")

    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        st.markdown('<div class="sec-title">Grade distribution</div>', unsafe_allow_html=True)
        dist = graded["Grade"].value_counts().reindex(GRADE_ORDER, fill_value=0).rename_axis("Grade") \
            .reset_index(name="Students")
        fig = px.bar(dist, x="Grade", y="Students", color="Grade", text="Students", color_discrete_map=GRADE_COLORS)
        fig.update_traces(textposition="outside")
        show_fig(fig)
    with c2, st.container(border=True):
        st.markdown('<div class="sec-title">Subject-wise average</div>', unsafe_allow_html=True)
        if gdf.empty:
            st.caption("Add grades to see subject performance.")
        else:
            sub = gdf.groupby("Subject")["Marks"].mean().round(1).sort_values().reset_index()
            fig = px.bar(sub, x="Marks", y="Subject", orientation="h", text="Marks",
                         color_discrete_sequence=[PALETTE[0]])
            fig.update_traces(textposition="outside", marker_cornerradius=6)
            fig.update_xaxes(range=[0, 105])
            show_fig(fig)

    c3, c4, c5 = st.columns(3)
    with c3, st.container(border=True):
        st.markdown('<div class="sec-title">🏅 Leaderboard</div>', unsafe_allow_html=True)
        top = graded.sort_values("Average", ascending=False).head(5)
        if top.empty:
            st.caption("No graded students yet.")
        medals = ["🥇", "🥈", "🥉", "🏅", "🏅"]
        st.markdown("".join(
            f'<div class="lb-row"><span>{m}</span><span class="lb-name">{esc(r["Name"])}</span>'
            f'<span class="lb-score">{r["Average"]:.1f}</span></div>'
            for m, (_, r) in zip(medals, top.iterrows())), unsafe_allow_html=True)
    with c4, st.container(border=True):
        st.markdown('<div class="sec-title">Teachers by subject</div>', unsafe_allow_html=True)
        if tdf.empty:
            st.caption("No teachers yet.")
        else:
            tc = tdf["Subject"].value_counts().rename_axis("Subject").reset_index(name="Teachers")
            fig = px.pie(tc, names="Subject", values="Teachers", hole=0.55, color_discrete_sequence=PALETTE)
            show_fig(fig, 270, legend=True)
    with c5, st.container(border=True):
        st.markdown('<div class="sec-title">🤖 Meet Guru</div>', unsafe_allow_html=True)
        st.markdown('<span class="online"></span> &nbsp;**Online 24×7**', unsafe_allow_html=True)
        st.caption("Ask about toppers, averages, teachers, study tips or how to use this app.")
        st.button("💬 Chat with Guru", on_click=go, args=("🤖 Ask Guru",), key="dash_guru")

    with st.container(border=True):
        st.markdown('<div class="sec-title">Recently registered students</div>', unsafe_allow_html=True)
        st.markdown(html_table(sdf.tail(5).iloc[::-1], bar_col="Average", max_h=300), unsafe_allow_html=True)


def page_students():
    data = D()
    hero("Students 🎓", "Register, search and review every learner.")
    tab1, tab2, tab3 = st.tabs(["📋 Directory", "➕ Register", "🧾 Report card"])

    with tab1:
        sdf = students_df(data)
        if sdf.empty:
            empty_state()
        else:
            q = st.text_input("🔍 Search by name or roll number", placeholder="e.g. Aarav or S101")
            if q:
                mask = sdf["Name"].str.contains(q, case=False, regex=False) | \
                       sdf["Roll No"].str.contains(q, case=False, regex=False)
                sdf = sdf[mask]
            st.markdown(html_table(sdf, bar_col="Average"), unsafe_allow_html=True)
            st.caption(f"Showing {len(sdf)} student(s)")

    with tab2:
        with st.form("student_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            name = c1.text_input("Full name")
            roll = c2.text_input("Roll number")
            age = c1.number_input("Age", 4, 25, 12)
            email = c2.text_input("Email")
            if st.form_submit_button("Register student", type="primary"):
                ok, msg = student_svc.register(data, name, age, email, roll)
                if ok:
                    flash(msg)
                    st.rerun()
                else:
                    st.error(msg)

    with tab3:
        if not data["Students"]:
            st.info("Register a student first.")
            return
        sel = st.selectbox("Choose a student", data["Students"],
                           format_func=lambda s: f"{s['roll_no']} · {s['name']}")
        a = avg_of(sel)
        st.markdown(html_block(
            f"""<div class="report"><span class="rgrade">{letter(a)}</span>
            <div class="rname">{esc(sel['name'])}</div>
            <div>Roll <b>{esc(sel['roll_no'])}</b> · Age <b>{sel['age']}</b> · {esc(sel['email'])}</div>
            <div style="margin-top:6px">Average: <b>{a}</b> / 100</div></div>"""), unsafe_allow_html=True)
        st.write("")
        g = sel.get("grades", {})
        if g:
            gd = pd.DataFrame({"Subject": list(g), "Marks": list(g.values())})
            fig = px.bar(gd, x="Subject", y="Marks", text="Marks", color_discrete_sequence=[PALETTE[0]])
            fig.update_traces(textposition="outside", marker_cornerradius=6)
            fig.add_hline(y=a, line_dash="dash", line_color=PALETTE[2], annotation_text=f"avg {a}")
            fig.update_yaxes(range=[0, 112])
            show_fig(fig)
        else:
            st.caption("No grades yet. Add them on the Grades page.")
        with st.expander("⚠️ Danger zone"):
            if st.button("Delete this student", key="del_student"):
                student_svc.delete(data, sel["roll_no"])
                flash(f"Deleted {sel['name']}")
                st.rerun()


def page_teachers():
    data = D()
    hero("Teachers 👩‍🏫", "Meet the faculty who shape every classroom.")
    tab1, tab2 = st.tabs(["🧑‍🏫 Faculty", "➕ Register"])

    with tab1:
        if not data["Teachers"]:
            empty_state()
        cols = st.columns(3)
        for i, t in enumerate(data["Teachers"]):
            words = [w for w in re.findall(r"[A-Za-z]+", t["name"]) if w.lower() not in ("mr", "mrs", "ms", "dr", "miss")]
            initials = "".join(w[0] for w in words[:2]).upper() or "T"
            cols[i % 3].markdown(html_block(
                f"""<div class="tcard"><div class="avatar">{esc(initials)}</div>
                <div class="tname">{esc(t['name'])}</div>
                <div class="chip">{esc(t.get('subject', '—'))}</div>
                <div class="tmeta">ID {esc(t['emp_id'])} · Age {t['age']}<br>{esc(t['email'])}</div></div>"""),
                unsafe_allow_html=True)
        if data["Teachers"]:
            with st.expander("⚠️ Remove a teacher"):
                t = st.selectbox("Teacher", data["Teachers"], key="del_t_sel",
                                 format_func=lambda x: f"{x['emp_id']} · {x['name']}")
                if st.button("Remove teacher", key="del_teacher"):
                    teacher_svc.delete(data, t["emp_id"])
                    flash(f"Removed {t['name']}")
                    st.rerun()

    with tab2:
        with st.form("teacher_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            name = c1.text_input("Full name")
            emp = c2.text_input("Employee ID")
            age = c1.number_input("Age", 21, 70, 30)
            subject = c2.text_input("Subject", placeholder="e.g. Mathematics")
            email = c1.text_input("Email")
            if st.form_submit_button("Register teacher", type="primary"):
                ok, msg = teacher_svc.register(data, name, age, email, subject, emp)
                if ok:
                    flash(msg)
                    st.rerun()
                else:
                    st.error(msg)


def page_grades():
    data = D()
    hero("Grades 📝", "Record marks and spot trends at a glance.")
    if not data["Students"]:
        empty_state()
        return

    with st.container(border=True):
        st.markdown('<div class="sec-title">Add / update marks</div>', unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        sel = c1.selectbox("Student", data["Students"], format_func=lambda s: f"{s['roll_no']} · {s['name']}")
        choice = c2.selectbox("Subject", SUBJECTS + ["Other…"])
        subject = c2.text_input("Custom subject") if choice == "Other…" else choice
        marks = c3.number_input("Marks (0–100)", 0.0, 100.0, 75.0, step=0.5)
        if st.button("💾 Save grade", type="primary"):
            ok, msg = student_svc.add_grade(data, sel["roll_no"], subject, marks)
            if ok:
                flash(msg)
                st.rerun()
            else:
                st.error(msg)

    gdf = grades_df(data)
    with st.container(border=True):
        st.markdown('<div class="sec-title">Marks heatmap</div>', unsafe_allow_html=True)
        if gdf.empty:
            st.caption("No grades recorded yet.")
        else:
            pivot = gdf.pivot_table(index="Student", columns="Subject", values="Marks")
            fig = px.imshow(pivot, text_auto=".0f", aspect="auto", zmin=30, zmax=100,
                            color_continuous_scale=["#EF5350", "#FFC107", "#66BB6A"])
            fig.update_layout(coloraxis_showscale=False)
            show_fig(fig, max(300, 34 * len(pivot) + 80))


def page_guru():
    data = D()
    hero("Ask Guru 🤖", "Your 24×7 AI school assistant. Any question, any time.", "🟢 Online 24×7")
    if "messages" not in st.session_state:
        st.session_state.messages = []

    pending = None
    cols = st.columns(len(SUGGESTIONS))
    for c, s in zip(cols, SUGGESTIONS):
        if c.button(s, key=f"sug_{s}"):
            pending = s

    with st.chat_message("assistant", avatar="🧑‍🏫"):
        st.markdown(guru_greeting())
    for m in st.session_state.messages:
        with st.chat_message(m["role"], avatar="🧑‍🏫" if m["role"] == "assistant" else "🎒"):
            st.markdown(m["content"])

    prompt = st.chat_input("Ask Guru anything…") or pending
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar="🎒"):
            st.markdown(prompt)
        with st.chat_message("assistant", avatar="🧑‍🏫"):
            reply = st.write_stream(guru_stream(prompt, st.session_state.messages, data))
        st.session_state.messages.append({"role": "assistant", "content": reply})


def page_settings():
    data = D()
    s = settings()
    hero("Settings ⚙️", f"Make {APP_NAME} yours. Any school can use it.")

    with st.container(border=True):
        st.markdown('<div class="sec-title">School profile</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        name = c1.text_input("School name", s["school_name"])
        year = c2.text_input("Academic year", s["academic_year"])
        pm = c1.number_input("Pass mark (out of 100)", 0, 100, int(s["pass_mark"]))
        if st.button("💾 Save settings", type="primary"):
            s.update({"school_name": name.strip() or "Your School Name",
                      "academic_year": year.strip() or _default_year(), "pass_mark": int(pm)})
            save_data(data)
            flash("Settings saved ✅")
            st.rerun()

    with st.container(border=True):
        st.markdown('<div class="sec-title">Export data</div>', unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        c1.download_button("⬇️ Students (CSV)", students_df(data).to_csv(index=False), "students.csv", "text/csv")
        c2.download_button("⬇️ Teachers (CSV)", teachers_df(data).to_csv(index=False), "teachers.csv", "text/csv")

    with st.container(border=True):
        st.markdown('<div class="sec-title">Start fresh</div>', unsafe_allow_html=True)
        st.caption("Done exploring the demo data? Remove all students and teachers (settings are kept).")
        sure = st.checkbox("I understand this deletes all students, teachers and grades")
        if st.button("🗑️ Delete all records", disabled=not sure):
            data["Students"], data["Teachers"] = [], []
            save_data(data)
            st.session_state.messages = []
            flash("All records deleted")
            st.rerun()


# ----------------------------------------------------------------------------
# Sidebar + routing
# ----------------------------------------------------------------------------
st.session_state.setdefault("page", PAGES[0])

with st.sidebar:
    st.markdown(html_block(
        f"""<div class="brand"><div class="logo">🏫</div><div class="name">{APP_NAME}</div>
        <div class="sub">{esc(school_name())}</div></div>"""), unsafe_allow_html=True)
    st.write("")
    st.radio("Navigation", PAGES, key="page", label_visibility="collapsed")
    st.markdown("---")
    if st.button("✨ Load demo data"):
        n = load_demo(D())
        flash(f"Added {n} demo records" if n else "Demo data already loaded")
        st.rerun()
    st.download_button("⬇️ Backup database", json.dumps(D(), indent=4), "School_data.json", "application/json")
    st.write("")
    ai_on = bool(get_api_key() and anthropic)
    st.markdown(f'<div class="status-pill">{"🟢 Guru: AI mode" if ai_on else "🟡 Guru: offline mode"}</div>',
                unsafe_allow_html=True)

if "flash" in st.session_state:
    st.toast(st.session_state.pop("flash"))

{
    PAGES[0]: page_dashboard,
    PAGES[1]: page_students,
    PAGES[2]: page_teachers,
    PAGES[3]: page_grades,
    PAGES[4]: page_guru,
    PAGES[5]: page_settings,
}[st.session_state.page]()

st.markdown(f'<div class="footer">{APP_NAME} · Built with ❤️ by {AUTHOR}</div>',
            unsafe_allow_html=True)
