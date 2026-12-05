import sqlite3
import hashlib
import hmac
import io
from datetime import date, datetime
import pandas as pd
import plotly.express as px
import streamlit as st

DB_NAME = "students.db"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD_HASH = hashlib.sha256("admin123".encode()).hexdigest()

st.set_page_config(page_title="Smart Student Analytics", page_icon="🎓", layout="wide")

def get_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_connection() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            email TEXT,
            department TEXT,
            semester INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            attendance_date TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('Present','Absent','Late')),
            UNIQUE(student_id, attendance_date),
            FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS marks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            assessment TEXT NOT NULL,
            marks_obtained REAL NOT NULL,
            max_marks REAL NOT NULL,
            FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE
        );
        """)

def query_df(sql, params=()):
    with get_connection() as conn:
        return pd.read_sql_query(sql, conn, params=params)

def execute(sql, params=()):
    with get_connection() as conn:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid

def login():
    st.title("🎓 Smart Student Management & Performance Analytics")
    st.write("Sign in to manage student records, attendance and academic performance.")
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", use_container_width=True)
    if submitted:
        entered_hash = hashlib.sha256(password.encode()).hexdigest()
        if username == ADMIN_USERNAME and hmac.compare_digest(entered_hash, ADMIN_PASSWORD_HASH):
            st.session_state.authenticated = True
            st.rerun()
        else:
            st.error("Incorrect username or password.")
    st.caption("Demo login: admin / admin123. Change the credentials before any real deployment.")

def main():
    init_db()
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
    if not st.session_state.authenticated:
        login()
        return

    st.sidebar.title("🎓 Student Analytics")
    page = st.sidebar.radio("Navigation", [
        "Dashboard", "Students", "Attendance", "Performance", "Reports"
    ])
    if st.sidebar.button("Log out", use_container_width=True):
        st.session_state.authenticated = False
        st.rerun()

    st.title(page)
    if page == "Dashboard":
        dashboard()
    elif page == "Students":
        students_page()
    elif page == "Attendance":
        attendance_page()
    elif page == "Performance":
        performance_page()
    elif page == "Reports":
        reports_page()

def dashboard():
    students = query_df("SELECT * FROM students")
    attendance = query_df("""
        SELECT a.status FROM attendance a
        JOIN students s ON s.id=a.student_id
    """)
    marks = query_df("""
        SELECT m.marks_obtained, m.max_marks, s.name, s.roll_no
        FROM marks m JOIN students s ON s.id=m.student_id
    """)

    total = len(students)
    attendance_rate = (
        100 * attendance["status"].isin(["Present", "Late"]).sum() / len(attendance)
        if len(attendance) else 0
    )
    average = (
        100 * marks["marks_obtained"].sum() / marks["max_marks"].sum()
        if len(marks) and marks["max_marks"].sum() else 0
    )
    at_risk = 0
    if total:
        att = query_df("""
            SELECT s.id,
                   SUM(CASE WHEN a.status IN ('Present','Late') THEN 1 ELSE 0 END) AS attended,
                   COUNT(a.id) AS total
            FROM students s LEFT JOIN attendance a ON s.id=a.student_id
            GROUP BY s.id
        """)
        at_risk = int(((att["total"] > 0) & ((att["attended"] / att["total"].replace(0, 1)) < .75)).sum())

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total students", total)
    c2.metric("Attendance rate", f"{attendance_rate:.1f}%")
    c3.metric("Overall marks", f"{average:.1f}%")
    c4.metric("At-risk students", at_risk)

    left, right = st.columns(2)
    with left:
        st.subheader("Students by department")
        if total:
            dept = students["department"].fillna("Unspecified").value_counts().reset_index()
            dept.columns = ["Department", "Students"]
            st.plotly_chart(px.pie(dept, names="Department", values="Students", hole=.4), use_container_width=True)
        else:
            st.info("Add students to see department analytics.")
    with right:
        st.subheader("Marks by student")
        if len(marks):
            summary = marks.groupby(["name", "roll_no"], as_index=False).agg(
                obtained=("marks_obtained", "sum"), maximum=("max_marks", "sum")
            )
            summary["Percentage"] = 100 * summary["obtained"] / summary["maximum"]
            st.plotly_chart(px.bar(summary, x="name", y="Percentage", hover_data=["roll_no"]), use_container_width=True)
        else:
            st.info("Enter marks to see performance analytics.")

def students_page():
    st.subheader("Register a student")
    with st.form("add_student", clear_on_submit=True):
        a, b = st.columns(2)
        roll = a.text_input("Roll number *").strip()
        name = b.text_input("Full name *").strip()
        email = a.text_input("Email")
        department = b.selectbox("Department", ["Computer Science", "Information Technology", "Electronics", "Mechanical", "Business", "Other"])
        semester = a.selectbox("Semester", list(range(1, 9)))
        submitted = st.form_submit_button("Add student")
        if submitted:
            if not roll or not name:
                st.error("Roll number and name are required.")
            else:
                try:
                    execute("INSERT INTO students (roll_no,name,email,department,semester) VALUES (?,?,?,?,?)",
                            (roll, name, email, department, semester))
                    st.success(f"Student {name} added.")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("That roll number already exists.")

    st.divider()
    st.subheader("Student records")
    data = query_df("SELECT id, roll_no, name, email, department, semester FROM students ORDER BY name")
    search = st.text_input("Search by name or roll number")
    if search:
        data = data[data["name"].str.contains(search, case=False, na=False) |
                    data["roll_no"].str.contains(search, case=False, na=False)]
    st.dataframe(data.drop(columns=["id"]), use_container_width=True, hide_index=True)

    if len(data):
        options = {f'{r.roll_no} — {r.name}': int(r.id) for r in data.itertuples()}
        selected_label = st.selectbox("Select a student to manage", list(options))
        selected_id = options[selected_label]
        student = data[data["id"] == selected_id].iloc[0]
        with st.expander("Edit selected student"):
            with st.form("edit_student"):
                new_name = st.text_input("Name", value=student["name"])
                new_email = st.text_input("Email", value=student["email"] or "")
                new_dept = st.text_input("Department", value=student["department"] or "")
                new_sem = st.number_input("Semester", min_value=1, max_value=12, value=int(student["semester"] or 1))
                if st.form_submit_button("Save changes"):
                    execute("UPDATE students SET name=?,email=?,department=?,semester=? WHERE id=?",
                            (new_name.strip(), new_email.strip(), new_dept.strip(), int(new_sem), selected_id))
                    st.success("Student updated.")
                    st.rerun()
        confirm = st.checkbox("I understand deleting a student also deletes their attendance and marks.")
        if st.button("Delete selected student", type="secondary", disabled=not confirm):
            execute("DELETE FROM students WHERE id=?", (selected_id,))
            st.success("Student deleted.")
            st.rerun()

def student_options():
    df = query_df("SELECT id, roll_no, name FROM students ORDER BY name")
    return df, {f"{r.roll_no} — {r.name}": int(r.id) for r in df.itertuples()}

def attendance_page():
    st.subheader("Record attendance")
    students, options = student_options()
    if students.empty:
        st.info("Add students before recording attendance.")
        return
    with st.form("attendance_form"):
        selected = st.selectbox("Student", list(options))
        day = st.date_input("Attendance date", value=date.today())
        status = st.selectbox("Status", ["Present", "Absent", "Late"])
        submitted = st.form_submit_button("Save attendance")
        if submitted:
            try:
                execute("INSERT INTO attendance (student_id,attendance_date,status) VALUES (?,?,?)",
                        (options[selected], day.isoformat(), status))
                st.success("Attendance saved.")
            except sqlite3.IntegrityError:
                st.error("Attendance for this student and date already exists. Delete the old record before replacing it.")

    st.divider()
    st.subheader("Attendance records")
    records = query_df("""
        SELECT s.roll_no, s.name, a.attendance_date, a.status
        FROM attendance a JOIN students s ON s.id=a.student_id
        ORDER BY a.attendance_date DESC, s.name
    """)
    st.dataframe(records, use_container_width=True, hide_index=True)
    if not records.empty:
        st.download_button("Download attendance CSV", records.to_csv(index=False).encode("utf-8"),
                           "attendance_report.csv", "text/csv")

def performance_page():
    st.subheader("Enter assessment marks")
    students, options = student_options()
    if students.empty:
        st.info("Add students before entering marks.")
        return
    with st.form("marks_form"):
        selected = st.selectbox("Student", list(options))
        subject = st.text_input("Subject")
        assessment = st.selectbox("Assessment", ["Assignment", "Quiz", "Midterm", "Final Exam", "Project", "Other"])
        c1, c2 = st.columns(2)
        obtained = c1.number_input("Marks obtained", min_value=0.0, value=0.0, step=1.0)
        maximum = c2.number_input("Maximum marks", min_value=1.0, value=100.0, step=1.0)
        submitted = st.form_submit_button("Save marks")
        if submitted:
            if not subject.strip():
                st.error("Enter a subject.")
            elif obtained > maximum:
                st.error("Marks obtained cannot exceed maximum marks.")
            else:
                execute("INSERT INTO marks (student_id,subject,assessment,marks_obtained,max_marks) VALUES (?,?,?,?,?)",
                        (options[selected], subject.strip(), assessment, obtained, maximum))
                st.success("Marks saved.")

    st.divider()
    records = query_df("""
        SELECT s.roll_no, s.name, m.subject, m.assessment,
               m.marks_obtained, m.max_marks,
               ROUND(100.0*m.marks_obtained/m.max_marks, 2) AS percentage
        FROM marks m JOIN students s ON s.id=m.student_id
        ORDER BY s.name, m.subject
    """)
    st.subheader("Performance records")
    st.dataframe(records, use_container_width=True, hide_index=True)
    if not records.empty:
        chart = records.groupby("subject", as_index=False)["percentage"].mean()
        st.subheader("Average percentage by subject")
        st.plotly_chart(px.bar(chart, x="subject", y="percentage", range_y=[0, 100]), use_container_width=True)

def reports_page():
    st.subheader("Download reports")
    students = query_df("SELECT roll_no,name,email,department,semester FROM students ORDER BY roll_no")
    attendance = query_df("""
        SELECT s.roll_no,s.name,
               SUM(CASE WHEN a.status IN ('Present','Late') THEN 1 ELSE 0 END) AS attended,
               COUNT(a.id) AS total,
               ROUND(100.0*SUM(CASE WHEN a.status IN ('Present','Late') THEN 1 ELSE 0 END)/NULLIF(COUNT(a.id),0),2) AS attendance_percentage
        FROM students s LEFT JOIN attendance a ON s.id=a.student_id
        GROUP BY s.id ORDER BY s.roll_no
    """)
    performance = query_df("""
        SELECT s.roll_no,s.name,
               ROUND(100.0*SUM(m.marks_obtained)/NULLIF(SUM(m.max_marks),0),2) AS overall_percentage
        FROM students s LEFT JOIN marks m ON s.id=m.student_id
        GROUP BY s.id ORDER BY s.roll_no
    """)
    st.write("Choose a report to export.")
    for label, df, filename in [
        ("Student list", students, "students.csv"),
        ("Attendance summary", attendance, "attendance_summary.csv"),
        ("Performance summary", performance, "performance_summary.csv")
    ]:
        st.download_button(f"Download {label}", df.to_csv(index=False).encode("utf-8"),
                           filename, "text/csv", use_container_width=True)
    st.caption("Attendance counts Present and Late as attended. Students with no attendance records have no attendance percentage.")

if __name__ == "__main__":
    main()
