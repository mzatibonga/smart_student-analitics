# Smart Student Management & Performance Analytics

An intermediate-level Python college project built with Streamlit, SQLite, Pandas and Plotly.

## Features
- Admin login
- Student registration, search, editing and deletion
- Daily attendance recording
- Marks entry and subject-wise performance charts
- Dashboard analytics
- CSV exports for students, attendance and performance
- Persistent local SQLite database (`students.db`)

## Requirements
- Python 3.9 or newer
- pip

## Setup

1. Extract the ZIP file.
2. Open a terminal in the project folder.
3. (Recommended) Create and activate a virtual environment:
   - Windows: `py -m venv .venv` then `.venv\\Scripts\\activate`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
4. Install packages:
   `pip install -r requirements.txt`
5. Run:
   `streamlit run app.py`
6. Open the local URL printed in the terminal (usually http://localhost:8501).

## Demo login
- Username: `admin`
- Password: `admin123`

Change the demo credentials in `app.py` before deploying or using real student information. This is a college demonstration project, not a production-ready student information system.

## Suggested college demonstration
1. Log in.
2. Add 3–5 sample students with different departments.
3. Record attendance for different dates.
4. Add marks for at least two subjects.
5. Show dashboard charts and download reports.

## Database
The app automatically creates `students.db` in the working directory on first run. Keep this file to retain records. Delete it only if you want to reset the sample database.
