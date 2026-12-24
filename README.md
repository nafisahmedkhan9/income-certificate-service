# SevaSetu AI – महाराष्ट्र उत्पन्न प्रमाणपत्र कार्यप्रवाह प्रणाली

**AI-assisted Income Certificate Processing for Maharashtra Government Officers**

SevaSetu AI is a bilingual (Marathi and English) workflow management application designed to simplify income certificate processing for government officers at the Tehsil level.

The application provides a centralized dashboard for pending applications, role-based application processing, AI-assisted document verification, transparent decision-making and a complete audit history.

> **Assignment prototype:** This application uses synthetic data and SQLite. It is not connected to the Maharashtra Government or Aaple Sarkar portal. It must not be used to issue real government certificates or make actual eligibility decisions.

**Try it:** <https://sevasetu-income-certificate.vercel.app>. The login page has a button for each demo officer; the password is `Demo@12345`. The first visit can take about a minute while the free server wakes up. Use the मराठी/English button on the site, not browser translation.

| Question | Where |
|---|---|
| The problem and who it affects | [1](#1-problem-statement), [2](#2-target-users) |
| What changes for the officer: before and after | [1](#before-and-after) |
| What the application does, and the workflow | [3](#3-government-service-and-workflow), [5](#5-main-features) |
| Where AI helps and why | [5.5](#55-ai-assistance) |
| How impact would be measured, and why it should work | [10](#10-impact-measurement) |
| Main technical decisions | [11](#11-technical-and-security-decisions), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| How to run it locally | [12](#12-local-setup) |

---

## 1. Problem Statement

Families in Maharashtra need an income certificate (उत्पन्न प्रमाणपत्र) for scholarships, fee concessions, medical help and government schemes. The notified time limit is 15 days. When it is late, a student can miss an admission or scholarship date.

The Comptroller and Auditor General of India examined this service in [Report No. 1 of 2023](https://cag.gov.in/uploads/download_audit_report/2023/Report-No.-1-of-2023-PA-on-DPS-English-hyperlimked-0642151c79caa69.45874680.pdf) (Appendices 2.3 and 2.4):

| Income certificates | 2016-17 | 2017-18 | 2018-19 | 2019-20 | 2020-21 |
|---|---|---|---|---|---|
| Applications decided | 39.5 lakh | 46.1 lakh | 54.0 lakh | 58.4 lakh | 50.1 lakh |
| Decided after the 15-day limit | 11% | 27% | 57% | 0.3% | 5% |
| Still pending | 1.2 lakh | 0.7 lakh | 0.8 lakh | 0.5 lakh | 2.4 lakh |

- Over the five years, **about 50.7 lakh of 248.2 lakh decisions (20%) were late**. Delays fell sharply in 2019-20, but 2020-21 still had 2.6 lakh late decisions and the highest pending count of the five years.
- Across the 53 services examined, only 38% of pending applications were waiting for the department. The rest were waiting for the applicant or the service centre that applied for them (paragraph 2.8.1). An application stuck on a correction is therefore a large part of the problem, not only slow officers.

The figures end in 2020-21 and do not explain why individual applications were late.

### Before and after

"Before" describes manual handling with paper files and separate registers. It is our understanding of the work, **not an observation of a particular office**, and a pilot should check it first. "After" is what this prototype does today.

| The officer's task | Before | After |
|---|---|---|
| Decide what to do first | Go through the pile or list and work out each due date | The dashboard lists overdue work first, then work due within 3 days, then the oldest |
| Find missing documents | Compare the papers with the list by hand, for every application | The checklist marks missing and unchecked documents when the application is opened |
| Compare declared income with the family's income | Add up the members' incomes by hand | The total is calculated and any difference is shown |
| Understand what earlier officers did | Read through the notes in the file | All remarks and corrections are on one tab, and AI can summarise the record |
| Return an incomplete application | The reason can be vague or get lost | A written reason is required, stays in the history, and the application moves to a separate "returned" list |
| Know where an application is | Ask the person at the next desk | Status, current officer and due date are on every application |
| Explain a decision later | Search for the file | A permanent history shows who did what, when and why |
| See where time is lost | Count from registers | Reports show average days at each stage, including days spent waiting for the applicant |

**Best and worst cases**

| Case | Current process | With this application |
|---|---|---|
| **Best:** all documents present, everything matches | The limit is 15 days. The audit does not say how fast the quickest cases are | **Same-day approval is possible.** Each officer sees the file as soon as it is forwarded. If all three are available, our target is under one hour |
| **Common:** one document missing | The gap may be noticed only when the file is examined | The gap is marked when the clerk opens the file, so it can be returned the same day with a clear reason. The total time then depends on the applicant |
| **Worst:** several problems, returned before, overdue | Can pass the limit: 57% of decisions were late in 2018-19, the worst year in the audit | Listed first as overdue, with earlier reasons and gaps in one place. It can still take days, because of the applicant or a local enquiry |

"Under one hour" is a target for the best case, not a measured result, and some offices may already be quick with simple cases. A pilot would test both.

What does **not** change: officers still check every document and make every decision, and local enquiries, such as a Talathi's report, still happen outside this application.

No time saving is claimed, because none has been measured. Section 10 explains how it would be.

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

```text
Submitted → Tehsil Clerk → Awwal Karkun → Nayab Tahsildar → Approved or Rejected
                 ↑               │                │
                 └── Returned to the applicant ───┘   (each officer can return it, with a reason)
```

The 15-day limit comes from the audit report above. The three-officer chain is an assumption: the designated officer differs between districts, and the chain was not confirmed with an office.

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

**Where AI helps, and why there**

| Stage | What the officer has to do | How AI helps | Why AI, and not only rules |
|---|---|---|---|
| Clerk | Judge whether the application is complete | Summarises the record, suggests what to compare, drafts the forwarding or return remark | Writing a clear remark in Marathi takes time; rules cannot write it |
| Awwal Karkun | Check the clerk's work without repeating all of it | Summarises earlier remarks and corrections, and points to what is still open | The remarks are free text, which rules cannot summarise |
| Nayab Tahsildar | Understand the whole file quickly before deciding | Summarises the record and what both officers wrote | Same reason; it offers no draft for approval or rejection |

Missing documents, income differences and deadlines are found by **ordinary rules, not AI**, because they need an exact answer every time. They still work when the AI service does not.

**How documents are verified today**

1. The clerk uploads a PDF, JPEG or PNG. The application checks only the file type and the size (up to 4 MB), and stores the file privately.
2. The checklist shows which required documents are missing or not yet checked.
3. An officer opens each document, compares it with the application, and records **Verified**, **Needs clarification**, **Invalid** or **Not applicable**. The last three need an explanation.
4. The result, officer and time are kept in the history. After a correction, every document is checked again.

**The application stores documents; it does not read them.** Neither the rules nor the AI see what is inside a file, so a wrong name, year or amount on a document must be noticed by the officer. The AI works only from the information typed into the application.

**What could make it faster later**

| Next step | How it would help |
|---|---|
| 1. Check the upload: blurred, cut off or the wrong type of document | The applicant can fix it at the counter instead of days later |
| 2. Read the name, address, income year and amounts, and show them beside the application | The officer confirms a highlighted difference instead of searching for it |
| 3. Run the same checks at the service centre, before submission | Likely the largest gain, because it prevents returns |
| 4. Fetch documents from official digital sources, where allowed | Less uploading and less doubt about whether a document is genuine. This is integration, not AI |

An officer would still confirm every value. Before any of this, reading accuracy must be measured on Marathi and handwritten papers, and processing of real documents needs approval, consent and a provider or local model suited to personal data. AI should not be used to declare a document genuine.

**How it works**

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

## 8. API Endpoints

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

### How it would be measured

1. **Baseline (4 weeks).** In one tehsil office, record the measures below for income certificates handled the current way, from registers and existing portal dates. Time a sample of officers for the hands-on minutes.
2. **Pilot (8 weeks).** The same office uses the application for new applications. Where possible, a similar office continues as before for comparison, because workload changes with the admission season.
3. **Compare** the same measures, and ask officers what slowed them down.

| Measure | Before | After | In Reports today |
|---|---|---|---|
| Decided within 15 days | Baseline | Pilot | Yes |
| Average and median days to a decision | Baseline | Pilot | Yes |
| Average days at each stage, and waiting for the applicant | Baseline | Pilot | Yes |
| Returned for correction | Baseline | Pilot | Yes |
| Complete at first submission | Baseline | Pilot | Yes |
| Overdue now | Baseline | Pilot | Yes |
| AI suggestions marked correct, or ignored | Not applicable | Pilot | Yes |
| Hands-on minutes per application | Timed sample | Timed sample | No, needs observation |
| Returned more than once | Baseline | Pilot | No, but the history contains it |

**Main measure:** the share decided within 15 days. **It must not get worse:** the share of decisions later found to be wrong, checked by a senior officer on a sample. Faster but less careful work would be a failure.

The Reports page of the demo shows calculated values from invented sample data. They are not evidence of impact.

### Why it should work

- **Overdue work is seen in time.** Sorting by deadline helps when applications are late because nobody noticed them.
- **Fewer rounds of correction.** Gaps are visible at the clerk's first check, and a clear written reason tells the applicant what to bring. The audit found that most pending applications were waiting outside the department.
- **Less repeated reading.** The second and third officers start from the earlier remarks and a summary.
- **It fits the officer's language and routine:** Marathi by default, the existing order of officers, and usable on a phone.

It would **not** help if the delay comes from too few officers, slow local enquiries or poor connectivity. Average days at each stage would show this early in a pilot.

## 11. Technical and Security Decisions

| Decision | Why |
|---|---|
| The backend decides permissions, allowed actions, deadlines and counts | Hiding a button is not security, and every screen shows the same answer |
| Append-only history, saved in the same transaction as each action | A decision can never exist without its record |
| Version number on every application | A double click or a second tab cannot act twice |
| Rules first, AI on top | Exact checks stay exact, and the tool works without the AI service |
| The AI code cannot reach the database or workflow | It is unable to approve or change a record, whatever the model answers |
| Statuses stored as language-neutral codes, with every text in two language files | A test fails if a Marathi or English text is missing |
| SQLite with one backend process | Enough for a prototype and simple to run; PostgreSQL is the next step for real use |

Rules followed throughout:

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

**Current status:** the complete workflow works in Marathi and English. AI assistance (section 5.5) works with or without an API key, and the application is deployed (section 15). [docs/DEMO.md](docs/DEMO.md) is a guided tour.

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
