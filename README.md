📚 Intelligent Book Summarizer
An end-to-end AI-powered book summarization system that allows users to upload books, generate customizable summaries using a transformer-based model, manage summary versions, compare summaries, and export results. The application includes a full authentication system, admin dashboard, robust error handling, and comprehensive testing.

🚀 Features Overview
👤 User Features


User registration and login


Upload books (TXT, PDF, DOCX)


Automatic text extraction and validation


Generate summaries with:


Length control (Short / Medium / Long)


Style selection (Paragraph / Bullet Points)


Detail level (Concise / Detailed)




Summary versioning and history


Compare different summary versions


Export summaries as TXT or PDF


Dark mode (global, persistent)


Responsive UI (desktop, tablet, mobile)


🛡️ Admin Features


Admin login and role-based access


View system analytics


Manage users (deactivate, reset password)


View books and summaries


Backup database


Monitor system usage



🧠 AI Model


Model Used: BART (bart-large-cnn)


Pretrained model loaded locally


Safe input limits to prevent system crashes


Graceful fallback when summarization fails



🏗️ Tech Stack
Backend


Python


Flask


SQLAlchemy


Flask-Limiter (rate limiting)


Flask-Login (session handling)


Logging module


Frontend


Streamlit


Custom CSS for UI polish


JavaScript (clipboard support)


Database


SQLite (development)


Easily extendable to PostgreSQL/MySQL


Testing


Pytest


Flask test client



📁 Project Structure
IntelligentBookSummarizer/
│
├── backend/
│   ├── app.py
│   ├── auth.py
│   ├── database.py
│   ├── db_models.py
│   ├── models/
│   │   └── bart_summarizer.py
│   ├── utils/
│   │   ├── bullet_formatter.py
│   │   ├── export_utils.py
│   │   ├── validators.py
│   │   └── summary_postprocess.py
│   └── admin/
│
├── frontend/
│   ├── app.py
│   ├── pages/
│   │   ├── 1_Login.py
│   │   ├── 2_Register.py
│   │   ├── 3_Upload.py
│   │   ├── 4_Dashboard.py
│   │   ├── 6_Generate_Summary.py
│   │   ├── 7_Compare_Summaries.py
│   │   └── 8_Admin_Dashboard.py
│   └── utils/
│
├── tests/
│   ├── test_auth.py
│   ├── test_upload.py
│   ├── test_summarize.py
│   ├── test_export.py
│   ├── test_security.py
│   └── test_admin.py
│
├── instance/
│   └── app.db
│
├── logs/
│   └── app.log
│
├── requirements.txt
├── README.md
└── TEST_CASES.md


⚙️ Installation & Setup
1️⃣ Clone the Repository
git clone https://github.com/your-username/IntelligentBookSummarizer.git
cd IntelligentBookSummarizer

2️⃣ Create Virtual Environment
python -m venv venv
venv\Scripts\activate   # Windows

3️⃣ Install Dependencies
pip install -r requirements.txt

4️⃣ Run Backend
python -m backend.app

Backend runs on:
http://127.0.0.1:5000

5️⃣ Run Frontend
streamlit run frontend/app.py

Frontend runs on:
http://localhost:8501


🧪 Testing
Run all tests:
pytest -v

Test Coverage


Authentication


File upload


Summarization flow


Export functionality


Rate limiting


Admin access


Security checks


✅ All tests pass successfully.

🔐 Security Features


Session-based authentication


Role-based authorization


Rate limiting to prevent abuse


Input validation for all forms


Secure file handling


User-friendly error messages



🎨 UI/UX Enhancements


Clean and consistent layout


Global dark mode toggle


Responsive design


Accessible labels and navigation


Helpful tooltips and onboarding hints



📌 Future Improvements


Cloud storage support


Background job processing


Model fine-tuning


Multi-language summarization


Deployment with Docker


