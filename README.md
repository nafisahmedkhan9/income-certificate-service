# SevaSetu AI – महाराष्ट्र उत्पन्न प्रमाणपत्र कार्यप्रवाह प्रणाली

**AI-assisted Income Certificate Processing for Maharashtra Government Officers**

SevaSetu AI is a bilingual (Marathi and English) workflow management application designed to simplify income certificate processing for government officers at the Tehsil level.

The application provides a centralized dashboard for pending applications, role-based application processing, AI-assisted document verification, transparent decision-making and a complete audit history.

> **Assignment prototype:** This application uses synthetic data and SQLite. It is not connected to the Maharashtra Government or Aaple Sarkar portal. It must not be used to issue real government certificates or make actual eligibility decisions.

---

## 1. Problem Statement

Income certificate applications require multiple levels of verification before a decision can be made.

Government officers need to review applicant details, identity documents, address proofs, income evidence and other supporting documents.

When information is incomplete or inconsistent, applications may need to be returned for correction.

Common operational challenges include:

- Difficulty identifying applications requiring immediate attention.
- Repeated manual verification of supporting documents.
- Limited visibility into the current processing stage.
- Delays caused by incomplete applications.
- Difficulty tracking remarks and previous decisions.
- Lack of a consolidated application history.
- Language barriers for field-level and extension-level workers.

SevaSetu AI aims to make these activities easier through a simple, mobile-friendly, bilingual application.

## 2. Target Users

The application supports three officer roles.

| Role | Responsibility |
|---|---|
| Tehsil Clerk (तहसील लिपिक) | Initial application and document verification |
| Awwal Karkun (अव्वल कारकून) | Second-level verification |
| Nayab Tahsildar (नायब तहसीलदार) | Final review and decision |

The exact designated authority must be configurable for the relevant district or ward.

## 3. Government Service and Workflow

Selected service: Maharashtra Income Certificate (उत्पन्न प्रमाणपत्र).

The prototype models the following departmental workflow:

### Stage 1: Application Received

An application is assumed to have been submitted through an existing citizen service channel.

The prototype stores:

- Application reference number.
- Applicant name.
- Address, village and taluka.
- Income year.
- Annual family income.
- Family member and income details.
- Purpose of certificate.
- Supporting documents.
- Application submission date.
- Notified service deadline.
- Application status.

### Stage 2: Tehsil Clerk Verification

The clerk checks:

- Application form completeness.
- Applicant identity information.
- Address information.
- Income-related supporting documents.
- Self-declaration.
- Payment information, where available.
- Consistency between application information and uploaded evidence.

Available actions:

- Forward to Awwal Karkun.
- Return to applicant for correction.

### Stage 3: Awwal Karkun Verification

The Awwal Karkun reviews:

- Clerk verification remarks.
- Applicant information.
- Supporting documents.
- Income evidence.
- Previous correction history.
- Potential inconsistencies.

Available actions:

- Forward to Nayab Tahsildar.
- Return to applicant for correction.

### Stage 4: Final Decision

The Nayab Tahsildar reviews the complete application and previous verification history.

Available actions:

- Approve.
- Reject with mandatory reason.
- Return for correction.

Only the authorized final officer can approve or reject an application.

Approval in this prototype means that the workflow has been marked approved. Actual digitally signed certificate generation and government portal integration are outside the assignment scope.

### Return and Resubmission

When an application is returned:

1. The officer must enter a correction reason.
2. The application moves to `returned`.
3. The applicant correction step is represented in the prototype.
4. A designated clerk records the resubmission and updated information.
5. The application re-enters the clerk verification stage.
6. Previous remarks and actions remain visible in history.

Do not delete or overwrite previous application events.

## 4. Document Verification Checklist

Implement configurable document categories based on the published Maharashtra income certificate checklist.

### Identity Proof – Any One

- Aadhaar Card.
- PAN Card.
- Passport.
- Voter ID.
- Driving Licence.
- RSBY Card.
- MNREGA Job Card.
- Government or semi-government identity card.
- Applicant photograph, where applicable.

### Address Proof – Any One

- Aadhaar Card.
- Ration Card.
- Passport.
- Voter ID.
- Electricity Bill.
- Water Bill.
- Telephone Bill.
- Driving Licence.
- Property Tax Receipt.
- Rent Receipt.
- Applicable 7/12 and 8A land records.

### Income Proof – Depending on Applicant Circumstances

- Income Tax Return or income tax statement.
- Form 16 for salaried applicants.
- Salary or pension bank certificate, as applicable.
- Circle Officer verification report.
- Talathi report and applicable 7/12 and 8A records for landowners.

### Additional Documents

- Self-declaration.
- Age proof for minor applicants, where applicable.
- Medical or health officer certificate when required for a medical-facility purpose.
- Other documents required by the applicable service checklist.

Important: The application must support conditional document requirements. For example, Form 16 should not be mandatory for every applicant. The officer must be able to mark a document as not applicable with an explanation.

Never automatically reject an application just because a document is absent from a generic checklist.

Refer to the latest official district and Aaple Sarkar requirements before production use.

## 5. Main Features

### 5.1 Authentication and Authorization

- JWT-based login.
- Three predefined demo officer accounts.
- Role-based access control.
- Secure password hashing.
- Session expiration.
- Protected API endpoints.
- Logout functionality.

### 5.2 Dashboard

Display:

- Total applications.
- Applications pending with the logged-in officer.
- Applications awaiting correction.
- Approved applications.
- Rejected applications.
- Overdue applications.
- Applications approaching their deadline.
- Priority-based pending application list.

Application priority should consider:

1. Overdue applications.
2. Applications approaching the 15-day service deadline.
3. Applications pending for the longest duration.
4. Applications returned for correction.

Clearly distinguish applications assigned to the current officer from organization-wide totals.

### 5.3 Application Management

Each application should display:

- Reference number.
- Applicant name.
- Village and taluka.
- Purpose.
- Annual income.
- Submission date.
- Due date.
- Current processing stage.
- Priority indicator.
- Previous remarks.

Provide search and filters for:

- Reference number.
- Applicant name.
- Village.
- Status.
- Application date.
- Due date.
- Current processing stage.

### 5.4 Application Details

Provide a complete application detail screen with:

- Applicant profile.
- Family and income information.
- Document checklist.
- Document preview or metadata.
- Officer verification remarks.
- AI assistance.
- Previous workflow activities.
- Current officer actions.

### 5.5 AI Assistance

The **AI assistance** tab of an application offers a review in the current language. Rule-based checks always run; when a Groq API key is configured, a language model adds a summary, a suggested next step, draft remarks and up to three further points. Each point shows whether it came from an automatic check or the AI, and the officer can mark it correct, not correct or ignored.

How it is kept safe:

- AI code receives a redacted, read-only copy of the record. Names on record, addresses, reference numbers, long numbers and uploaded files are not sent. A name typed in another spelling or script inside free text would not be recognized, so use synthetic data only.
- An answer is discarded, and the rule-based checks are shown instead, if it mentions approval, rejection, eligibility or authenticity, contains an amount that is not in the record, points to evidence that does not exist, or is in the wrong language.
- The model can still misread or word something wrongly. The page says so, and officers must check every point.
- Draft remarks can be inserted only when forwarding or returning an application. Approval and rejection remarks are always written by the officer.
- An unchanged application is not sent twice. The free Groq account used here reported limits of 100 requests and 8,000 tokens in December 2026 (about 3 reviews a minute); beyond them, the rule-based checks are shown with an explanation.

AI must assist officers, not replace their judgment.

At every verification stage, provide contextual AI assistance.

Clerk stage:
- Application completeness summary.
- Missing document category detection.
- Applicant information consistency checks.
- Suggested initial verification points.

Awwal Karkun stage:
- Summary of previous verification.
- Identification of unresolved observations.
- Comparison of entered income information with available evidence.
- Suggested additional verification points.

Nayab Tahsildar stage:
- Complete application summary.
- Summary of both previous officers' remarks.
- Outstanding verification observations.
- Suggested questions or issues requiring attention.

AI response must contain:
- Summary.
- Findings.
- Supporting evidence references, where available.
- Potential inconsistencies.
- Suggested next step.
- Limitations and disclaimer.

AI must never:
- Approve an application.
- Reject an application.
- Declare someone eligible or ineligible.
- Invent missing information.
- Treat an OCR result as verified evidence.
- Automatically modify application records.
- Present an unverified observation as a confirmed fact.

The final decision always belongs to the authorized officer.

### 5.6 Application History and Audit Trail

Every meaningful action must create an audit event.

Record:

- Application ID.
- Actor ID.
- Actor name and role.
- Action performed.
- Previous status.
- New status.
- Remarks.
- Timestamp.
- Relevant correction or resubmission reference.

History must be append-only through normal application operations.

### 5.7 Bilingual Interface

Provide complete Marathi and English language support.

The language switch must cover:

- Navigation.
- Dashboard.
- Tables.
- Application details.
- Document checklist.
- Workflow status.
- Action buttons.
- AI summaries and findings.
- Validation errors.
- Success messages.
- Empty states.
- History labels.

Use Marathi terminology appropriate for Maharashtra government offices.

Store workflow statuses as language-independent identifiers and translate their display labels in the frontend.

## 6. Technology Stack

### Frontend

- React.
- TypeScript.
- Vite.
- React Router.
- Axios or Fetch API.
- Lucide React icons.
- CSS or Tailwind CSS.
- Responsive design.

### Backend

- Python.
- FastAPI.
- SQLAlchemy.
- Pydantic.
- JWT authentication.
- Passlib or a maintained password hashing library.
- Python dotenv.

### Database

SQLite.

Use SQLAlchemy ORM so the database layer can be migrated later if required.

The assignment must run without PostgreSQL, Redis, Docker or external database infrastructure.

### AI

- Groq API as an optional AI provider, with the model `openai/gpt-oss-120b`. The original plan named Gemini; the owner chose Groq.
- Rules-based fallback when the API key is unavailable.
- A consistent AI service interface so providers can be changed later.

AI must not be required for the core workflow to operate.

## 7. Database Design

Create the following main entities:

### users
- id
- name
- email
- password_hash
- role
- is_active
- created_at

### applications
- id
- reference_number
- applicant_name
- applicant_address
- village
- taluka
- district
- income_year
- annual_family_income
- family_size
- purpose
- applicant_category
- status
- priority
- submitted_at
- due_at
- created_at
- updated_at

### family_members
- id
- application_id
- name
- relationship
- occupation
- annual_income
- income_source

### documents
- id
- application_id
- document_type
- file_name
- file_path
- verification_status
- remarks
- uploaded_at
- verified_by
- verified_at

### workflow_events
- id
- application_id
- actor_id
- action
- from_status
- to_status
- remarks
- created_at

### ai_reviews
- id
- application_id
- officer_id
- stage
- language
- provider
- request_summary
- response_json
- created_at

### application_assignments
- id
- application_id
- assigned_to
- assigned_by
- assigned_at
- is_active

### application_corrections
- id
- application_id
- requested_by
- correction_reason
- resubmitted_at
- resubmitted_by
- created_at

### system_settings
- id
- setting_key
- setting_value
- updated_at

Add appropriate foreign keys, indexes, validation constraints and timestamps.

## 8. Suggested API Endpoints

### Authentication

- POST `/api/auth/login`
- GET `/api/auth/me`
- POST `/api/auth/logout`

### Health and reports

- GET `/api/health`
- GET `/api/reports/metrics`

### Dashboard

- GET `/api/dashboard/summary`
- GET `/api/dashboard/priority-applications`

### Applications

- GET `/api/applications`
- GET `/api/applications/filter-options`
- POST `/api/applications`
- GET `/api/applications/{id}`
- PUT `/api/applications/{id}`
- GET `/api/applications/{id}/history`

### Workflow

- POST `/api/applications/{id}/start-review`
- POST `/api/applications/{id}/forward`
- POST `/api/applications/{id}/return`
- POST `/api/applications/{id}/resubmit`
- POST `/api/applications/{id}/approve`
- POST `/api/applications/{id}/reject`

### Documents

- GET `/api/applications/{id}/documents`
- POST `/api/applications/{id}/documents`
- PUT `/api/documents/{id}/verify`
- GET `/api/documents/{id}/file`

### AI

- POST `/api/applications/{id}/ai-assist`
- GET `/api/applications/{id}/ai-reviews`
- PUT `/api/ai-reviews/{id}/findings/{finding_id}/feedback`

### Administration

- GET `/api/admin/users`
- GET `/api/admin/settings`
- PUT `/api/admin/settings`

Every endpoint must enforce authentication and authorization.

## 9. Demo Credentials

Password for all accounts: `Demo@12345`

| Officer | Email |
|---|---|
| Tehsil Clerk | clerk@sevasetu.demo |
| Awwal Karkun | reviewer@sevasetu.demo |
| Nayab Tahsildar | officer@sevasetu.demo |

These are synthetic demonstration accounts only. Never use these credentials in production.

## 10. Impact Measurement

The application should make it possible to measure:

- Average and median processing time.
- Percentage of applications processed within the notified deadline.
- Average time spent at each verification stage.
- Percentage of applications returned for correction.
- First-submission document completeness.
- Number of overdue applications.
- AI finding precision based on officer verification.
- Frequency of AI recommendations accepted or overridden.

Do not claim actual productivity improvements without a pilot and measured baseline data.

## 11. Technical and Security Decisions

- Use SQLite for assignment simplicity.
- Use SQLAlchemy ORM.
- Use JWT for authentication.
- Implement role-based permissions in the backend, not just the UI.
- Keep audit events append-only.
- Validate all input using Pydantic.
- Store passwords using secure password hashing.
- Keep API keys in environment variables.
- Never commit `.env` files.
- Avoid storing real Aadhaar numbers or other sensitive identity data in demo records.
- Use synthetic data only.
- Validate document uploads, file types and sizes.
- Never expose uploaded documents through public static URLs.
- Restrict AI input to the minimum necessary information.
- Do not send real applicant personal data to an external AI provider in the assignment.
- Display AI disclaimers prominently.
- Support Marathi Unicode throughout the database and frontend.

## 12. Local Setup

**Current status:** the complete workflow works in Marathi and English. AI assistance (section 5.5) works with or without an API key, and the application is deployed (section 15). Progress is tracked in section 20 of `IMPLEMENTATION_PLAN.md`; [docs/DEMO.md](docs/DEMO.md) is a guided tour.

Requirements:
- Python 3.11+
- Node.js 22.22+ or 24+
- npm

Backend:

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env

uvicorn app.main:app --reload --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

The development server forwards `/api` to `http://127.0.0.1:8000`. To use another backend address, copy `.env.example` to `.env` and change `BACKEND_URL`.

Open:

- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- Swagger documentation: http://localhost:8000/docs

The first backend startup creates the SQLite database in `backend/data/`, applies migrations and adds the demo officers and synthetic applications. Later startups keep existing data.

Set `JWT_SECRET` in `.env` to stay logged in across backend restarts; `.env.example` shows how to generate one. It is required in production.

For AI summaries, set `GROQ_API_KEY` in `backend/.env` ([create a key](https://console.groq.com/keys)) and restart the backend. `CHAT_MODEL` selects the model. Without a key, only the rule-based checks are shown.

Run these from `backend` with the virtual environment active:

```bash
# Run the tests
pip install -r requirements-dev.txt
pytest

# The same tests, faster
pytest -n 4

# Delete ALL data and recreate the demo data with dates relative to today
python -m app.cli reset-demo --yes
```

## 13. Testing

```bash
# In backend, with the virtual environment active
pytest

# In frontend
npm test            # unit and component tests
npm run typecheck
npm run build
npm run e2e         # browser tests: need Google Chrome and backend/.venv
```

The browser tests start their own servers on ports 8010 and 4173, with production settings and a temporary database. They do not touch development data.

What is covered:

Backend:
- Authentication tests.
- Role authorization tests.
- Workflow transition tests.
- Return and resubmission tests.
- Approval and rejection tests.
- Audit history tests.
- AI tests: rules, fallback, refused answers, redaction, and no changes to records. They use a stand-in and never call Groq.
- Input validation tests.

Frontend:
- Login and logout.
- Marathi/English switching.
- Dashboard loading.
- Application search and filtering.
- Application details.
- AI assistance.
- Officer actions.
- History display.
- Responsive layout.

End-to-end:
- Clerk → Reviewer → Final Officer → Approval.
- Clerk → Return → Resubmission → Approval.
- Reviewer → Return → Resubmission.
- Final Officer → Rejection.
- Unauthorized role attempting an action.
- Application deadline and overdue handling.

## 14. Project Structure

```text
sevasetu-ai/
├── README.md
├── IMPLEMENTATION_PLAN.md
├── docs/                  (architecture, schema, demo tour)
├── render.yaml
├── .gitignore
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── api/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── middleware/
│   │   ├── security/
│   │   └── utils/
│   ├── migrations/
│   ├── tests/
│   ├── data/              (created at startup: database and uploads)
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── api/
    │   ├── assets/
    │   ├── components/
    │   ├── layouts/
    │   ├── pages/
    │   ├── features/
    │   ├── hooks/
    │   ├── context/
    │   ├── i18n/
    │   ├── types/
    │   ├── test/
    │   └── utils/
    ├── e2e/
    ├── public/
    ├── package.json
    ├── vite.config.ts
    ├── vercel.json
    └── .env.example
```

## 15. Deployment

Recommended assignment deployment:

- Frontend: Vercel.
- Backend: Render.
- Database: SQLite on the backend host.

### Known limitation: no persistent storage on the free plan

This project asks for persistent storage, and the free Render plan used here **does not meet that requirement**. It has no persistent disk:

- The service sleeps after 15 minutes without visitors, and the next visit takes about a minute to load.
- On every sleep, restart or deploy, new applications, decisions, history and uploads are lost. The demo accounts and 25 sample applications are recreated at startup.

To keep data, use a paid plan with a disk (about $7.25 a month in December 2026). In `render.yaml`, change `plan` to `starter`, set `DATA_DIR` to `/var/data`, add the block below next to `healthCheckPath`, and push:

```yaml
    disk:
      name: data
      mountPath: /var/data
      sizeGB: 1
```

### Steps

The repository contains `render.yaml` and `frontend/vercel.json`. The application is deployed:

- Application: <https://sevasetu-income-certificate.vercel.app>
- Backend health check: <https://sevasetu-api-k2rq.onrender.com/api/health>

1. Push the repository to GitHub.
2. In Render, create a Blueprint from the repository. Render asks for `GROQ_API_KEY`, which is optional, and `ALLOWED_ORIGINS`; enter the planned Vercel address, such as `https://your-project.vercel.app`, without a trailing slash.
3. Open `https://<your-backend>.onrender.com/api/health` and check that it reports `ok`.
4. In `frontend/vercel.json`, set the `/api` destination to your Render address, and push.
5. In Vercel, import the repository with `frontend` as the root directory and Node.js 24. No environment variables are needed.
6. If the final Vercel address differs, update `ALLOWED_ORIGINS` in Render. Otherwise every login is refused with `ORIGIN_NOT_ALLOWED`.
7. Log in with all three accounts, upload a document, and complete the workflow. Then restart the Render service and check that the demo data is back and login works. With a disk, check instead that the upload is still there.

If the Render service already exists, Render does not ask for a new secret: add `GROQ_API_KEY` under **Environment** yourself.

The browser only talks to the Vercel address, which forwards `/api` to Render. This keeps the session cookie first-party.

To refresh the demo data, restart the service in Render. With a paid plan and a disk, run `python -m app.cli reset-demo --yes` in the Render shell instead. Both delete everything, including history.

Important deployment requirements:

- Configure persistent storage for the SQLite database, and do not store it on an ephemeral filesystem. **Not met on the free plan**; see the limitation above.
- Configure CORS for the deployed frontend domain.
- Configure environment variables securely.
- Use HTTPS.
- Do not expose debug mode.
- Use a strong JWT secret.
- Use synthetic demonstration data.
- Provide demo credentials to the hiring team.

For concurrent production workloads, migrate to PostgreSQL after the assignment. SQLite is selected specifically for this prototype.

## 16. Definition of Done

The assignment is complete when:

1. A user can log in using all three officer roles.
2. Each role sees the correct pending applications.
3. Applications can move through all three verification stages.
4. Applications can be returned for correction.
5. Resubmission preserves previous history.
6. The final officer can approve or reject.
7. Unauthorized officers cannot perform restricted actions.
8. AI assistance works with and without an API key.
9. AI cannot make final decisions.
10. Both Marathi and English interfaces work.
11. Dashboard counts and overdue indicators are accurate.
12. Every workflow action is recorded.
13. The application works with SQLite after restarting the backend.
14. Backend and frontend tests pass.
15. The application is responsive and usable on mobile.
16. README and implementation documentation are complete.
17. The live application and GitHub repository are accessible.

---

**Project principle:** Build a reliable, simple and transparent tool for government officers. AI should reduce repetitive work and improve visibility, while officers retain complete responsibility for decisions.
