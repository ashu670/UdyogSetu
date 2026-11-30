# UdyogSetu — Industrial Approvals, Compliance & Government Support Portal

**Group 15 · Continuous Assessment 3 (Autumn 2026)**  
**Project Theme:** *Efficiency in streamlining industrial approvals, compliance processes, and access to government support services*

UdyogSetu is a full-stack **Django + SQL** single-window web platform that eliminates repetitive department form submissions, enforces transparent SLA tracking, automates post-approval compliance reminders, and matches MSMEs with eligible central and state government support schemes.

---

## Team Members (Group 15)

| Name | Roll / Section Code | Registration Number |
| :--- | :--- | :--- |
| **Abhay Lal** | `RK3M2323B51` | `12315089` |
| **Chandan Mukati** | `RK3M2323B52` | `12315694` |
| **Lovenish Thakur** | `RK3M2323B54` | `12316767` |
| **Ayush Verma** | `RK3M2323B55` | `12316940` |

---

## Tech Stack

- **Backend:** Python 3.10+, Django 5.2 (MVT architecture, ModelForms, `transaction.atomic()`)
- **Database:** SQLite3 (local development) / MySQL or PostgreSQL via Django ORM
- **Frontend:** Django Templates, HTML5, CSS3, Bootstrap 5
- **Auth & Security:** Django Auth (PBKDF2 hashing), CSRF protection, XSS template escaping, role-based access control

---

## Core Modules & CRUD Features

1. **Enterprise KYB Profiles (`accounts`):** Create, view, edit, and delete enterprise profiles with PAN validation, MSME tier, sector, and pollution category.
2. **Pre-Approval License Wizard (`approvals`):** Evaluates sector, pollution category, and workforce size against SQL license rules to generate a tailored clearance checklist, fee estimate, and SLA summary.
3. **Single-Window Common Application Form (`approvals`):** Create, save as draft, edit, submit, and delete CAFs with atomic routing into department sub-applications (`DepartmentSubApplication`), officer review queues, query/reply loops, and printable NOC certificates.
4. **Compliance Calendar (`compliance`):** Automatically schedules recurring compliance tasks when a clearance is approved, computes Compliance Health %, and supports full CRUD + proof uploads + one-click completion.
5. **Government Schemes & Subsidies (`schemes`):** Search/filter active schemes with automatic eligibility matching, Admin scheme CRUD, and full CRUD + officer review for scheme applications.
6. **Document Vault, Fee Checkout & Grievances (`grievances`):** Reusable document uploads (PDF/JPG/PNG ≤ 5 MB), simulated fee payment with printable receipt, and SLA grievance ticketing.

---

## Project Structure

```text
UdyogSetu/
├── udyogsetu/        # Project settings, URLs, WSGI/ASGI, shared mixins
├── accounts/         # Auth, UserProfile roles, EnterpriseProfile CRUD
├── approvals/        # License Wizard, CAF routing, Officer SLA Queue, Rules CRUD
├── compliance/       # ComplianceTask calendar & renewal tracking
├── schemes/          # GovernmentScheme catalog & SchemeApplication CRUD
├── grievances/       # Document Vault, FeeReceipt checkout & GrievanceTicket CRUD
├── templates/        # Minimal dark-and-light Bootstrap 5 HTML templates
├── static/css/       # Custom obsidian + glow styling
├── manage.py
└── requirements.txt
```

---

## Setup & Run Locally

### 1. Clone & Install Dependencies
```bash
git clone https://github.com/ashu670/UdyogSetu.git
cd UdyogSetu
python -m venv .venv
# On Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# (Or if using MSYS2 Python venv: .\.venv\bin\python.exe)
pip install -r requirements.txt
```

### 2. Run Migrations & Seed Demo Data
```bash
python manage.py migrate
python manage.py seed_udyogsetu
```

### 3. Start the Development Server
```bash
python manage.py runserver
```
Open `http://127.0.0.1:8000` in your browser.

### 4. Run Automated Tests
```bash
python manage.py test -v 2
```

---

## Demo Accounts (Seeded)

| Role | Username | Password |
| :--- | :--- | :--- |
| **Industrial Applicant** | `applicant1` | `Demo@1234` |
| **SPCB Nodal Officer** | `officer_spcb` | `Demo@1234` |
| **Portal Administrator** | `admin` | `Admin@1234` |
