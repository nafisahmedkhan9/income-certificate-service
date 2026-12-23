# SevaSetu AI: project notes and handoff

Read this first. It records what the owner asked for, what is done, what is left, and how to work here.
Last updated: 2026-12-23. Update the status section whenever it changes.

## What this is

A prototype for a hiring assignment: tehsil officers process Maharashtra income certificate applications, in Marathi (default) and English. Three roles handle each application in turn: Clerk, Awwal Karkun (reviewer), Nayab Tahsildar (final officer). All data is synthetic, it is not connected to Aaple Sarkar, and approval does not issue a certificate.

## What the owner asked for

`PROMPT.md` holds six prompts to be worked through in order, following `README.md` (requirements) and `IMPLEMENTATION_PLAN.md` (phases). The owner then asked to:

- Finish the whole project according to the plan, making reasonable assumptions instead of stopping to ask.
- **Leave AI (Phase 6) aside**, because there is no AI provider account.
- Save these notes, so that anyone opening the folder knows what was done and asked. The owner will come back for help with deployment.

## Status

| Phase | State |
|---|---|
| 0–5: design, backend, login, dashboard, applications, workflow | Done |
| 6: AI assistance | Postponed by the owner; no endpoints or screens, only unused database tables |
| 7: Marathi and English | Done, but a fluent speaker has not reviewed the Marathi |
| 8: testing | Done |
| 9: deployment | Configuration and guide ready; **not deployed** |

The code is on GitHub (`origin`, branch `main`). Last full test results, all passing on 2026-12-23: 187 backend, 36 frontend, 13 browser tests. The detailed checklist is section 20 of `IMPLEMENTATION_PLAN.md`.

## Next: deployment

Follow section 15 of `README.md`. Step 1 (push to GitHub) is done.

### Resume here: free or paid Render plan

The owner asked to avoid paying, since this is a hiring assignment. Free hosting was recommended, but **the owner has not confirmed it yet and nothing has been changed**: `render.yaml` still uses the paid `starter` plan with a disk. Ask for the decision first.

- **Vercel:** the free Hobby plan is enough.
- **Render free:** sleeps after about 15 minutes without visitors, and the next visit can take about a minute. There is no persistent disk, so new applications, decisions and uploads are lost on each sleep or restart. The demo accounts and 16 sample applications are recreated at startup.
- **Render paid:** always on, and data is kept.

If the owner chooses free: in `render.yaml` set `plan: free`, remove the `disk` block and set `DATA_DIR` to a writable folder inside the service. Update section 15 of `README.md`, which currently says a paid plan is needed, and state openly that the persistent storage asked for in `README.md` and `PROMPT.md` is not met on the free plan, with instructions for switching to a disk. Check Render's current free plan limits first. Step 5 below then becomes: after a restart, the demo data is back and login works.

### Steps

1. The owner creates Render and Vercel accounts, signing up with GitHub.
2. Deploy the backend from `render.yaml` and check `/api/health`.
3. Put the real backend address in `frontend/vercel.json` (currently `REPLACE-WITH-YOUR-BACKEND`), then deploy `frontend` to Vercel.
4. Set `ALLOWED_ORIGINS` in Render to the exact Vercel address. If it is wrong, every login fails with `ORIGIN_NOT_ALLOWED`.
5. Test the public site: all three accounts, an upload, the full workflow, and that data survives a Render restart.

Do not call deployment complete until step 5 has passed. Also check that login throttling sees each visitor's own address behind the Vercel and Render proxies; this has not been tested.

Also open:

- Marathi review by a fluent speaker: `frontend/src/i18n/mr.json`.
- The owner confirms the assumptions in section 10 of `docs/ARCHITECTURE.md`. Examples: 15 calendar days, the deadline keeps running while an application is returned, and all documents are checked again after resubmission.
- AI, when wanted. The rules-based part needs no account; only Gemini does.

## Where things are

| File or folder | Content |
|---|---|
| `docs/ARCHITECTURE.md` | Workflow, permissions, API, error codes, decisions, assumptions, risks |
| `docs/schema.sql` | Database schema |
| `docs/DEMO.md` | 10-minute guided tour |
| `backend/app/` | FastAPI: `api` (routes) → `services` (rules, commits) → `repositories` (queries) |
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
- AI, if added, may only advise. It must never approve, reject or change records.
- Synthetic data only. Never commit `.env` files, databases or keys.
- Commit or push only when the owner asks.
