import streamlit as st
import sqlite3
import hashlib
from datetime import date
import pandas as pd

DB_NAME = "sawariya_attendance.db"
VALID_STATUSES = ["Present", "Absent", "Leave"]


# =========================================================
# PAGE CONFIG
# =========================================================
st.set_page_config(
    page_title="SAWARIYA INSTITUTE",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =========================================================
# STYLES
# =========================================================
st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(135deg, #f7f9ff 0%, #eef4ff 45%, #fff5fb 100%);
    }
    html, body, [data-testid="stAppViewContainer"], .main {
        overscroll-behavior-y: contain;
        overflow-x: hidden;
    }
    .main-title {
        font-size: 38px;
        font-weight: 800;
        background: linear-gradient(90deg, #4f46e5, #ec4899, #f97316);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 6px;
    }
    .sub-title {
        color: #475569;
        font-size: 16px;
        margin-bottom: 16px;
    }
    .card {
        background: rgba(255,255,255,0.82);
        border: 1px solid #e9eefc;
        border-radius: 18px;
        padding: 16px;
        box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
    }
    .small-note {
        color: #64748b;
        font-size: 13px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# =========================================================
# DATABASE
# =========================================================
def get_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


conn = get_connection()


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def init_db():
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON")

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS admins (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS classes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            class_name TEXT UNIQUE NOT NULL,
            description TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            class_id INTEGER NOT NULL,
            student_name TEXT NOT NULL,
            roll_no TEXT DEFAULT '',
            phone TEXT DEFAULT '',
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(class_id) REFERENCES classes(id) ON DELETE CASCADE
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            class_id INTEGER NOT NULL,
            attendance_date TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('Present', 'Absent', 'Leave')),
            remarks TEXT DEFAULT '',
            marked_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(student_id, class_id, attendance_date),
            FOREIGN KEY(student_id) REFERENCES students(id) ON DELETE CASCADE,
            FOREIGN KEY(class_id) REFERENCES classes(id) ON DELETE CASCADE
        )
        """
    )

    cur.execute("SELECT 1 FROM admins WHERE username = ?", ("admin",))
    if not cur.fetchone():
        cur.execute(
            "INSERT INTO admins (username, password_hash) VALUES (?, ?)",
            ("admin", hash_password("admin123")),
        )

    conn.commit()


init_db()


# =========================================================
# HELPERS
# =========================================================
def login(username: str, password: str) -> bool:
    cur = conn.cursor()
    cur.execute(
        "SELECT 1 FROM admins WHERE username = ? AND password_hash = ?",
        (username.strip(), hash_password(password)),
    )
    return cur.fetchone() is not None


def get_classes():
    cur = conn.cursor()
    cur.execute("SELECT * FROM classes ORDER BY class_name")
    return cur.fetchall()


def get_students(class_id=None):
    cur = conn.cursor()
    if class_id is None:
        cur.execute(
            """
            SELECT students.*, classes.class_name
            FROM students
            JOIN classes ON students.class_id = classes.id
            ORDER BY classes.class_name, students.student_name
            """
        )
    else:
        cur.execute(
            "SELECT * FROM students WHERE class_id = ? ORDER BY student_name",
            (class_id,),
        )
    return cur.fetchall()


def get_class_name(class_id: int) -> str:
    cur = conn.cursor()
    cur.execute("SELECT class_name FROM classes WHERE id = ?", (class_id,))
    row = cur.fetchone()
    return row["class_name"] if row else "Unknown"


def add_class(class_name: str, description: str):
    if not class_name.strip():
        return False, "Class name is required."
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO classes (class_name, description) VALUES (?, ?)",
            (class_name.strip(), description.strip()),
        )
        conn.commit()
        return True, "Class added successfully."
    except sqlite3.IntegrityError:
        return False, "This class already exists."


def update_class(class_id: int, class_name: str, description: str):
    if not class_name.strip():
        return False, "Class name is required."
    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE classes SET class_name = ?, description = ? WHERE id = ?",
            (class_name.strip(), description.strip(), class_id),
        )
        conn.commit()
        return True, "Class updated successfully."
    except sqlite3.IntegrityError:
        return False, "Another class with this name already exists."


def delete_class(class_id: int):
    cur = conn.cursor()
    cur.execute("DELETE FROM classes WHERE id = ?", (class_id,))
    conn.commit()


def add_student(class_id: int, student_name: str, roll_no: str, phone: str, notes: str):
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO students (class_id, student_name, roll_no, phone, notes)
        VALUES (?, ?, ?, ?, ?)
        """,
        (class_id, student_name.strip(), roll_no.strip(), phone.strip(), notes.strip()),
    )
    conn.commit()


def update_student(student_id: int, student_name: str, roll_no: str, phone: str, notes: str, class_id: int):
    cur = conn.cursor()
    cur.execute(
        """
        UPDATE students
        SET student_name = ?, roll_no = ?, phone = ?, notes = ?, class_id = ?
        WHERE id = ?
        """,
        (student_name.strip(), roll_no.strip(), phone.strip(), notes.strip(), class_id, student_id),
    )
    conn.commit()


def delete_student(student_id: int):
    cur = conn.cursor()
    cur.execute("DELETE FROM students WHERE id = ?", (student_id,))
    conn.commit()


def upsert_attendance(student_id: int, class_id: int, attendance_date: str, status: str, remarks: str = ""):
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO attendance (student_id, class_id, attendance_date, status, remarks)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(student_id, class_id, attendance_date)
        DO UPDATE SET
            status = excluded.status,
            remarks = excluded.remarks,
            marked_at = CURRENT_TIMESTAMP
        """,
        (student_id, class_id, attendance_date, status, remarks.strip()),
    )
    conn.commit()


def get_attendance_for_date(class_id: int, attendance_date: str):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT student_id, status, remarks
        FROM attendance
        WHERE class_id = ? AND attendance_date = ?
        ORDER BY student_id
        """,
        (class_id, attendance_date),
    )
    rows = cur.fetchall()
    return {
        row["student_id"]: {"status": row["status"], "remarks": row["remarks"]}
        for row in rows
    }


def get_student_percentage(student_id: int):
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) AS total FROM attendance WHERE student_id = ?", (student_id,))
    total = cur.fetchone()["total"]

    cur.execute(
        "SELECT COUNT(*) AS present_count FROM attendance WHERE student_id = ? AND status = 'Present'",
        (student_id,),
    )
    present = cur.fetchone()["present_count"]

    percentage = round((present / total) * 100, 2) if total > 0 else 0.0
    return total, present, percentage


def get_dashboard_stats():
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) AS c FROM classes")
    total_classes = cur.fetchone()["c"]

    cur.execute("SELECT COUNT(*) AS c FROM students")
    total_students = cur.fetchone()["c"]

    today_str = str(date.today())
    cur.execute("SELECT COUNT(*) AS c FROM attendance WHERE attendance_date = ?", (today_str,))
    total_marked_today = cur.fetchone()["c"]

    cur.execute(
        "SELECT COUNT(*) AS c FROM attendance WHERE attendance_date = ? AND status = 'Present'",
        (today_str,),
    )
    present_today = cur.fetchone()["c"]

    return total_classes, total_students, total_marked_today, present_today


def get_recent_attendance(limit: int = 20):
    cur = conn.cursor()
    cur.execute(
        """
        SELECT a.attendance_date, a.status, s.student_name, c.class_name, a.remarks
        FROM attendance a
        JOIN students s ON a.student_id = s.id
        JOIN classes c ON a.class_id = c.id
        ORDER BY a.attendance_date DESC, a.marked_at DESC
        LIMIT ?
        """,
        (limit,),
    )
    return cur.fetchall()


def get_class_report(class_id: int):
    students = get_students(class_id)
    rows = []
    for student in students:
        total, present, percentage = get_student_percentage(student["id"])
        rows.append(
            {
                "Student Name": student["student_name"],
                "Roll No": student["roll_no"],
                "Phone": student["phone"],
                "Total Marked Days": total,
                "Present Days": present,
                "Attendance %": percentage,
            }
        )
    return pd.DataFrame(rows)


# =========================================================
# SESSION STATE
# =========================================================
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "selected_class_id" not in st.session_state:
    st.session_state.selected_class_id = None


# =========================================================
# LOGIN
# =========================================================
if not st.session_state.logged_in:
    left, center, right = st.columns([1, 1.3, 1])
    with center:
        st.markdown('<div class="card">', unsafe_allow_html=True)
        st.markdown('<div class="main-title">🎓 SAWARIYA INSTITUTE</div>', unsafe_allow_html=True)
        st.markdown('<div class="sub-title">Premium Attendance Management Website</div>', unsafe_allow_html=True)
        st.info("Default Login → Username: admin | Password: admin123")

        with st.form("login_form"):
            username = st.text_input("Admin Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", use_container_width=True)

            if submitted:
                if login(username, password):
                    st.session_state.logged_in = True
                    st.success("Login successful.")
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
        st.markdown('</div>', unsafe_allow_html=True)
    st.stop()


# =========================================================
# SIDEBAR
# =========================================================
with st.sidebar:
    st.markdown("## 🎓 SAWARIYA INSTITUTE")
    st.caption("Admin Panel")

    menu = st.radio(
        "Navigation",
        [
            "Dashboard",
            "Take Attendance",
            "Class-wise Attendance",
            "Manage Classes",
            "Manage Students",
            "Reports & Export",
        ],
    )

    st.divider()
    if st.button("Logout", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()


# =========================================================
# HEADER
# =========================================================
st.markdown('<div class="main-title">SAWARIYA INSTITUTE</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Class-wise student attendance website with date-wise records and percentage tracking</div>', unsafe_allow_html=True)


# =========================================================
# DASHBOARD
# =========================================================
if menu == "Dashboard":
    total_classes, total_students, total_marked_today, present_today = get_dashboard_stats()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Classes", total_classes)
    c2.metric("Total Students", total_students)
    c3.metric("Attendance Marked Today", total_marked_today)
    c4.metric("Present Today", present_today)

    st.write("")
    left, right = st.columns([1.5, 1])

    with left:
        st.markdown("### Recent Attendance")
        rows = get_recent_attendance(20)
        if rows:
            df = pd.DataFrame(rows)
            df.columns = ["Date", "Status", "Student", "Class", "Remarks"]
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No attendance records yet.")

    with right:
        st.markdown("### Features")
        st.markdown(
            """
            <div class="card">
            ✅ Admin login<br>
            ✅ Add/Edit/Delete classes<br>
            ✅ Add/Edit/Delete students<br>
            ✅ Date-wise attendance<br>
            ✅ Present / Absent / Leave<br>
            ✅ Attendance percentage<br>
            ✅ CSV export<br>
            ✅ Mobile-friendly layout
            </div>
            """,
            unsafe_allow_html=True,
        )


# =========================================================
# TAKE ATTENDANCE
# =========================================================
elif menu == "Take Attendance":
    st.markdown("### Take Daily Attendance")
    classes = get_classes()

    if not classes:
        st.warning("Please add at least one class first.")
    else:
        class_map = {c["class_name"]: c["id"] for c in classes}
        selected_class_name = st.selectbox("Select Class", list(class_map.keys()))
        class_id = class_map[selected_class_name]

        selected_date = st.date_input("Select Date", value=date.today())
        selected_date_str = str(selected_date)

        students = get_students(class_id)
        if not students:
            st.warning("No students found in this class.")
        else:
            existing = get_attendance_for_date(class_id, selected_date_str)
            st.markdown(f"#### Attendance for {selected_class_name} on {selected_date.strftime('%d %b %Y')}")

            with st.form(f"attendance_form_{class_id}_{selected_date_str}"):
                payload = []
                for student in students:
                    st.markdown('<div class="card">', unsafe_allow_html=True)
                    st.write(f"**{student['student_name']} ({student['roll_no'] if student['roll_no'] else 'No Roll'})**")

                    default_status = existing.get(student["id"], {}).get("status", "Present")
                    default_remarks = existing.get(student["id"], {}).get("remarks", "")

                    status = st.radio(
                        f"Status - {student['student_name']}",
                        VALID_STATUSES,
                        index=VALID_STATUSES.index(default_status),
                        horizontal=True,
                        key=f"status_{class_id}_{student['id']}_{selected_date_str}",
                    )

                    remarks = st.text_input(
                        f"Remarks - {student['student_name']}",
                        value=default_remarks,
                        key=f"remarks_{class_id}_{student['id']}_{selected_date_str}",
                    )

                    payload.append((student["id"], status, remarks))
                    st.markdown('</div>', unsafe_allow_html=True)
                    st.write("")

                submitted = st.form_submit_button("Save Attendance", use_container_width=True)

                if submitted:
                    for student_id, status, remarks in payload:
                        upsert_attendance(student_id, class_id, selected_date_str, status, remarks)
                    st.success(f"Attendance saved for {selected_date.strftime('%d %b %Y')}.")
                    st.rerun()


# =========================================================
# CLASS-WISE ATTENDANCE
# =========================================================
elif menu == "Class-wise Attendance":
    st.markdown("### Class-wise Attendance")
    classes = get_classes()

    if not classes:
        st.warning("No classes available.")
    else:
        button_cols = st.columns(min(4, max(1, len(classes))))
        for idx, cls in enumerate(classes):
            with button_cols[idx % len(button_cols)]:
                if st.button(cls["class_name"], use_container_width=True):
                    st.session_state.selected_class_id = cls["id"]

        if st.session_state.selected_class_id:
            class_id = st.session_state.selected_class_id
            class_name = get_class_name(class_id)

            view_mode = st.radio(
                "Choose View",
                ["Overall Percentage", "Specific Date Attendance"],
                horizontal=True,
            )

            if view_mode == "Specific Date Attendance":
                selected_date = st.date_input("Select Date to View", value=date.today(), key=f"view_date_{class_id}")
                records = get_attendance_for_date(class_id, str(selected_date))
                students = get_students(class_id)

                st.markdown(f"#### {class_name} attendance on {selected_date.strftime('%d %b %Y')}")
                rows = []
                for student in students:
                    rows.append(
                        {
                            "Student Name": student["student_name"],
                            "Roll No": student["roll_no"],
                            "Status": records.get(student["id"], {}).get("status", "Not Marked"),
                            "Remarks": records.get(student["id"], {}).get("remarks", ""),
                        }
                    )
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

            else:
                students = get_students(class_id)
                rows = []
                for student in students:
                    total, present, percentage = get_student_percentage(student["id"])
                    rows.append(
                        {
                            "Student Name": student["student_name"],
                            "Roll No": student["roll_no"],
                            "Phone": student["phone"],
                            "Present Days": present,
                            "Total Days": total,
                            "Attendance %": percentage,
                        }
                    )

                st.markdown(f"#### Overall attendance percentage for {class_name}")
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


# =========================================================
# MANAGE CLASSES
# =========================================================
elif menu == "Manage Classes":
    st.markdown("### Manage Classes")
    left, right = st.columns([1, 1.2])

    with left:
        st.markdown("#### Add New Class")
        with st.form("add_class_form"):
            class_name = st.text_input("Class Name", placeholder="Example: Class 10")
            description = st.text_area("Description", placeholder="Morning batch / Evening batch")
            submitted = st.form_submit_button("Add Class", use_container_width=True)
            if submitted:
                success, msg = add_class(class_name, description)
                if success:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    with right:
        st.markdown("#### Existing Classes")
        classes = get_classes()
        if not classes:
            st.info("No classes available.")
        else:
            for cls in classes:
                with st.expander(cls["class_name"]):
                    new_name = st.text_input("Edit Class Name", value=cls["class_name"], key=f"cls_name_{cls['id']}")
                    new_desc = st.text_area("Edit Description", value=cls["description"] or "", key=f"cls_desc_{cls['id']}")
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button("Update", key=f"update_class_{cls['id']}", use_container_width=True):
                            success, msg = update_class(cls["id"], new_name, new_desc)
                            if success:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)
                    with c2:
                        if st.button("Delete", key=f"delete_class_{cls['id']}", use_container_width=True):
                            delete_class(cls["id"])
                            st.success("Class deleted successfully.")
                            st.rerun()


# =========================================================
# MANAGE STUDENTS
# =========================================================
elif menu == "Manage Students":
    st.markdown("### Manage Students")
    classes = get_classes()

    if not classes:
        st.warning("Please create a class first.")
    else:
        class_map = {c["class_name"]: c["id"] for c in classes}
        selected_class_name = st.selectbox("Select Class", list(class_map.keys()), key="manage_students_class")
        class_id = class_map[selected_class_name]

        left, right = st.columns([1, 1.5])

        with left:
            st.markdown("#### Add Student")
            with st.form("add_student_form"):
                student_name = st.text_input("Student Name")
                roll_no = st.text_input("Roll Number")
                phone = st.text_input("Phone Number")
                notes = st.text_area("Notes")
                submitted = st.form_submit_button("Add Student", use_container_width=True)
                if submitted:
                    if student_name.strip():
                        add_student(class_id, student_name, roll_no, phone, notes)
                        st.success("Student added successfully.")
                        st.rerun()
                    else:
                        st.error("Student name is required.")

        with right:
            st.markdown(f"#### Students in {selected_class_name}")
            students = get_students(class_id)
            if not students:
                st.info("No students found in this class.")
            else:
                for student in students:
                    with st.expander(f"{student['student_name']} ({student['roll_no'] if student['roll_no'] else 'No Roll'})"):
                        new_name = st.text_input("Edit Name", value=student["student_name"], key=f"student_name_{student['id']}")
                        new_roll = st.text_input("Edit Roll No", value=student["roll_no"] or "", key=f"student_roll_{student['id']}")
                        new_phone = st.text_input("Edit Phone", value=student["phone"] or "", key=f"student_phone_{student['id']}")
                        new_notes = st.text_area("Edit Notes", value=student["notes"] or "", key=f"student_notes_{student['id']}")

                        move_class = st.selectbox(
                            "Move to Class",
                            list(class_map.keys()),
                            index=list(class_map.values()).index(student["class_id"]),
                            key=f"move_class_{student['id']}",
                        )
                        new_class_id = class_map[move_class]

                        c1, c2 = st.columns(2)
                        with c1:
                            if st.button("Update Student", key=f"update_student_{student['id']}", use_container_width=True):
                                update_student(student["id"], new_name, new_roll, new_phone, new_notes, new_class_id)
                                st.success("Student updated successfully.")
                                st.rerun()
                        with c2:
                            if st.button("Delete Student", key=f"delete_student_{student['id']}", use_container_width=True):
                                delete_student(student["id"])
                                st.success("Student deleted successfully.")
                                st.rerun()


# =========================================================
# REPORTS
# =========================================================
elif menu == "Reports & Export":
    st.markdown("### Reports & Export")
    classes = get_classes()

    if not classes:
        st.warning("No classes available.")
    else:
        class_map = {c["class_name"]: c["id"] for c in classes}
        selected_class_name = st.selectbox("Select Class for Report", list(class_map.keys()), key="report_class")
        class_id = class_map[selected_class_name]

        report_df = get_class_report(class_id)
        if report_df.empty:
            st.info("No students found for this class.")
        else:
            st.dataframe(report_df, use_container_width=True, hide_index=True)
            csv = report_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                "Download CSV Report",
                data=csv,
                file_name=f"{selected_class_name.lower().replace(' ', '_')}_attendance_report.csv",
                mime="text/csv",
                use_container_width=True,
            )
