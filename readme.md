# AI Tutor — Artificial Intelligence-Based Adaptive Learning System

**AI Tutor** is an end-to-end adaptive learning platform built with **Python, Streamlit, SQLite, Scikit-learn, Pandas, NumPy, Plotly, and Matplotlib**. It analyzes individual student quiz performance, models latent skill mastery using **Bayesian Knowledge Tracing (BKT)**, predicts future academic outcomes using **Random Forest** and **Logistic Regression**, dynamically adapts quiz difficulty, and recommends prerequisite-aware learning resources.

---

## Key Features

1. **Student Authentication & Persistent Sessions**
   - Registration, login, and logout with `PBKDF2-HMAC-SHA256` salted password hashing.
   - Independent student profiles (`student_profiles`) and persistent session tokens stored in SQLite (`user_sessions`).
2. **Adaptive Quiz System**
   - 4 subjects (*Mathematics*, *Python Programming*, *Data Structures & Algorithms*, *Machine Learning Fundamentals*) divided into 12 prerequisite-linked topics and 108 MCQs across `beginner`, `intermediate`, and `advanced` tiers.
   - Real-time mid-quiz difficulty stepping and post-quiz adaptive difficulty adjustments based on observed scores and BKT mastery.
   - Detailed post-quiz review with correct answers, explanations, and per-question BKT mastery updates.
3. **AI / Machine Learning Engine**
   - **Random Forest Regressor**: Predicts expected academic score (0–100%) with ensemble tree 95% prediction intervals and confidence estimates.
   - **Logistic Regression Classifier**: Predicts mastery probability (`P(mastery)`) overall and per topic.
   - **Bayesian Knowledge Tracing (BKT)**: Updates `P(L_t)` after every single response using `P(L0)`, `P(T)`, `P(G)`, and `P(S)`.
   - Trained without target/preprocessing leakage using Scikit-learn `Pipeline` on an 80/20 stratified train/test split of the real **UCI Student Performance Dataset**.
4. **Intelligent Prerequisite-Aware Recommendations**
   - Detects weak topics (`BKT mastery < 55%` or `avg_score < 60%`), inspects prerequisite mastery (`prerequisite_topic_id`), and recommends foundational lessons + beginner quizzes before advancing.
   - Generates a personalized 5-day revision schedule tailored to weekly study hours.
5. **Interactive Analytics & Learning Resource Library**
   - Plotly & Matplotlib visualizations for quiz score history, predicted vs actual comparison, topic mastery progression, UCI Exploratory Data Analysis, and ML evaluation metrics.
   - Study notes, worked examples, and external educational resources (Khan Academy, MIT OCW, Official Python Docs, Scikit-learn Docs, 3Blue1Brown, VisuAlgo, CP-Algorithms).
6. **Instructor Academic Workspace**
   - Aggregated student progress, quiz-attempt history, and CSV learner report export.
   - Instructor access is controlled by the account role.
7. **Administrator Console**
   - Registered-account directory, staff account creation, and role assignment.
   - Student registration cannot self-select instructor or administrator privileges.

---

## Project Structure

```text
AI_TUTOR/
├── app.py                      # Streamlit entry point & navigation
├── config.py                   # Centralized paths, BKT & adaptive thresholds
├── requirements.txt            # Python dependencies
├── README.md
├── assets/
│   └── styles.css              # Modern academic UI styling (light/dark)
├── data/
│   ├── README.md               # Dataset attribution & schema documentation
│   ├── download_datasets.py    # Downloads UCI Student Performance + generates sample fallback
│   ├── raw/                    # Real UCI CSVs (student-mat.csv, student-por.csv)
│   ├── processed/              # Cleaned UCI dataset & EDA summary JSON
│   └── sample/                 # Clearly labeled synthetic fallback & BKT interaction samples
├── database/
│   ├── schema.sql              # 10 core SQLite tables + user_sessions
│   ├── db.py                   # SQLite connection & CRUD data layer
│   └── seed_data.py            # Curriculum subjects, topics, 108 MCQs & resources
├── ml_models/
│   ├── knowledge_tracing.py    # Bayesian Knowledge Tracing (BKT)
│   ├── train_models.py         # Leak-free RF & LR training + evaluation
│   ├── performance_prediction.py # Live prediction + 95% confidence interval
│   ├── adaptive_engine.py      # Mid-quiz & post-quiz adaptive difficulty engine
│   └── artifacts/              # Saved .joblib models & model_metrics.json
├── create_admin.py             # Secure local first-admin provisioning utility
├── docs/
│   ├── SEPM_SUBMISSION.md       # Requirements, Agile plan, risks, tests, traceability
│   └── uml_diagrams.md          # Use-case, class, sequence, architecture diagrams
├── modules/
│   ├── authentication.py       # Registration, login, persistent sessions, profile UI
│   ├── dashboard.py            # KPIs, mastery chart, predictions, recent activity
│   ├── quiz.py                 # Adaptive Quiz UI & answer review
│   ├── recommendations.py      # Prerequisite-aware recommendation engine & study plan
│   ├── analytics.py            # Interactive Plotly/Matplotlib analytics & EDA
│   └── resources.py            # Filtered learning resource library
├── utils/
│   ├── helpers.py              # Security hashing, validation, formatting
│   └── preprocessing.py        # Data cleaning, feature engineering, EDA
└── tests/                      # Automated pytest suite
```

---

## Installation & Execution (Windows / VS Code)

1. **Open the `AI_TUTOR` folder in VS Code** and open a PowerShell terminal:
   ```powershell
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Initialize / Verify Datasets & Train ML Models** (optional if pre-generated artifacts exist, reproducible anytime):
   ```powershell
   python -m data.download_datasets
   python -m ml_models.train_models
   ```

3. **Initialize Database** (also runs automatically on app startup):
   ```powershell
   python -c "from database.db import init_db; init_db(seed=True)"
   ```

4. **Create the first administrator (one time, from the project root):**
   ```powershell
   python create_admin.py
   ```
   Enter the administrator name, username, email, and password when prompted. Do not share the admin password. New student accounts still register through the normal sign-up page. An administrator can create instructor accounts and assign roles from the Admin Console.

5. **Run Automated Tests**:
   ```powershell
   pytest -v
   ```

6. **Launch AI Tutor**:
   ```powershell
   streamlit run app.py
   ```
   Open the local URL printed by Streamlit (typically `http://localhost:8501`).

### Role-based dashboard workflow

- **Student:** Create an account from the sign-up tab. After sign-in, the student dashboard, courses, adaptive quizzes, learning paths, goals, AI Tutor, resources, and analytics are available.
- **Administrator:** Create the first administrator once with `python create_admin.py`, then sign in through the same sign-in form. The administrator dashboard links to the Admin Console, where staff accounts can be created and roles assigned.
- **Instructor:** An administrator creates an instructor account in Admin Console → Staff & roles. The instructor signs in through the same sign-in form and receives the Instructor Dashboard and Academic Workspace.

Student self-registration intentionally creates student accounts only. Do not share administrator credentials. For a demonstration, create a separate instructor account rather than changing the role of your everyday student account.

### Role-based dashboard workflow

- **Student:** Create an account from the sign-up tab. After sign-in, the student dashboard, courses, adaptive quizzes, learning paths, goals, AI Tutor, resources, and analytics are available.
- **Administrator:** Create the first administrator once with `python create_admin.py`, then sign in through the same sign-in form. The administrator dashboard links to the Admin Console, where staff accounts can be created and roles assigned.
- **Instructor:** An administrator creates an instructor account in Admin Console → Staff & roles. The instructor signs in through the same sign-in form and receives the Instructor Dashboard and Academic Workspace.

Student self-registration intentionally creates student accounts only. Do not share administrator credentials. For a demonstration, create a separate instructor account rather than changing the role of your everyday student account.

---

## Dataset Attribution

- **UCI Student Performance Dataset** (Cortez & Silva, 2008): `student-mat.csv` and `student-por.csv` (1,044 real student records; 1,017 after cleaning & deduplication) downloaded from `https://archive.ics.uci.edu/dataset/320/student+performance`.
- **OULAD** (`https://analyse.kmi.open.ac.uk/open_dataset`) & **ASSISTments** (`https://sites.google.com/site/assistmentsdata/`): Schema-referenced in `data/README.md`, with an explicitly labeled synthetic sample (`data/sample/sample_student_interactions.csv`) included for out-of-the-box BKT sequence evaluation.


## SEPM Documentation

See `docs/SEPM_SUBMISSION.md` for the project scope, stakeholder list, functional/non-functional requirements, process-model selection, proposed Agile sprint plan, XP practices, risk register, test plan, and requirement traceability. See `docs/uml_diagrams.md` for the use-case, class/domain, sequence, and architecture diagrams. Replace proposed sprint dates/status with your team's actual evidence before submitting.


## Login screen: choosing Student, Instructor, or Administrator

The three workspace cards on the sign-in page are now interactive buttons. Click
**Continue as Student**, **Continue as Instructor**, or **Continue as Administrator**
to select the role, then enter the credentials for an account with that role. The
role is checked against the account stored in SQLite; selecting a role does not
grant that role to an account.

- First administrator: from this project folder, run `python create_admin.py` once.
- Instructor: sign in as Administrator, open **Admin Console**, then the **Staff & roles**
  tab, complete **Create staff account**, and select `instructor`.
- Student: use **Create Student Account**. Student self-registration cannot create staff.

If an account is already signed in in a browser tab, click **Sign Out** before testing
another role. If you created an account but cannot sign in, verify you are running
`streamlit run app.py` from this extracted project folder so the app and
`create_admin.py` use the same `database/ai_tutor.db`.


## Visual design

The interface uses a professional navy-and-teal palette, DM Sans for body text, and Manrope for headings. The light theme uses a soft blue-gray canvas with white cards; the dark theme uses deep navy surfaces with high-contrast text. Google Fonts load when an internet connection is available, with system-font fallbacks provided.
