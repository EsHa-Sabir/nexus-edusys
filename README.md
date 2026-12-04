# Nexus EduSys - School Management & LMS System

Nexus EduSys is a Django-based school management platform designed around four application roles: **Super Admin, School Admin, Teacher, and Student**. It brings student administration, academic operations, assessment, communication, and finance workflows into one web application.

> **Project status:** Academic and school-management workflows are implemented in the uploaded source. The included `docs/requirements.docx` and `docs/ERD.png` preserve the requirements and data-model references used during development. Review the configuration and deployment notes before using this project outside local development.

## Core modules

| Module | Main responsibilities |
|---|---|
| Accounts | Email-based authentication, role-aware redirects, profile management, account and access status |
| Admissions | Student admission and re-admission records, admission data validation |
| Academics | Academic years, classes, sections, class sections, enrollments, subjects, teacher allocations, study groups, student-group mapping |
| Promotion | Academic-year rollover, final-term evaluation, merit-based class/section allocation, Grade 9 to 10 transition, Grade 10 graduation |
| Attendance | Daily attendance entry by the relevant class teacher and student attendance history |
| Exams | Three-term exam setup, teacher marks entry, result calculation, admin result oversight and override |
| Finance | Student fee records, fee payment status, teacher salary records and payment status |
| Quizzes / LMS | Physical, auto-evaluated MCQ, online Q&A, and file-upload quiz workflows; teacher evaluation and mark overrides |
| Timetable | Class-section, teacher, and student timetable views |
| Notices | Admin and teacher notices with targeted distribution to relevant users or groups |

## Highlights

- **Role-based portals:** separate administrative, teacher, and student experiences.
- **Structured academic records:** academic years, classes, sections, enrollments, subjects, allocations, and study groups.
- **Annual promotion workflow:** Nursery through Grade 8 use final-term performance rules; Grade 9 transitions to Grade 10 while preserving section/roll number; Grade 10 students are marked as graduated.
- **Assessment workflows:** exam-term result entry and multiple quiz types, including automatic MCQ evaluation and teacher-reviewed submissions.
- **Operational workflows:** attendance, fees, salaries, notices, and timetables.
- **Layered Django codebase:** models, forms/validators, selectors, services, views, and templates are organized by domain app.

## Technology stack

- **Backend:** Python, Django 6.0.7
- **Database:** SQLite for local development (configured in `config/settings.py`)
- **Frontend:** Django Templates, HTML, CSS, JavaScript, Bootstrap 5 styling
- **Forms:** django-crispy-forms and crispy-bootstrap5
- **Media:** Django media storage for profile images and uploaded quiz papers
- **Data access:** Django ORM and relational database constraints

## Development workflow

The project was structured through the following software-development flow:

1. **Requirements gathering:** identify roles, permissions, admissions, academic-year rules, promotion policies, attendance, finance, exams, quizzes, notices, and timetable requirements.
2. **Database design:** translate the functional requirements into entities, relationships, keys, and uniqueness constraints; prepare the Entity Relationship Diagram (ERD).
3. **Django data layer:** implement domain models and migrations for the relational schema.
4. **Business logic:** implement validation and write workflows in forms, validators, and service modules (for example, annual student promotion and quiz evaluation).
5. **Read/query layer:** use `selectors.py` modules for filtered lists, search, dashboards, and other data retrieval.
6. **Request and interface layer:** connect URL routes to `views.py`, then render role-specific pages through Django templates, CSS, and JavaScript.
7. **Local verification:** apply migrations, run Django system checks, and manually verify the end-to-end role and academic workflows.

See [`docs/PROJECT_FLOW.md`](docs/PROJECT_FLOW.md) for the layer-by-layer flow, and [`docs/ERD.png`](docs/ERD.png) for the database diagram. The original requirements document is preserved at [`docs/requirements.docx`](docs/requirements.docx).

## Architecture at a glance

```mermaid
flowchart TD
    A[Browser / User] --> B[URL configuration]
    B --> C[views.py - request handling and permissions]
    C --> D{Operation type}
    D -->|Read / Search| E[selectors.py - query and filtering]
    D -->|Create / Update / Workflow| F[services.py - business logic]
    C --> G[forms.py and validators.py]
    E --> H[models.py / Django ORM]
    F --> H
    G --> F
    H --> I[(SQLite database)]
    C --> J[Django templates]
    J --> A
```

Typical domain apps are `accounts`, `admissions`, `academics`, `attendance`, `exams`, `finance`, `notices`, `quiz`, and `timetable`. Some modules keep their service logic in a `services/` package (for example, the academics promotion workflow).

## Repository structure

```text
Nexus_EduSys/
├── accounts/       # Custom user, role profiles, authentication and profiles
├── admissions/     # Admissions and re-admissions
├── academics/      # Academic years, classes, enrollments, allocations, promotion
├── attendance/     # Attendance recording and history
├── exams/          # Exam terms, marks, results
├── finance/        # Fees and teacher salaries
├── notices/        # Notices and audience distribution
├── quiz/           # Quizzes, questions, attempts and evaluation
├── timetable/      # Timetable planning and views
├── config/         # Django settings and root URLs
├── templates/      # Shared and role-specific HTML templates
├── static/         # CSS and JavaScript
├── docs/           # Requirements and ERD references
├── manage.py
├── requirements.txt
├── .env.example
└── README.md
```

## Local setup

### 1. Prerequisites

- Python 3.12 or later
- `pip`
- Git (optional, for cloning)

### 2. Clone and enter the repository

```bash
git clone <YOUR_REPOSITORY_URL>
cd <YOUR_REPOSITORY_FOLDER>
```

### 3. Create and activate a virtual environment

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Install dependencies and configure environment

```bash
pip install -r requirements.txt
```

Copy `.env.example` to `.env`, then replace the development-only secret with a new secret key before using the application beyond local testing.

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux**

```bash
cp .env.example .env
```

### 5. Apply migrations and create an administrator account

```bash
python manage.py migrate
python manage.py createsuperuser
```

### 6. Run the development server

```bash
python manage.py runserver
```

Open `http://127.0.0.1:8000/` in your browser. The Django administration site is configured at `/secret-backend-portal-99/` in the current project URL configuration.

## Configuration and publishing notes

- Do **not** commit `.env`, secret keys, production credentials, student data, uploaded media, or a populated local database.
- The repository `.gitignore` excludes local virtual environments, SQLite database files, media uploads, logs, and Python cache files.
- SQLite is configured for local development. Select and configure a production database before deployment.
- Set `DJANGO_DEBUG=False` and configure `DJANGO_ALLOWED_HOSTS` and a unique `DJANGO_SECRET_KEY` for a production environment.
- Configure secure HTTPS cookies, CSRF trusted origins, email delivery, static/media hosting, backups, and Django's deployment checklist before exposing the application publicly.
- The current project uses Django's console email backend for development; configure an SMTP or provider backend for real email delivery.

## Useful commands

```bash
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py test
```

## Project documentation

- [Requirements document](docs/requirements.docx)
- [Entity Relationship Diagram](docs/ERD.png)
- [Project development flow](docs/PROJECT_FLOW.md)

## Author

**Esha Sabir**  
GitHub: [EsHa-Sabir](https://github.com/EsHa-Sabir)  
LinkedIn: [esha-sabir](https://linkedin.com/in/esha-sabir)
