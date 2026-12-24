# SevaSetu AI: Architecture and Contracts

Status: design finalized 2026-12-23. Everything here is implemented. AI assistance was added on 2026-12-24 with Groq instead of Gemini.
Where this document differs from README.md or IMPLEMENTATION_PLAN.md, this document wins; section 9 lists each difference.
Reference schema: [schema.sql](schema.sql).

## 1. System overview

```text
Browser -- same-origin /api --> Vite proxy (dev) or Vercel rewrite (prod) --> FastAPI, single worker
routers -> services -> repositories -> SQLAlchemy -> SQLite (WAL)
              |-> workflow engine (pure transition table + transactional service)
              |-> AI service -> rules, extended by Groq (optional)
              |-> file storage (DATA_DIR/uploads)
```

| Concern | Decision |
|---|---|
| Backend | FastAPI with synchronous endpoints and SQLAlchemy 2 sessions; Pydantic v2; Alembic |
| Auth | PyJWT; Argon2 password hashes (Passlib is no longer maintained) |
| Data location | `DATA_DIR` (default `backend/data/`) holds `sevasetu.db` and `uploads/`, so one persistent disk covers both |
| Startup | Run Alembic migrations, then seed if there are no users and `SEED_DEMO_DATA=true` |
| SQLite | Foreign keys on, WAL, 5 s busy timeout, `BEGIN IMMEDIATE` for writes, one process |
| Time | Stored in UTC; displayed and deadline-calculated in Asia/Kolkata |
| Frontend | React, TypeScript, Vite, React Router, TanStack Query, i18next, Tailwind CSS, Lucide |
| Tests | pytest; Vitest, Testing Library and MSW; Playwright for end-to-end |

Routers contain no business rules. Services own transactions. Repositories never commit.

## 2. Data model

Ten tables: the nine in the README plus `ai_finding_feedback`.

| Table | Notes |
|---|---|
| `users` | One role each. Seeded with the three demo accounts |
| `applications` | `version` provides optimistic locking; `decided_at` is set only for approved/rejected |
| `family_members` | Includes the applicant as `self` |
| `documents` | A row without a file is an empty checklist slot. Replaced files stay, with `is_current=0` |
| `application_assignments` | At most one active row per application (partial unique index) |
| `application_corrections` | At most one open correction per application; records the stage it was returned from |
| `workflow_events` | Append-only, enforced by database triggers. Snapshots actor name and role |
| `ai_reviews` | Stores provider, fallback reason and the application version analyzed |
| `ai_finding_feedback` | One accepted/ignored/overridden decision per finding |
| `system_settings` | JSON values under an allowlist of keys |

Additions to the README columns:

- `applications`: `purpose_details`, `applicant_is_minor`, `payment_reference`, `version`, `decided_at`
- `documents`: `category`, `stored_name`, `mime_type`, `size_bytes`, `is_current`, `uploaded_by`
- `workflow_events`: `category`, `actor_name`, `actor_role`, `correction_id`, `details_json`
- `application_corrections`: `returned_from`, `resubmission_remarks`

`applications.priority` is not stored, because a stored value becomes wrong as time passes. It is computed on read.

### Settings

| Key | Default | Meaning |
|---|---|---|
| `service_days` | 15 | Days allowed |
| `day_type` | `calendar` | `calendar` or `working` |
| `weekly_offs` | Saturday, Sunday | Used for working days only |
| `holidays` | empty | Dates, used for working days only |
| `due_soon_days` | 3 | Threshold for approaching the deadline |
| `deadline_on_resubmission` | `keep` | `keep` or `restart` |
| `designated_authority` | Nayab Tahsildar / नायब तहसीलदार | Display label for the final authority |
| `document_checklist` | see section 5 | Categories, document types and conditions |

`due_at` is the end of the due day in IST. It is stored at submission, so changing a setting does not move existing deadlines.

## 3. Workflow state machine

```text
submitted --start_review--> clerk_review --forward--> reviewer_review --forward--> final_review --approve--> approved
                               ^   |                        |                         |-------reject---> rejected
                               |   +---------return---------+---------return----------+
                               |                            v
                               +--(resubmitted)--resubmit-- returned
```

| Action | From | To | Role | Assigned to afterwards | Requires |
|---|---|---|---|---|---|
| start_review | submitted | clerk_review | clerk | same clerk | nothing further |
| forward | clerk_review | reviewer_review | clerk | a reviewer | remarks |
| forward | reviewer_review | final_review | reviewer | an officer | remarks |
| return | clerk_review, reviewer_review, final_review | returned | clerk, reviewer, officer respectively | clerk who last handled it | reason |
| resubmit | returned | clerk_review | clerk | same clerk | remarks |
| approve | final_review | approved | officer | nobody | remarks |
| reject | final_review | rejected | officer | nobody | reason |

Every pair not listed is invalid. `approved` and `rejected` are terminal.

Rules:

1. **Order of checks:** authenticated (401), request and remarks valid (422), role permitted for the action (403), state permits it (409), role matches the state and the user is the active assignee (403), version matches (409), unresolved items acknowledged (409).
2. **One transaction** covers the status update, assignment change, correction record and event. It takes SQLite's write lock before reading, then checks status and version, so a double click or a second tab cannot act twice. Record and document changes also raise the version.
3. **`resubmitted` is transitional.** Resubmitting writes two events in one transaction, `returned -> resubmitted` and `resubmitted -> clerk_review`. An application never rests in `resubmitted`.
4. **Fresh verification.** Resubmission resets all current documents to `pending`. Earlier verdicts remain in the event history.
5. **Unresolved documents warn, they do not block.** Forward and approve return `UNRESOLVED_ITEMS` listing the items until the officer sends `acknowledge_unresolved: true`. The acknowledged items are stored in the event.
6. **Remarks** are at least 10 characters after trimming.
7. **Assignment** goes to the active user of the target role with the fewest active assignments, lowest id on a tie. If there is none, the action fails with `NO_OFFICER_AVAILABLE`.
8. **Opening an application is a GET and changes nothing.** "Clerk opened application" is the explicit start_review action.

Event actions: `submit`, `start_review`, `forward`, `return`, `resubmit`, `accept_resubmission`, `approve`, `reject`, `application_updated`, `document_uploaded`, `document_status_changed`, `ai_review_generated`, `ai_feedback_recorded`. Non-workflow events keep from and to status equal. Update events store old and new values in `details_json`.

### Deadlines and priority

- Open means not approved or rejected. **Overdue:** open and past `due_at`. **Due soon:** open and within `due_soon_days`. Otherwise **normal**.
- The deadline keeps running while an application is returned, unless `deadline_on_resubmission` is `restart`.
- Priority queue order: overdue, due soon, other pending (oldest submission first), then returned. Returned items come last even when overdue, because the officer is waiting on the applicant, but still show the overdue marker.
- The UI labels deadlines as a prototype calculation, not a legal guarantee.

## 4. Permissions

| Capability | Clerk | Reviewer | Officer |
|---|---|---|---|
| Read any application, documents, history, AI reviews | Yes | Yes | Yes |
| Dashboard and reports | Yes | Yes | Yes |
| Register an application | Yes | No | No |
| Edit application data | Assigned, in clerk_review | No | No |
| Upload documents | Assigned, in clerk_review or returned | No | No |
| Set document status | Assigned, in clerk_review | Assigned, in reviewer_review | No |
| Workflow actions | See section 3 | See section 3 | See section 3 |
| Generate AI review | Assigned, in clerk_review | Assigned, in reviewer_review | Assigned, in final_review |
| Record AI feedback | Own reviews | Own reviews | Own reviews |
| Read users and settings, change settings | No | No | Yes |

Application responses include server-computed `allowed_actions`. The frontend renders buttons from that list, and the backend checks again on every call.

## 5. Document checklist

| Category | Required when |
|---|---|
| identity_proof, address_proof, income_proof, self_declaration | Always; any one accepted type |
| age_proof | `applicant_is_minor` |
| additional (medical certificate) | `purpose = medical` |

Income proof types are suggested by applicant category: Form 16 or salary certificate for salaried, pension certificate for pensioners, Talathi report with 7/12 and 8A for landowners, ITR or Circle Officer report for others. They are suggestions, and no specific type is mandatory.

Registration creates an empty slot for each required category. An upload fills the empty slot, or adds a row. An officer can mark any slot or document not applicable, with remarks. A category is *missing* if it has neither a file nor a not-applicable mark, and *unresolved* unless a current document is verified or not applicable. Missing documents never cause automatic rejection.

Uploads: PDF, JPEG or PNG, up to 4 MB, checked by extension, MIME type and file signature. Request bodies over the limit are cut off while they arrive. Files get random server names and are served only through an authenticated endpoint with `nosniff`. API responses never include paths.

## 6. API contract

Base path `/api`. JSON uses snake_case; timestamps are ISO-8601 UTC. Lists return `{items, total, page, page_size}`, with page size 20 by default and 100 at most.

Errors have a consistent shape. The frontend translates by `code`; `detail` is an English fallback.

```json
{"detail": "Not allowed from the current status.", "code": "INVALID_TRANSITION", "errors": []}
```

Codes: `INVALID_CREDENTIALS`, `NOT_AUTHENTICATED`, `TOO_MANY_ATTEMPTS`, `ORIGIN_NOT_ALLOWED`, `ROLE_NOT_PERMITTED`, `NOT_ASSIGNED`, `NOT_FOUND`, `INVALID_TRANSITION`, `STALE_VERSION`, `UNRESOLVED_ITEMS`, `NO_OFFICER_AVAILABLE`, `VALIDATION_ERROR`, `FILE_TYPE_NOT_ALLOWED`, `FILE_TOO_LARGE`, `DOCUMENT_REPLACED`, `METHOD_NOT_ALLOWED`, `DATABASE_UNAVAILABLE`, `INTERNAL_ERROR`.

| Method and path | Request | Response |
|---|---|---|
| POST `/auth/login` | `email, password` | User; sets the session cookie |
| GET `/auth/me` | | User |
| POST `/auth/logout` | | 204; clears the cookie |
| GET `/dashboard/summary` | | `office: {total, awaiting_correction, approved, rejected, overdue, due_soon}`, `mine: {pending, overdue, due_soon}` |
| GET `/dashboard/priority-applications` | `limit` | My queue in priority order |
| GET `/applications` | `q, status[], stage, taluka, village, priority, submitted_from/to, due_from/to, scope=all\|mine, sort, page, page_size` | Page of summaries |
| GET `/applications/filter-options` | | Talukas and villages in use |
| POST `/applications` | Applicant fields, `family_members[]` | 201, detail |
| GET `/applications/{id}` | | Detail with family, checklist, open correction, `allowed_actions`, `version` |
| PUT `/applications/{id}` | Editable fields, `version` | Detail |
| GET `/applications/{id}/history` | `category` | Events, oldest first |
| POST `/applications/{id}/start-review` | `version` | Detail |
| POST `/applications/{id}/forward` | `remarks, version, acknowledge_unresolved` | Detail |
| POST `/applications/{id}/return` | `reason, version` | Detail |
| POST `/applications/{id}/resubmit` | `remarks, version, changes?` | Detail |
| POST `/applications/{id}/approve` | `remarks, version, acknowledge_unresolved` | Detail |
| POST `/applications/{id}/reject` | `reason, version` | Detail |
| GET `/applications/{id}/documents` | `include_replaced` | Documents grouped by category |
| POST `/applications/{id}/documents` | Multipart: `file, category, document_type, replaces_document_id?` | 201, document |
| PUT `/documents/{id}/verify` | `status, remarks` | Document |
| GET `/documents/{id}/file` | | File stream |
| POST `/applications/{id}/ai-assist` | `language` | AI review |
| GET `/applications/{id}/ai-reviews` | | Reviews with feedback |
| PUT `/ai-reviews/{id}/findings/{finding_id}/feedback` | `decision, remarks` | Feedback |
| GET `/reports/metrics` | `from, to` | README section 10 metrics, each with its sample size |
| GET `/admin/users` | | Users, without password hashes |
| GET, PUT `/admin/settings` | Allowlisted keys | Settings |
| GET `/health` | | Service and database status |

`stage` groups statuses (clerk = submitted and clerk_review). PUT feedback creates or replaces the single decision per finding, and each change is recorded as an event.

### Session

The JWT is in an HttpOnly, SameSite=Lax cookie (Secure in production), valid for 60 minutes. The frontend always calls its own origin, and Vite or Vercel forwards `/api` to the backend. This avoids third-party cookies, which browsers may block when Vercel and Render are on different domains. State-changing requests also need an `Origin` on the allowlist. User status is re-read on every request, so deactivation is immediate. Logout clears the cookie, but a copied token stays valid until it expires. Failed logins are throttled in memory.

## 7. AI assistance

`app/ai` has no access to the database or the workflow. `app/services/ai_reviews.py` connects it to the application.

| Module | Purpose |
|---|---|
| `snapshot.py` | Immutable, redacted copy of an application |
| `rules.py` | Rule-based review, always produced |
| `prompts.py` | Instructions by stage and language, and the response schema |
| `groq.py` | Calls Groq and adds its answer to the rule-based review |
| `checks.py` | Refuses unusable or unsafe answers |
| `texts.py`, `labels.py` | Wording in both languages; `labels.py` matches the interface |

- **Flow:** load a snapshot, release the database, call the provider, validate, then save the review and its event. No write lock is held during the network call. If the application has left the officer's stage meanwhile, nothing is saved.
- **No decision power:** AI code receives a snapshot, with no database session or workflow service. The stored review has no field for a decision.
- **Redaction:** Groq receives incomes, categories, relationships, occupations, document types and statuses, and scrubbed remarks. Address and reference number are omitted. In free text, recorded names and places, email addresses and numbers of 8 or more digits are masked. Other spellings or scripts of a name are not recognized.
- **Rules first:** rule-based findings always stay. The model adds a summary, a next step, draft remarks and up to 3 findings. Its findings about a document that is missing or not yet checked are dropped, because the rules describe those states exactly.
- **Fallback:** a missing key, timeout (15 s), usage limit, provider error, or refused answer leaves the rule-based review. The reason is stored and shown.
- **Output checks:** the response must match the schema; evidence references must exist; amounts of 1,000 or more must be in the record; the language must be right; words for approval, rejection, eligibility or authenticity are refused. The word check is deliberately blunt and also refuses some harmless sentences.
- **Response:** `summary`, `findings[]`, `suggested_next_step`, `draft_remarks`, `limitations[]`, `disclaimer`. Each finding has `id`, `source` (rules, ai), `type`, `severity` (low, medium, high), `message`, `evidence_reference`, `recommendation`.
- **Finding types:** `missing_information`, `missing_document`, `possible_inconsistency`, `unresolved_observation`, `verification_point`. The first two describe absence; `possible_inconsistency` always needs officer confirmation.
- **Rules checks:** required categories, documents marked invalid, needing clarification or not checked, family income sum against declared income, zero income, family member count against family size, incomes without a source, missing purpose details, the latest correction reason, and the deadline.
- **Language:** each review is stored in the language requested. The UI shows the latest review in the current language, or offers to generate one, and flags reviews made before the application last changed.
- **Reuse:** asking again about an unchanged application returns the saved review, unless it was a fallback.
- **Draft remarks** can be inserted when forwarding or returning, never when approving or rejecting.
- **Precision metric:** accepted / (accepted + overridden), for the model's findings only. Ignored findings are reported separately.
- **Settings:** `GROQ_API_KEY`, `GROQ_BASE_URL`, `CHAT_MODEL`. The key is never logged or returned.

## 8. Frontend

```text
src/
  api/         client (cookies, error codes), one module per resource, query keys
  components/  Button, Field, StatusBadge, PriorityBadge, DataTable, ConfirmDialog, EmptyState, ErrorState
  context/     AuthContext, ToastContext
  features/    ai, applications, documents, workflow, history
  i18n/        index.ts, en.json, mr.json
  layouts/     AppLayout (sidebar; drawer on mobile), AuthLayout
  pages/  hooks/  types/  utils/
```

| Route | Page |
|---|---|
| `/login` | Login |
| `/` | Dashboard |
| `/applications` | All applications |
| `/queue/pending`, `/queue/returned`, `/queue/completed` | The same list with preset filters |
| `/applications/new` | Register (clerk only) |
| `/applications/:id` | Detail tabs: overview, applicant and family, documents, AI assistance, remarks, history |
| `/applications/:id/edit`, `/applications/:id/resubmit` | Correct data; record a resubmission |
| `/reports` | Metrics |

- TanStack Query holds server state; filters live in the URL; only authentication uses context. A workflow action invalidates the application, lists and dashboard.
- Marathi is the default. The choice is kept in localStorage. A test requires `en.json` and `mr.json` to have identical keys.
- Dates and rupees use `Intl` with `mr-IN` or `en-IN`. Noto Sans Devanagari is bundled, not loaded from a third party.
- On mobile, tables become cards, detail sections stack, and the action bar stays at the bottom with touch targets of at least 44 px.
- Dashboard cards carry a scope label: "My work" or "Whole office".
- On session expiry, unsent remarks are kept in sessionStorage and the user returns to the same page after login.

## 9. Ambiguities resolved

| # | Gap or conflict | Resolution |
|---|---|---|
| 1 | `resubmitted` is a state in the plan, but the README goes straight to clerk review | Transitional; recorded in events only |
| 2 | Nothing defines how `submitted` becomes `clerk_review` | Added `start-review` |
| 3 | Permissions say "view assigned applications", but the dashboard needs office totals | All three officers read everything; only the assignee acts |
| 4 | Admin endpoints exist, but no admin role | Restricted to the final officer; API only, no settings page |
| 5 | README has nine tables, but AI decisions must be recorded | Added `ai_finding_feedback` |
| 6 | README stores `priority` | Computed on read |
| 7 | README events lack the actor name, role and correction it requires elsewhere | Columns added |
| 8 | Reports is in the sidebar with no specification or API | Metrics from README section 10; link hidden until built |
| 9 | Unclear whether the final officer verifies documents | No; the officer uses remarks, return or reject |
| 10 | Unclear whether unverified documents block forwarding | Warn and require acknowledgement |
| 11 | Unclear whether the deadline pauses while returned | Keeps running; configurable |
| 12 | "Meaningful remarks for all actions" | Applies to all decisions; `start_review` is exempt |
| 13 | README puts uploads in `backend/uploads` | Moved under `DATA_DIR`, to share the persistent disk |
| 14 | README project root is `sevasetu-ai/` | The current folder is the root |
| 15 | Marathi product name varies (सेतू सेवा) | "SevaSetu AI / सेवासेतू AI" |
| 16 | Localization is Phase 7, but strings may not be hardcoded | i18n is set up in Phase 3; Phase 7 completes and reviews it |
| 17 | The plan suggests an async AI interface | Synchronous, matching the database layer; FastAPI runs it in a thread |
| 18 | The plan names Gemini | Groq, chosen by the owner. The model extends the rule-based review instead of replacing it |

## 10. Assumptions to confirm

- **Three-stage chain:** district listings support a 15-day limit and a Nayab Tahsildar as designated officer in some districts, with the Tahsildar in others. The Clerk to Awwal Karkun to Nayab Tahsildar chain comes from the README and was not confirmed from an official source.
- **Document checklist:** taken from the README, not verified against the current Aaple Sarkar list.
- **Calendar days** are assumed for the 15-day period.
- **One income year** per application, as in the README.
- **One office:** there is no jurisdiction filtering by taluka.
- **Names** are stored as entered. Searching in Latin script will not find a Marathi name.
- **Marathi text** should be reviewed by a fluent speaker familiar with revenue office terms.

## 11. Risks

| Risk | Mitigation |
|---|---|
| Render's free tier has no persistent disk, so SQLite data is lost on restart | Accepted by the owner for the demo; demo data is recreated at startup. README section 15 explains how to switch to a paid instance with a disk |
| Evaluators share accounts and use up demo applications; seeded deadlines age | `reset-demo` command that rebuilds data with dates relative to today |
| The Vercel rewrite may limit uploads or cookies | 4 MB limit; test the deployed proxy in Phase 9 |
| Local Python is 3.14, but the stated minimum is 3.11 | Pin dependencies; use the same Python version on Render as in testing |
| An AI provider may keep requests | Synthetic data plus redaction. Groq's retention terms were not reviewed; do so before any real use |
| The AI model misreads a record | Rule-based findings always shown; output checks; every point labelled and rated by officers |

Sources: [Latur RTS list](https://latur.gov.in/right-to-service-act/), [Jalgaon RTS list](https://jalgaon.gov.in/?p=29610), [Render free tier](https://render.com/docs/free), [Render disks](https://render.com/docs/disks). These were read as search summaries, not in full.
