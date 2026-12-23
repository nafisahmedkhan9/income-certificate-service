Prompt 1 – Project planning and architecture
Read README.md and IMPLEMENTATION_PLAN.md completely. Analyze the requirements, identify ambiguities, finalize the SQLite database schema, workflow state machine, role permissions, API contracts, and frontend architecture. Create a detailed task checklist. Do not implement application features yet. Report the architecture and any assumptions.

Prompt 2 – Backend foundation
Implement Phase 1 and Phase 2 from IMPLEMENTATION_PLAN.md. Build the modular FastAPI backend, SQLite database, SQLAlchemy models, migrations, seed data, authentication, JWT, and backend RBAC. Add automated tests. Run the tests and fix all errors. Do not start frontend development yet.

Prompt 3 – Frontend and dashboard
Implement Phase 3 and Phase 4 from IMPLEMENTATION_PLAN.md. Build the complete React TypeScript frontend with professional government administration UI, authentication, role-based navigation, dashboard, application list, search, filters, applicant details and document checklist. Connect everything to the actual FastAPI backend. Do not use hardcoded dashboard counts.

Prompt 4 – Workflow and AI
Implement Phase 5 and Phase 6 from IMPLEMENTATION_PLAN.md. Implement the complete transactional workflow, correction and resubmission cycle, role-based decisions, immutable audit events, AI service abstraction, optional Gemini integration, rules-based fallback and stage-specific AI assistance. Write and run backend and frontend tests. AI must never make decisions.

Prompt 5 – Marathi, English and polish
Implement Phase 7 and Phase 8 from IMPLEMENTATION_PLAN.md. Complete Marathi and English localization across every screen, form, error, status, AI response and history label. Improve mobile usability, accessibility, loading states, empty states and error handling. Run the complete test suite and production builds. Fix all issues.

Prompt 6 – Final deployment readiness
Implement Phase 9 from IMPLEMENTATION_PLAN.md. Prepare Vercel frontend and Render FastAPI backend deployment with persistent SQLite disk, secure environment variables, CORS, health checks and production configuration. Verify the production builds and all demo accounts. Update README.md with accurate setup and deployment instructions. Do not claim deployment is complete until it has actually been tested.