<div align="center">
🏫 SchoolHub
A modern School Management System with an analytics dashboard and Guru, a 24×7 AI chatbot

Show Image Show Image Show Image Show Image Show Image

Manage students, teachers and grades. See the whole school at a glance. Ask Guru anything.

</div>
📖 Table of Contents
About the project
Key features
Screenshots
How it works (workflow)
Meet Guru, the AI chatbot
Tech stack
Project structure
Data model
Installation and running
Configuration
Deploy online (free)
Troubleshooting
Limitations and roadmap
Author
🎯 About the project

SchoolHub is a complete school management app built with Python and Streamlit. It started as a console-based program (menu-driven, using input() and print()) and was rebuilt into a full web application with a school-themed interface, charts, and an AI assistant.

It is not tied to any one school. Any school can set its own name, academic year and pass mark from the Settings page and start using it right away.

What problem does it solve? Schools often track students, teachers and marks in scattered registers or spreadsheets. SchoolHub keeps everything in one place, calculates averages and grades automatically, and turns raw marks into a dashboard that anyone can understand.

✨ Key features
Area	What you get
🏠 Dashboard	KPI cards (students, teachers, school average, pass rate, top performer), grade distribution chart, subject-wise average chart, top-5 leaderboard, teachers-by-subject donut, recently registered students
🎓 Students	Searchable directory, registration form, individual report card with a marks chart, delete option
👩‍🏫 Teachers	Faculty cards with initials avatar and subject badge, registration form, remove option
📝 Grades	Add or update marks for any student and subject, plus a colour-coded marks heatmap
🤖 Ask Guru	24×7 AI chatbot that knows your school data, with quick-question buttons and streaming replies
⚙️ Settings	Set school name, academic year and pass mark; export students and teachers as CSV; delete all records to start fresh
🧰 Sidebar tools	One-click demo data, database backup download, live Guru status (AI mode or offline mode)

Quality touches

✅ Input validation: valid email format, unique roll numbers and employee IDs, age and marks limits
✅ Automatic grade calculation (A+ to F) from subject marks
✅ Works with dark or light browser themes (all text and input colours are forced to stay readable)
✅ Guru keeps working without any API key (offline mode)
✅ Data saved instantly to a simple JSON file, no database setup needed
📸 Screenshots

Add your own screenshots to a docs/ folder and they will show up here.

Dashboard	Students
Dashboard	Students
Teachers	Ask Guru
Teachers	Guru

Tip: click ✨ Load demo data in the sidebar before taking screenshots so every chart is filled.

🔄 How it works (workflow)
Overall application flow
No
Yes
Start: streamlit run app.py
Load School_data.json intosession
JSON exists and valid?
Start with empty Students,Teachers, Settings
Use saved data
Sidebar navigation
🏠 Dashboard
🎓 Students
👩‍🏫 Teachers
📝 Grades
🤖 Ask Guru
⚙️ Settings
Validate input
Update data in memory
Save to School_data.json
Rerun app: every pageshows fresh data
Typical day-to-day usage
Set up once: open Settings and enter your school name, academic year and pass mark.
Add people: register teachers on the Teachers page and students on the Students page.
Record marks: on the Grades page choose a student, a subject and the marks, then save.
Review: the Dashboard updates automatically with averages, pass rate, charts and the leaderboard. Open a student's Report card for individual performance.
Ask questions: use Guru for quick answers such as "Who is the topper?" or "Show details of S101".
Back up: download the database from the sidebar or export CSV files from Settings.
Grade scale
Average marks	Grade
90 and above	A+
80 to 89	A
70 to 79	B
60 to 69	C
40 to 59	D
Below 40	F

A student's average is the mean of all subjects entered. Pass rate on the dashboard is the share of all recorded marks that are at or above the pass mark set in Settings.

Object-oriented design

The business logic is kept separate from the UI using classes (carried over from the original console project):

Person (abstract base class)
 ├── get_role()        abstract
 ├── register()        abstract
 └── valid_email()     static helper (regex check)

Student(Person)  ->  register(), add_grade(), delete()
Teacher(Person)  ->  register(), delete()

The Streamlit pages only collect input and display results. They call these classes, which validate, update the data and save it.

🤖 Meet Guru, the AI chatbot

Guru is the school's assistant, available 24×7 on the Ask Guru page. It can answer questions about your school's data, explain how to use the app, and give study and exam tips.

Two modes
Mode	When it is used	What Guru can do
🟢 AI mode	An ANTHROPIC_API_KEY is available	Free-form conversation powered by Claude. Replies stream live. Guru is given your school summary (students, marks, teachers) so answers are based on real data.
🟡 Offline mode	No API key, or the API is unreachable	Built-in rule-based answers: student lookup by name or roll number, topper list, school average, teacher list, student and teacher counts, "how do I…" help, study tips, greetings

The sidebar shows which mode is active.

Guru's request flow (AI mode)
Claude API
guru_stream()
Streamlit chat
User
Claude API
guru_stream()
Streamlit chat
User
If the API fails, Guru falls back to offline mode
Types a question
Question + last 12 messages
Build system prompt + school data summary
Stream request
Reply streamed word by word
Things to know
In AI mode, a text summary of your school data (up to 80 students and 40 teachers) is sent with each question so Guru can answer accurately. Use offline mode if you do not want any data to leave your computer.
Guru is told never to invent records that are not in the data.
Guru replies in Hinglish when the user writes in Hinglish.
🛠 Tech stack
Layer	Technology
Language	Python 3.10+
Web UI	Streamlit with custom CSS (Nunito and Fredoka fonts)
Data handling	pandas
Charts	Plotly Express
AI chatbot	Anthropic Claude API (anthropic Python SDK)
Storage	Local JSON file (School_data.json)
📁 Project structure
school-management/
├── app.py                 # The entire application (UI, logic, Guru)
├── requirements.txt       # Python dependencies
├── README.md              # You are here
├── School_data.json       # Created automatically on first save
├── docs/                  # (optional) your screenshots
└── .streamlit/
    ├── config.toml        # Light theme settings
    └── secrets.toml       # (optional, not committed) ANTHROPIC_API_KEY

Inside app.py the code is organised in clear sections: configuration, database layer, OOP classes, helpers, demo data, CSS styling, Guru, pages, and sidebar routing.

🗃 Data model

Everything is stored in one human-readable JSON file:

json
{
    "Students": [
        {
            "name": "Aarav Sharma",
            "age": 13,
            "email": "aarav.sharma@school.edu",
            "roll_no": "S101",
            "grades": { "Mathematics": 88.0, "Science": 79.0 }
        }
    ],
    "Teachers": [
        {
            "name": "Mrs. Sunita Rao",
            "age": 41,
            "email": "sunita.rao@school.edu",
            "emp_id": "T201",
            "subject": "Mathematics"
        }
    ],
    "Settings": {
        "school_name": "Your School Name",
        "academic_year": "2026-27",
        "pass_mark": 40
    }
}

Validation rules

Field	Rule
Email	Must look like name@domain.ext
Roll number / Employee ID	Must be unique (not case-sensitive)
Student age	4 to 25
Teacher age	21 to 70
Marks	0 to 100

Files from the older console version still work, because the original Students and Teachers structure is unchanged.

🚀 Installation and running
1. Get the project

Download or clone the folder so that app.py and requirements.txt are together.

2. Install Python

Python 3.10 or newer from python.org. On Windows, tick "Add Python to PATH" during installation.

3. Install dependencies

Open a terminal inside the project folder and run:

bash
pip install -r requirements.txt
4. Start the app
bash
python -m streamlit run app.py

The app opens at http://localhost:8501. Click ✨ Load demo data in the sidebar to explore with sample students and teachers.

Using python -m streamlit works even when the plain streamlit command is not recognised on Windows.

⚙ Configuration
School profile

Open ⚙️ Settings in the app to change the school name, academic year and pass mark. They are saved in School_data.json.

Enable Guru's AI mode (optional)

Get an API key from the Anthropic Console, then use one of these methods.

Option A: environment variable

bash
# macOS / Linux
export ANTHROPIC_API_KEY="your-key"

# Windows (Command Prompt)
set ANTHROPIC_API_KEY=your-key

# Windows (PowerShell)
$env:ANTHROPIC_API_KEY="your-key"

Option B: Streamlit secrets file (.streamlit/secrets.toml)

toml
ANTHROPIC_API_KEY = "your-key"

🔒 Never upload your API key to GitHub. Add .streamlit/secrets.toml to your .gitignore.

Customise
What	Where in app.py
App name	APP_NAME
Default subject list	SUBJECTS
Colours	PALETTE and the CSS block
AI model	MODEL
Footer credit	AUTHOR
☁ Deploy online (free)
Push the project to a public or private GitHub repository (without any API key).
Go to share.streamlit.io and sign in with GitHub.
Click Create app, pick the repository, and set the main file to app.py.
Open Advanced settings → Secrets and add ANTHROPIC_API_KEY = "your-key" if you want AI mode.
Click Deploy and share the generated link.

⚠️ On free cloud hosting, files can reset when the app restarts, so saved data may disappear. For a real school deployment, run it on a server with persistent storage or move the data layer to a database.

🧯 Troubleshooting
Problem	Fix
'streamlit' is not recognized	Run python -m streamlit run app.py
No module named streamlit (or plotly, pandas)	Run python -m pip install -r requirements.txt
python is not recognized	Try py -m streamlit run app.py, or reinstall Python with "Add to PATH"
Text or inputs look invisible	Stop the app, replace app.py with the latest version, restart, then hard-refresh the browser (Ctrl + Shift + R)
Guru says "offline mode"	No API key was found. See Configuration
Guru says it could not reach its AI brain	Check your internet connection and API key; Guru automatically falls back to offline mode
Old data not showing	Run the app from the folder that contains School_data.json
Dashboard is empty	Add records, or click ✨ Load demo data
🔭 Limitations and roadmap

Current limitations

No login or role-based access (everyone who opens the app can edit data)
JSON storage suits a single user or a small school; it is not built for many people editing at the same time
Marks are stored per subject (one value each), without exam-wise history

Ideas for future versions

[ ] Login with roles (admin, teacher, student, parent)
[ ] Attendance tracking and reports
[ ] Exam-wise marks and progress over time
[ ] Printable PDF report cards
[ ] SQLite or PostgreSQL storage
[ ] Timetable and fee management
[ ] Hindi language interface
👨‍💻 Author

Aniket Tanwar AI/ML student and aspiring AI engineer

GitHub: @anikettanwar873-byte
LinkedIn: Aniket Tanwar
<div align="center">

If you like this project, give it a ⭐ on GitHub and share it with your school!

Built with ❤️ using Python, Streamlit, Plotly.

</div>
