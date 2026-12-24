# SevaSetu AI: project notes and handoff

Read this first. It records what the owner asked for, what is done, what is left, and how to work here.
Last updated: 2026-12-24. Update the status section whenever it changes.

## What this is

A prototype for a hiring assignment: tehsil officers process Maharashtra income certificate applications, in Marathi (default) and English. Three roles handle each application in turn: Clerk, Awwal Karkun (reviewer), Nayab Tahsildar (final officer). All data is synthetic, it is not connected to Aaple Sarkar, and approval does not issue a certificate.

## What the owner asked for

`PROMPT.md` holds six prompts to be worked through in order, following `README.md` (requirements) and `IMPLEMENTATION_PLAN.md` (phases). The owner then asked to:

- Finish the whole project according to the plan, making reasonable assumptions instead of stopping to ask.
- Leave AI (Phase 6) aside at first. On 2026-12-24 the owner supplied a Groq key and asked for AI with `openai/gpt-oss-120b`; the other open points (persistent storage, Marathi review, assumptions) may be ignored.
- Save these notes, so that anyone opening the folder knows what was done and asked. The owner will come back for help with deployment.

## Status

| Phase | State |
|---|---|
| 0–5: design, backend, login, dashboard, applications, workflow | Done |
| 6: AI assistance | Built and tested locally with Groq; **not yet pushed or enabled on the live site** |
| 7: Marathi and English | Done, but a fluent speaker has not reviewed the Marathi |
| 8: testing | Done |
| 9: deployment | Done: live and tested, including a restart |

The code is on GitHub (`origin`, branch `main`). Last full test results, all passing on 2026-12-24: 245 backend, 41 frontend, 14 browser tests. The detailed checklist is section 20 of `IMPLEMENTATION_PLAN.md`.

## Deployment

The setup steps are in section 15 of `README.md`.

### Hosting decision

On 2026-12-24 the owner chose the **free** Render plan, and Vercel's free Hobby plan. `render.yaml` is set for it. Data is lost on each sleep (15 idle minutes), restart or deploy, and the demo data is recreated at startup. This does not meet the persistent storage requirement; section 15 of `README.md` says so and explains how to switch to a paid disk.

### Live site

- Frontend: https://sevasetu-income-certificate.vercel.app (Vercel, root directory `frontend`)
- Backend: https://sevasetu-api-k2rq.onrender.com (Render; `ALLOWED_ORIGINS` is the Vercel address)

Tested on 2026-12-24 on the public site: all three accounts, an upload, the full workflow, and all 13 browser tests.

After a Render restart the same day, the 16 sample applications were back and all three accounts could log in. One login returned a 502 shortly after the restart; it did not recur in 20 more logins, and the cause was not confirmed. If it returns, check the Render logs.

Login throttling works per visitor through Vercel. Known gap: someone calling the Render address directly can avoid it by sending a different `X-Forwarded-For` each time. The demo passwords are public, so this matters only for real use.

Also open:

- Marathi review by a fluent speaker: `frontend/src/i18n/mr.json`.
- The owner confirms the assumptions in section 10 of `docs/ARCHITECTURE.md`. Examples: 15 calendar days, the deadline keeps running while an application is returned, and all documents are checked again after resubmission.
- Live AI: push, add `GROQ_API_KEY` in Render under Environment, then test on the public site.
- The Groq key was shared in a chat. Suggest that the owner replaces it after the hiring review.

## Where things are

| File or folder | Content |
|---|---|
| `docs/ARCHITECTURE.md` | Workflow, permissions, API, error codes, decisions, assumptions, risks |
| `docs/schema.sql` | Database schema |
| `docs/DEMO.md` | 10-minute guided tour |
| `backend/app/` | FastAPI: `api` (routes) → `services` (rules, commits) → `repositories` (queries) |
| `backend/app/ai/`, `services/ai_reviews.py` | AI assistance: rules, Groq, output checks |
| `backend/app/services/workflow.py`, `workflow_rules.py` | The workflow |
| `frontend/src/` | React: `pages`, `features`, `components`, `api`, `i18n` |
| `frontend/e2e/` | Browser tests |

## Run and test

First-time setup is in section 12 of `README.md`. Needs Python 3.14 and Node.js 22.22+ or 24+.

```powershell
# Two terminals, each starting in the project folder. Then open http://localhost:5173
cd backend; .venv\Scripts\python -m uvicorn app.main:app --port 8000
cd frontend; npm run dev
```

Demo accounts: `clerk@sevasetu.demo`, `reviewer@sevasetu.demo`, `officer@sevasetu.demo`; password `Demo@12345`.

```powershell
# In backend
.venv\Scripts\python -m pytest -n 4
# In frontend
npm run typecheck; npm test
npm run e2e
```

Run the browser tests on their own. Alongside the other suites they overload the computer and fail with timeouts that are not real defects.

`python -m app.cli reset-demo --yes` (in `backend`) deletes ALL data and recreates the demo data.

## Rules to keep

- The backend decides everything: permissions, allowed actions, deadlines and counts. The frontend shows only what `allowed_actions` contains. Never hardcode counts.
- Every workflow action needs remarks (starting verification is the exception), the current `version`, and a history entry. History is never edited.
- Every visible text needs a key in both `en.json` and `mr.json`; tests enforce this.
- In dialogs, use `await mutateAsync(...)`, not callbacks passed to `mutate()`. Those are skipped when the dialog disappears first, which once hid the confirmation message.
- Run one backend process only: SQLite has a single writer, and login throttling is kept in memory.
- AI may only advise. It must never approve, reject or change records. `app/ai` must not import the database, repositories or workflow; see section 7 of `docs/ARCHITECTURE.md`.
- After changing AI prompts, read real answers in both languages. The mocked tests cannot show whether the model states facts correctly.
- Synthetic data only. Never commit `.env` files, databases or keys.
- Commit or push only when the owner asks.
