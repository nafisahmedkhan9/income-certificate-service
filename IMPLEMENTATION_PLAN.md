# SevaSetu AI – Implementation Plan

## Instructions for Claude Code

You are a senior full-stack engineer, solution architect and UI/UX designer.

Your task is to design and implement a complete, professional, working government workflow application named **SevaSetu AI (सेतू सेवा)**.

This application is being developed as a technical hiring assignment. The final result will be reviewed by software engineers and product evaluators.

Do not create a basic CRUD application or a static dashboard. Build a complete, functional, polished application with realistic workflow behavior.

Read `README.md` before starting implementation.

---

# 1. Non-negotiable Technical Requirements

### Frontend
- React.
- TypeScript.
- Vite.
- React Router.
- Lucide React.
- Responsive design.
- Reusable components.
- Centralized API client.
- Centralized language management.

### Backend
- Python 3.11+.
- FastAPI.
- SQLAlchemy.
- Pydantic.
- JWT authentication.
- Secure password hashing.
- Service/repository architecture.
- API validation and exception handling.

### Database
Use SQLite only.

Database requirements:
- SQLite database file stored under backend application data.
- SQLAlchemy ORM.
- Foreign key enforcement.
- Appropriate indexes.
- Automatic initialization and seeding.
- Persistent data across application restarts.
- Database migrations using Alembic or an equivalent controlled schema migration approach.

Do not introduce:
- PostgreSQL.
- MongoDB.
- Redis.
- Docker as a mandatory dependency.
- External database infrastructure.

The complete application must run locally using Python and Node.js.

---

# 2. First Step: Analyze and Plan

Before writing code:

1. Read the complete README.
2. Understand the actual Maharashtra income certificate workflow.
3. Identify all application states and transitions.
4. Design the database schema.
5. Design API contracts.
6. Define the three officer roles and permissions.
7. Define the AI assistance contract.
8. Define the frontend page structure.
9. Define Marathi and English translations.
10. Prepare a task checklist.

Create the initial project structure.

Do not start by generating all frontend and backend code in one enormous file.

Use modular, maintainable code.

Create `IMPLEMENTATION_PLAN.md` as the implementation checklist and update it as work progresses.

---

# 3. Application Architecture

Use the following architecture:

```text
                 React Frontend
                       |
                 React Router
                       |
                Authentication
                       |
                 API Client
                       |
                 FastAPI Backend
                       |
              Authentication Layer
                       |
               Role Authorization
                       |
                 API Routers
                       |
                 Service Layer
                       |
                Repository Layer
                       |
                  SQLAlchemy
                       |
                    SQLite
                       |
             Persistent Application Data


                 AI Assistance
                       |
                 AI Service Layer
                       |
               Gemini API (Optional)
                       |
               Rules-Based Fallback
```

### Backend architecture rules

Keep responsibilities separate.

- API routers: Handle HTTP requests and responses.
- Schemas: Validate input and output.
- Services: Implement business logic.
- Repositories: Perform database operations.
- Models: Define database entities.
- Security: Authentication and authorization.
- AI services: Handle AI requests and fallback behavior.
- Utilities: Shared helpers.

Do not put workflow business logic directly inside API route handlers.

### Frontend architecture rules

Use:
- Feature-based modules.
- Reusable layouts.
- Reusable UI components.
- Centralized API services.
- Centralized translations.
- Shared TypeScript interfaces.
- Consistent loading and error states.

Avoid putting the entire application inside one App.tsx file.

---

# 4. Authentication and Role Management

Implement three predefined demo accounts.

| Email | Role | Password |
|---|---|---|
| clerk@sevasetu.demo | clerk | Demo@12345 |
| reviewer@sevasetu.demo | reviewer | Demo@12345 |
| officer@sevasetu.demo | officer | Demo@12345 |

Passwords must be hashed before storage.

Never store plaintext passwords.

### Authentication flow

1. User opens the application.
2. User is redirected to login if not authenticated.
3. User enters credentials.
4. Frontend calls the login API.
5. Backend validates credentials.
6. Backend generates a JWT.
7. Frontend stores the session securely.
8. User is redirected to their dashboard.
9. API requests include the authentication token.
10. Unauthorized users are redirected to login.

Prefer secure HttpOnly cookies if the deployment architecture supports them correctly. Otherwise implement a carefully documented token-storage strategy, short-lived tokens and logout/session expiration.

### Role permissions

| Feature | Clerk | Reviewer | Final Officer |
|---|---|---|---|
| View dashboard | Yes | Yes | Yes |
| View assigned applications | Yes | Yes | Yes |
| Initial verification | Yes | No | No |
| Second-level verification | No | Yes | No |
| Final decision | No | No | Yes |
| Forward application | Yes | Yes | No |
| Return application | Yes | Yes | Yes |
| Approve | No | No | Yes |
| Reject | No | No | Yes |
| View application history | Yes | Yes | Yes |
| View AI recommendations | Yes | Yes | Yes |

Enforce these permissions in the backend.

Hiding a button in React is not authorization.

---

# 5. Workflow Engine

Implement a real state machine.

Use these internal statuses:

```text
submitted
    |
    v
clerk_review
    |
    v
reviewer_review
    |
    v
final_review
    |
    +------> approved
    |
    +------> rejected
    |
    +------> returned
```

### Return workflow

A return can happen at any verification stage.

```text
clerk_review
     |
     v
returned
     |
     v
resubmitted
     |
     v
clerk_review
```

The same correction process applies when the application is returned by the reviewer or final officer.

### Important implementation detail

`returned` must not mean that the application has been permanently closed.

Implement a correction/resubmission lifecycle.

When an officer returns an application:

- Require a correction reason.
- Store the actor.
- Store the original stage.
- Record the previous status.
- Record the new status.
- Create a correction request.
- Keep the application visible in the correction queue.

When a clerk records applicant resubmission:

- Require resubmission remarks.
- Record resubmission time.
- Record the person recording it.
- Preserve all old remarks.
- Move the application to `clerk_review`.
- Make it available for fresh verification.

For this assignment, applicant-side resubmission is represented by an authorized clerk recording that the corrected application has been received. Do not imply that a citizen portal has been integrated.

### Workflow transition validation

Reject invalid operations.

Examples:

- Clerk cannot approve.
- Reviewer cannot approve.
- Clerk cannot forward a final-review application.
- Reviewer cannot perform initial verification.
- Final officer cannot forward to another officer.
- Approved applications cannot be modified through normal workflow actions.
- Rejected applications cannot be reopened through normal workflow actions.
- Returned applications cannot be approved without resubmission and fresh verification.

Require meaningful remarks for all actions.

Use database transactions so the application update and history event are committed together.

---

# 6. Dashboard Implementation

Create a professional dashboard.

### Layout

Left sidebar:
- Logo and application name.
- Dashboard.
- Applications.
- Pending with me.
- Returned applications.
- Completed applications.
- Reports.
- Language switch.
- User profile.
- Logout.

Main content:
- Welcome message.
- Date.
- Summary cards.
- Priority queue.
- Application list.
- Quick search.
- Filters.

### Dashboard cards

1. Total Applications.
2. Pending With Me.
3. Awaiting Correction.
4. Approved.
5. Rejected.
6. Overdue.

Use appropriate filters so organization-wide totals are not confused with the logged-in officer's assigned workload.

### Priority queue

Sort applications based on:

1. Overdue applications.
2. Applications approaching the service deadline.
3. Oldest pending applications.
4. Returned applications awaiting action.

Show:
- Reference number.
- Applicant name.
- Application stage.
- Days pending.
- Due date.
- Priority indicator.

Use the published 15-day notified service timeline as the initial configurable default. Make the actual calculation and working-day rules configurable. Clearly identify the displayed deadline as a prototype calculation, not a legal guarantee.

---

# 7. Application Management

Create the following pages:

### Applications List

Features:
- Search by applicant name.
- Search by application reference.
- Filter by status.
- Filter by village.
- Filter by taluka.
- Filter by date.
- Filter by priority.
- Pagination.

### Application Details

Create a complete application detail page with tabs or well-organized sections:

1. Overview.
2. Applicant information.
3. Family income details.
4. Supporting documents.
5. Verification checklist.
6. AI assistance.
7. Officer remarks.
8. Application history.

Show the current processing stage clearly.

Use readable typography and avoid overwhelming the officer with unnecessary information.

### Applicant information

Capture:

- Full name.
- Address.
- Village.
- Taluka.
- District.
- Income year.
- Purpose of certificate.
- Family size.
- Total annual family income.
- Family member details.
- Occupation.
- Income source.

Use synthetic demonstration records.

---

# 8. Document Management

Implement a document checklist with conditional requirements.

Document categories:

- Identity proof.
- Address proof.
- Income proof.
- Age proof.
- Self-declaration.
- Additional supporting documents.

Each document should have:

- Document type.
- File name.
- Upload date.
- Verification status.
- Verified by.
- Verification remarks.

Possible verification statuses:

- Pending.
- Verified.
- Invalid.
- Requires clarification.
- Not applicable.

Allow the officer to mark a document as not applicable with mandatory remarks.

For file uploads:

- Validate file extension and MIME type.
- Limit file size.
- Generate safe server-side filenames.
- Store files outside the public frontend directory.
- Prevent path traversal.
- Do not expose local file paths to the frontend.
- Use an authenticated download/preview endpoint.
- Use synthetic files only for the demo.

If OCR is implemented, make it optional and treat extracted values as unverified until an officer checks them.

Do not automatically decide eligibility based on document presence.

---

# 9. AI Assistance – Most Important Feature

AI should be a meaningful part of the application, not a decorative chatbot.

Create a dedicated AI service.

Recommended interface:

```python
class AIReviewService:

    async def analyze_application(
        self,
        application_id: int,
        officer_role: str,
        language: str
    ):
        pass
```

Implement:

- Gemini integration as an optional provider.
- Rules-based fallback.
- Structured JSON output.
- Error handling.
- AI review persistence.
- Stage-specific prompts.

### Clerk AI assistance

The AI should:

1. Summarize the application.
2. Identify potentially missing document categories.
3. Check whether required fields are populated.
4. Highlight possible inconsistencies.
5. Suggest initial verification points.

### Reviewer AI assistance

The AI should:

1. Summarize the previous clerk review.
2. Identify unresolved observations.
3. Compare entered information with recorded evidence.
4. Highlight inconsistencies.
5. Suggest additional checks.

### Final officer AI assistance

The AI should:

1. Summarize the complete application.
2. Summarize clerk and reviewer remarks.
3. Identify unresolved verification issues.
4. Show the available evidence.
5. Highlight any outstanding correction requests.
6. Suggest matters requiring the final officer's attention.

### AI response format

Use structured JSON:

```json
{
  "summary": "Application summary",
  "findings": [
    {
      "type": "missing_document",
      "severity": "medium",
      "message": "Income evidence requires verification",
      "evidence_reference": null,
      "recommendation": "Review the submitted income evidence"
    }
  ],
  "suggested_next_step": "Verify the income evidence",
  "limitations": [
    "Document authenticity has not been verified"
  ],
  "disclaimer": "AI assistance only. Final decision rests with the officer."
}
```

### AI safety requirements

- AI must never approve or reject.
- AI must never independently determine eligibility.
- AI must never modify an application.
- AI must not invent supporting evidence.
- AI must not claim that a document is authentic.
- AI findings must distinguish missing information from confirmed discrepancies.
- Officers must be able to ignore AI recommendations.
- AI errors must not prevent normal application processing.

For the external AI provider, send only the minimum necessary, preferably synthetic or redacted data.

Never send real Aadhaar numbers or unnecessary personal information.

### AI interface

Display:

- AI summary.
- Potential findings.
- Severity.
- Evidence reference.
- Suggested verification action.
- Generate analysis button.
- Provider indicator.
- Last analyzed time.
- Clear AI disclaimer.

Allow the officer to record whether an AI recommendation was accepted, ignored or overridden.

---

# 10. Marathi and English Localization

Implement proper internationalization.

Use a centralized translation structure:

```text
frontend/src/i18n/
    index.ts
    en.json
    mr.json
```

Do not hardcode translated labels throughout React components.

Example:

```json
{
  "dashboard": "डॅशबोर्ड",
  "applications": "अर्ज",
  "pending": "प्रलंबित",
  "approved": "मंजूर",
  "rejected": "नामंजूर",
  "returnForCorrection": "दुरुस्तीसाठी परत पाठवा",
  "applicantName": "अर्जदाराचे नाव",
  "annualIncome": "वार्षिक उत्पन्न"
}
```

English translations must provide equivalent meanings.

### Localization requirements

- Marathi must be the default language.
- Users must be able to switch languages instantly.
- Remember the language preference during navigation and refresh.
- Use a proper Devanagari font such as Noto Sans Devanagari.
- Support Marathi text in forms and search.
- Display dates and currency appropriately.
- Translate validation and API error messages.
- Translate AI responses using the requested language.

Never translate internal database status identifiers.

---

# 11. Application History and Audit Logging

Implement an append-only workflow event system.

Every action must be recorded.

Examples:

```text
Application submitted
Clerk opened application
AI review generated
Document marked verified
Application forwarded
Application returned
Correction resubmitted
Reviewer forwarded application
Final officer approved application
```

Each event must include:

- Actor.
- Role.
- Action.
- Old status.
- New status.
- Remarks.
- Timestamp.

Show events in chronological order.

History must survive application updates and backend restarts.

Do not allow normal application APIs to delete or edit audit events.

AI analysis events should also be identifiable separately from human decisions.

---

# 12. Database Implementation

Implement SQLAlchemy models for:

```text
User
Application
FamilyMember
Document
WorkflowEvent
AIReview
ApplicationAssignment
ApplicationCorrection
SystemSetting
```

Use relationships and foreign keys correctly.

Important rules:

- Store money as integer rupees or another explicitly defined exact representation, not floating-point currency.
- Use timezone-aware timestamps consistently, stored in UTC.
- Use unique application reference numbers.
- Add indexes for application status, due date, reference number and assignments.
- Enable SQLite foreign key constraints.
- Use transactions for state transitions.
- Avoid N+1 query problems when loading application histories.
- Handle SQLite concurrent-write limitations appropriately.
- Do not delete historical events when an application changes stage.

Seed at least 10 realistic synthetic applications distributed across all three stages, including overdue, returned, approved and rejected examples.

Create enough data to demonstrate the dashboard meaningfully.

---

# 13. API Implementation

Implement all APIs documented in README.

Add:

- Consistent JSON responses.
- Proper HTTP status codes.
- Pydantic validation.
- Pagination.
- Search and filters.
- Error handling.
- Authentication dependencies.
- Role authorization dependencies.

Use a consistent API error structure.

Examples:

```json
{
  "detail": "You are not authorized to approve this application."
}
```

Add Swagger documentation and meaningful endpoint descriptions.

Do not expose stack traces or secrets in production responses.

---

# 14. UI/UX Design Direction

The application must look like a modern government administration tool.

Design references:

- Clean government service dashboard.
- Modern SaaS administration interface.
- Minimal visual clutter.
- Strong information hierarchy.
- Accessible color contrast.
- Clear status indicators.
- Consistent spacing.
- Professional typography.

### Visual direction

Use:
- Deep forest green as primary brand color.
- Off-white and light grey backgrounds.
- White cards.
- Subtle borders.
- Restrained green and amber accents.
- Red only for errors or critical warnings.

Avoid:
- Excessive gradients.
- Oversized headings.
- Unnecessary animations.
- Excessive rounded cards.
- Decorative AI elements.
- Fake analytics.
- Unnecessary charts.

### Responsive behavior

The application must work on:

- Desktop.
- Laptop.
- Tablet.
- Mobile.

Field workers should be able to review an application and record remarks on a mobile device.

Use large enough buttons and touch targets.

Provide loading indicators, empty states, confirmation dialogs and error messages.

---

# 15. Testing Strategy

Create automated backend and frontend tests.

### Authentication tests

- Valid login.
- Invalid login.
- Expired token.
- Inactive user.
- Unauthorized endpoint.

### Workflow tests

- Clerk forwards to reviewer.
- Reviewer forwards to final officer.
- Final officer approves.
- Final officer rejects.
- Clerk returns application.
- Reviewer returns application.
- Final officer returns application.
- Correction resubmission.
- Repeated invalid transition.
- Closed application modification.
- Wrong officer attempting an action.

### Audit tests

- Every action creates an event.
- Old events remain unchanged.
- Correct actor and role recorded.
- Timestamps recorded correctly.

### AI tests

- Rules-based fallback works.
- Gemini unavailable does not break the workflow.
- English response.
- Marathi response.
- Structured output validation.
- AI cannot make final decisions.
- AI does not modify application records.

### Frontend tests

- Login.
- Dashboard rendering.
- Role-specific actions.
- Application search.
- Language switching.
- AI analysis display.
- Workflow updates.
- Application history.
- Responsive layout.

### End-to-end scenarios

Scenario A:

```text
Clerk login
  -> Open pending application
  -> Verify documents
  -> Generate AI review
  -> Forward

Reviewer login
  -> Open same application
  -> Review previous remarks
  -> Generate AI review
  -> Forward

Final officer login
  -> Review complete application
  -> Generate AI summary
  -> Approve
  -> Verify history
```

Scenario B:

```text
Clerk login
  -> Open application
  -> Return for correction

Clerk records applicant resubmission
  -> Verify updated information
  -> Forward

Reviewer
  -> Verify
  -> Forward

Final officer
  -> Approve
```

Scenario C:

```text
Clerk
  -> Forward

Reviewer
  -> Forward

Final officer
  -> Reject with mandatory remarks

Verify rejection history
```

---

# 16. Deployment Preparation

Prepare the project for deployment.

Frontend:
- Vercel-compatible build.
- Production API URL configuration.
- Environment-based configuration.

Backend:
- Render-compatible FastAPI application.
- Persistent disk for SQLite.
- Production CORS configuration.
- Environment-based secrets.
- Health-check endpoint.
- Production startup command.

Do not assume SQLite files on an ephemeral deployment filesystem will persist.

Document how the hiring team can access the application.

---

# 17. Development Phases

Implement the project in the following order.

## Phase 1 – Foundation

- Create project structure.
- Configure React and Vite.
- Configure FastAPI.
- Configure SQLite.
- Configure SQLAlchemy.
- Implement database initialization.
- Implement seed data.
- Add health-check endpoint.

Acceptance criteria:
Frontend and backend start independently and SQLite persists records after restart.

## Phase 2 – Authentication

- Create users.
- Seed three officer accounts.
- Implement password hashing.
- Implement JWT login.
- Implement current-user endpoint.
- Implement protected routes.
- Implement backend RBAC.

Acceptance criteria:
All three accounts can log in and unauthorized role actions are rejected.

## Phase 3 – Dashboard

- Build sidebar.
- Build navigation.
- Build summary cards.
- Build pending application queue.
- Implement priority calculation.
- Implement search and filtering.
- Implement responsive design.

Acceptance criteria:
Dashboard shows real database values and the correct officer workload.

## Phase 4 – Application Management

- Application list.
- Application details.
- Applicant information.
- Family income details.
- Document checklist.
- Document verification.
- Search and pagination.

Acceptance criteria:
An officer can open and review a complete application.

## Phase 5 – Workflow Engine

- Implement workflow transitions.
- Implement role-based actions.
- Implement forward action.
- Implement return action.
- Implement correction tracking.
- Implement resubmission.
- Implement approval.
- Implement rejection.
- Implement audit history.

Acceptance criteria:
The complete workflow works across all three officer accounts, including correction and resubmission.

## Phase 6 – AI Assistance

- Build AI service abstraction.
- Implement rules-based fallback.
- Implement optional Gemini integration.
- Build stage-specific prompts.
- Implement structured responses.
- Save AI reviews.
- Display AI findings.
- Add officer feedback.

Acceptance criteria:
AI assistance works independently of the core workflow and cannot make decisions.

## Phase 7 – Localization

- Build Marathi translation file.
- Build English translation file.
- Implement language context.
- Translate all pages.
- Translate validation errors.
- Support Marathi input and display.

Acceptance criteria:
The entire application switches between Marathi and English without refreshing.

## Phase 8 – Testing and Refinement

- Backend tests.
- Frontend tests.
- End-to-end tests.
- Security checks.
- Responsive testing.
- Error handling.
- UI refinement.

Acceptance criteria:
All critical workflow scenarios pass.

## Phase 9 – Deployment and Documentation

- Prepare production builds.
- Configure environment variables.
- Configure persistent SQLite storage.
- Deploy frontend.
- Deploy backend.
- Test public URLs.
- Verify demo credentials.
- Complete README.
- Prepare demo walkthrough.

Acceptance criteria:
A hiring evaluator can open the live application and independently test the full workflow.

---

# 18. Claude Code Execution Instructions

Follow these instructions throughout development.

1. Do not skip phases.
2. Do not generate the entire project in one response.
3. Implement one logical module at a time.
4. After every phase, run relevant tests.
5. Fix errors before proceeding.
6. Keep the README and implementation plan synchronized with actual implementation.
7. Do not create non-functional buttons.
8. Do not use hardcoded dashboard counts.
9. Do not use fake AI responses presented as Gemini responses.
10. Do not hardcode role authorization in the frontend alone.
11. Do not delete previous workflow history.
12. Do not compromise security for convenience.
13. Do not introduce unnecessary infrastructure.
14. Keep all assignment data synthetic.
15. Ensure Marathi translations are meaningful and professionally written.
16. Keep the code modular and readable.
17. Use environment variables for configuration.
18. Never claim that an unimplemented feature is complete.

After every phase, provide:

- Files created or modified.
- Functionality implemented.
- APIs implemented.
- Tests executed.
- Test results.
- Known issues.
- Next phase.

If any business rule is unclear, document the assumption before implementation rather than silently inventing government procedures.

---

# 19. Final Acceptance Checklist

Before declaring the assignment complete, verify:

- [x] Application starts locally.
- [x] SQLite database initializes automatically.
- [x] Demo data is populated.
- [x] Three officer accounts work.
- [x] Role-based dashboards work.
- [x] Application search works.
- [x] Application details work.
- [x] Document verification works.
- [x] Clerk-to-reviewer transition works.
- [x] Reviewer-to-final-officer transition works.
- [x] Return for correction works.
- [x] Resubmission works.
- [x] Approval works.
- [x] Rejection works.
- [x] Audit history is preserved.
- [ ] AI fallback works.
- [ ] Optional Gemini integration works.
- [ ] AI cannot approve or reject.
- [x] Marathi interface works.
- [x] English interface works.
- [x] Mobile interface works.
- [x] Backend tests pass.
- [x] Frontend tests pass.
- [x] No broken navigation or inert buttons.
- [x] Production build succeeds.
- [ ] Deployment works.
- [x] README is accurate.
- [x] Demo credentials are documented.

**Final objective:** Deliver a fully working, polished and demonstrable government workflow application that shows strong product thinking, practical AI integration, sound software architecture and attention to real-world field officer usability.

---

# 20. Task Checklist

Contracts are in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/schema.sql](docs/schema.sql). They take precedence where they differ from sections 1–19. Tick a task only when it is implemented and tested.

## Phase 0 – Analysis and design
- [x] Read the requirements and record ambiguities and assumptions
- [x] Finalize the schema and test its constraints in SQLite
- [x] Define the state machine, permissions, API contract and frontend architecture
- [ ] Owner reviews the assumptions (ARCHITECTURE.md section 10)

## Phase 1 – Foundation
- [x] Initialize git; add `.gitignore` covering `.env`, `.venv`, `node_modules` and `backend/data`
- [x] Backend skeleton, pinned requirements, `.env.example`, configuration
- [x] Database engine: pragmas, `BEGIN IMMEDIATE`, UTC timestamp type
- [x] Models for all ten tables
- [x] Initial Alembic migration, including triggers and partial indexes; test it against `schema.sql`
- [x] Deadline calculator (calendar and working days, IST) with tests
- [x] Seed at least 14 applications, dated relative to today, covering every status, overdue and due soon, with consistent events
- [x] `reset-demo` command
- [x] Error format, exception handlers and `/api/health`
- [x] Test that data survives a restart and seeding does not repeat

## Phase 2 – Authentication
- [x] Argon2 hashing; JWT creation and validation
- [x] Login, current user and logout, with the session cookie
- [x] Origin check and login throttling
- [x] Current-user, role and assignment dependencies
- [x] Admin endpoints for users and settings
- [x] Tests: valid, invalid, expired, inactive, unauthenticated and wrong role

## Phase 3 – Dashboard
- [x] Backend: summary, priority queue, and application list with filters and paging
- [x] Tests: counts match the database; ordering; no N+1 queries
- [x] Vite, TypeScript, Tailwind, router, query client, `/api` proxy and bundled font
- [x] i18n setup, with Marathi as default and a key-parity test
- [x] API client with error-code translation and session-expiry handling
- [x] Login page, protected routes, sidebar and mobile drawer
- [x] Shared components, including loading, empty and error states
- [x] Dashboard cards with scope labels, priority queue and quick search

## Phase 4 – Application management
- [x] Backend: detail, register and update, with change events
- [x] Backend: checklist rules, upload, download and verification
- [x] Tests: file type, signature, size, path traversal and permissions
- [x] List page with URL filters, paging and the preset queues
- [x] Detail page sections
- [x] Document checklist, preview, upload and status forms
- [x] Registration form

## Phase 5 – Workflow engine
- [x] Transition table as pure code, tested for every status, action and role combination
- [x] Transactional service: conditional update, assignment, correction and event
- [x] Endpoints: start-review, forward, return, resubmit, approve and reject
- [x] Unresolved-item acknowledgement
- [x] History endpoint and timeline
- [x] Tests: rollback on failure, stale version, double submission, closed applications and append-only history
- [x] Action bar driven by `allowed_actions`, with confirmation dialogs
- [x] Resubmission form with corrected data and documents
- [x] Reports endpoint and page; then show the sidebar link

## Phase 6 – AI assistance

Postponed at the owner's request (2026-12-23): no AI provider account yet. Nothing in the interface refers to missing AI features. The rules-based part needs no account and can be built separately.

- [ ] Provider interface, snapshot, redaction and response schema
- [ ] Rules provider for all three stages, in both languages
- [ ] Gemini provider; choose the model from current documentation
- [ ] Output checks, timeout and fallback
- [ ] Endpoints for generating, listing and feedback
- [ ] AI panel: provider, time, outdated flag, disclaimer and feedback controls
- [ ] Tests: fallback, invalid output, redaction, no record changes and no decisions

## Phase 7 – Localization
- [x] Complete both translation files, including errors and history (AI labels follow with Phase 6)
- [x] Check for hardcoded strings
- [x] Marathi input, search, dates and currency
- [ ] Marathi review by a fluent speaker

## Phase 8 – Testing and refinement
- [x] Playwright scenarios A, B and C
- [x] Playwright: reviewer return, unauthorized action and overdue handling
- [x] Mobile, tablet and desktop checks
- [x] Accessibility: contrast, keyboard, labels and focus
- [x] Security review
- [x] Full test suites and production builds pass

## Phase 9 – Deployment and documentation
- [x] Owner creates the GitHub, Vercel and Render accounts and selects a Render plan (free, without a disk)
- [x] Render configuration: free plan, `DATA_DIR`, secrets, health check and one worker
- [x] Vercel configuration: `/api` rewrite, single-page fallback and security headers
- [x] Put the real backend address in `frontend/vercel.json`
- [x] Test on the public URL: cookies, uploads, all accounts and the full workflow
- [ ] Restart the Render service, then check that the demo data is back and login works
- [x] Update README setup, structure and deployment
- [x] Demo walkthrough
- [ ] Complete the section 19 checklist
