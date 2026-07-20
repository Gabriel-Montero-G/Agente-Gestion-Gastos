# AGENTS.md

## Purpose

This file defines durable working agreements for AI coding agents in the Personal Expense Agent repository. Keep changes small, reviewable, traceable, and consistent with the approved product specification and technical design.

## Instruction Priority

Follow instructions in this order:

1. System and developer instructions.
2. The user's current request.
3. This `AGENTS.md` and any more specific nested `AGENTS.md` or `AGENTS.override.md`.
4. The approved product specification.
5. The approved technical design.
6. Existing code and test conventions.

If two sources conflict in a way that affects scope, privacy, security, financial calculations, data contracts, or architecture, stop before making a non-trivial change. Report the conflict and request a decision. Do not silently choose one interpretation.

## Sources Of Truth

Read these documents before planning or implementing non-trivial work:

- Product specification: `docs/specs/2026-07-14-personal-expense-agent-spec.md`
- Technical design: `docs/design/2026-07-14-personal-expense-agent-technical-design.md`

The specification owns product behavior, scope, EARS requirements, acceptance criteria, and non-functional requirements. The technical design owns architecture, physical data model, interfaces, algorithms, stack, security controls, and implementation phases.

When behavior changes, update the specification first or in the same change. When architecture or a technical contract changes, update the technical design first or in the same change.

## Required Workflow

For every feature, bug fix, or refactor with meaningful behavioral impact:

1. Read the relevant specification requirements and acceptance criteria.
2. Read the corresponding technical design sections.
3. Inspect the affected source files, tests, fixtures, configuration, and recent relevant changes.
4. Identify scope, out-of-scope items, risks, dependencies, and assumptions.
5. Resolve blocking contradictions before implementation.
6. Create or update an implementation plan with requirement IDs.
7. Implement the smallest coherent change.
8. Add or update focused tests.
9. Run the relevant verification commands with fresh output.
10. Report what changed, which requirements were satisfied, what was verified, and what remains.

For a very small documentation or formatting change, the plan may be one or two sentences, but still check for conflicts with the specification and design.

## Planning Rules

A plan must include:

- Confirmed scope and explicit exclusions.
- Requirement IDs such as `FR-006`, `NFR-007`, or `TA-03`.
- Files or modules expected to change.
- Data, migration, configuration, and external API impacts.
- Risks and mitigations.
- Tests and commands that will prove completion.

Do not begin implementation when:

- The requested behavior changes approved product scope.
- The specification and design disagree.
- A financial rule, API contract, data migration, or privacy boundary is ambiguous.
- The change could expose financial data or credentials.
- The change would enable payments, transfers, cancellations, or another irreversible external action.

In these cases, update the relevant document and obtain confirmation first.

## Product Scope Guardrails

The MVP is a personal, local, single-user application. Preserve these boundaries unless the specification is explicitly revised:

- Local web application for Windows, macOS, and Linux.
- CSV and XLSX imports initiated by the user.
- Local SQLite persistence with only the latest pre-import backup retained.
- No bank synchronization or banking APIs.
- No cloud database, multi-user support, or application-managed authentication.
- No local LLMs; all models are accessed through configured APIs.
- No persistent chat history.
- No payment, transfer, cancellation, provider communication, or automated financial execution.
- No installment or refund workflow in the MVP.
- No external telemetry in the MVP.

Never present analysis as personalized investment, credit, tax, or regulated financial advice.

## Architecture Invariants

Preserve the boundaries defined in the technical design:

- React handles presentation and session UI state.
- FastAPI exposes the local API and serves the built SPA.
- Application services orchestrate use cases and transactions.
- Domain modules contain deterministic financial rules and do not depend on HTTP, SQLite, file readers, React, or LLM providers.
- Repositories and adapters isolate persistence, files, and external APIs.
- The browser never calls an LLM provider directly.
- The LLM gateway never reads ORM entities or the database directly.
- OpenAI and compatible providers implement the same internal `LLMProvider` contract.
- Financial results must remain identical when the LLM is unavailable or the provider changes.

Keep business logic out of API routes and UI components. Add abstractions only when they enforce an established boundary or remove meaningful complexity.

## Financial Logic

Financial calculations must be deterministic, explainable, and covered by focused tests.

- Store CLP amounts as positive integers; use `direction` for income or expense.
- Never use binary floating point for money.
- Preserve the exact duplicate fingerprint contract from the technical design.
- Never auto-confirm possible duplicates, transfers, or subscriptions.
- Exclude confirmed transfers and duplicates from budget calculations.
- Keep income visible without offsetting expense-budget consumption.
- Preserve classification precedence and confidence thresholds.
- Preserve subscription cadence windows, 10% amount tolerance, 90-day review, and the combined 5% plus CLP 500 increase rule.
- Separate recurring potential savings from one-time potential savings.
- Never label potential savings as realized savings.

If a rule must change, update its specification requirement, design algorithm, fixtures, and tests together.

## Privacy And Security

Financial data is sensitive. Apply privacy by construction:

- Raw bank files, original descriptions, account names, merchant names, API keys, prompts, and full provider responses must not appear in external requests or logs.
- Raw bank files remain local and are deleted after import staging or commit as defined by the design.
- Build LLM payloads from allowlisted, calculated DTOs only.
- Run anonymization and privacy guards before every external LLM request.
- The LLM must not receive tools, repository access, SQL access, filesystem access, or executable function calls.
- API keys belong only in backend environment variables. Never commit, persist, return, or log them.
- Keep `.env`, SQLite files, backups, staging, generated exports, and logs out of Git.
- Bind production-local services only to `127.0.0.1` and preserve Host, Origin, and cross-site request checks.
- Sanitize rendered LLM Markdown and disable raw HTML.
- Validate file type, content, size, row count, paths, and spreadsheet behavior before processing.
- Do not execute formulas, macros, external links, or user-controlled paths.

Add negative privacy tests whenever an integration payload, log field, error response, or upload parser changes.

## LLM Integration

- Use the official OpenAI Python SDK for the OpenAI adapter.
- Use the Responses API and Structured Outputs when supported.
- Keep the model configurable; do not spread model names through business logic.
- Keep a separate adapter for compatible `/chat/completions` APIs.
- Validate provider output against internal Pydantic schemas.
- Treat LLM output as untrusted and non-authoritative.
- A suggested action from an LLM is display-only until the user explicitly confirms creation of a local action item.
- Use bounded timeouts and retries only for idempotent transient failures.
- Respect `Retry-After`; do not retry authentication, validation, or exhausted-quota errors.
- Provider failure must degrade only assistant features, never import, classification, budget, dashboard, or local data.

For current OpenAI models, SDK behavior, API contracts, or security guidance, verify against official OpenAI documentation before changing code or documentation.

## Implementation Conventions

### Python Backend

- Target Python 3.13 and keep dependencies locked with `uv.lock`.
- Use type hints, Pydantic models, dataclasses, protocols, or explicit schemas where they reduce ambiguity.
- Keep domain functions pure where practical.
- Use SQLAlchemy 2 repositories and Alembic migrations; do not issue ad hoc schema changes at runtime.
- Enable SQLite foreign keys, WAL, and the configured busy timeout.
- Use the SQLite backup API before an import commit; never copy only the live database file while WAL is active.
- Use structured application errors with stable codes.

### React Frontend

- Target React 19.2 with TypeScript and Vite; keep dependencies locked with `package-lock.json`.
- Use TanStack Query for server state and React Hook Form plus Zod for forms.
- Keep calculated financial values in backend DTOs; the UI formats and visualizes them.
- Implement loading, empty, error, stale-data, and partial-failure states.
- Do not communicate confidence, warnings, or status using color alone.
- Preserve keyboard navigation and accessible labels in primary workflows.
- Use the project's established Radix/shadcn and Lucide patterns rather than introducing a parallel component system.

### Dependencies

- Prefer the existing stack and standard library.
- Ask before adding a new production dependency.
- Record the purpose and security implications of every external dependency.
- Do not replace a selected library or framework without updating the technical design.

## Data And Migrations

- Treat migrations as append-only after they have been shared or applied to real data.
- Test upgrades from an empty database and from the latest prior schema.
- Make import commits atomic and roll back completely on failure.
- Preserve row-level import traceability and classification provenance.
- Use optimistic concurrency with `expected_version` for mutable API resources.
- Never hide data corrections in destructive cleanup scripts.

Any destructive migration, bulk deletion, restore, or irreversible transformation requires an explicit backup strategy and user approval.

## Testing Strategy

Use risk-based tests and preserve the technical design's coverage targets:

- Unit tests for money, normalization, classification, duplicates, transfers, budgets, subscriptions, variations, and anonymization.
- Property tests for invariants and idempotency.
- SQLite integration tests for repositories, migrations, backup, rollback, and imports.
- Contract tests for OpenAI Responses and compatible provider adapters using mocks.
- Frontend tests for forms, states, accessibility, and API error handling.
- Playwright tests for onboarding, import, review, dashboard, subscriptions, LLM failure, and privacy.
- Performance tests for 50,000 imported rows and 250,000 stored movements.

Run the smallest relevant test first while iterating, then run the complete applicable gates before completion:

```powershell
uv run ruff check backend
uv run mypy backend/src
uv run pytest backend/tests --cov=expense_agent --cov-fail-under=85
npm --prefix frontend run lint
npm --prefix frontend run test -- --run
npm --prefix frontend run build
npx playwright test
```

The backend coverage floor is 85%. Domain modules and `infrastructure/llm/anonymizer.py` require 95% branch coverage.

Never claim that tests, lint, types, builds, migrations, or performance targets pass without fresh command output. If a check cannot run, state the exact reason and the best available verification performed.

## Traceability

Maintain this chain for every meaningful change:

```text
Requirement ID -> technical design section -> implementation task -> code module -> test or manual verification
```

Reference requirement IDs in plans, test names or docstrings when useful, and change summaries. Do not add noisy requirement comments to self-explanatory code.

## Documentation

Update documentation when:

- Product behavior or scope changes.
- An API, schema, algorithm, threshold, or architecture boundary changes.
- Setup commands, environment variables, supported file formats, or providers change.
- Security, privacy, backup, or recovery behavior changes.
- A new operational limitation or user-visible failure mode is introduced.

Keep the specification focused on what the product must do. Keep implementation choices in the technical design.

## Git And Change Safety

- Inspect the working tree before editing and before reporting completion.
- Do not overwrite, revert, stage, or commit unrelated user changes.
- Never use destructive Git commands unless the user explicitly requests them.
- Keep commits focused and reference relevant requirement IDs when appropriate.
- Do not commit generated data, credentials, local databases, uploads, backups, logs, or provider payloads.
- Do not create commits, branches, pushes, or pull requests unless requested.

## Definition Of Done

A change is complete only when:

- It satisfies the approved requirement and technical design.
- Scope and privacy guardrails remain intact.
- Tests cover the normal path, relevant error paths, and regressions.
- Applicable lint, type, test, build, migration, E2E, and performance checks have fresh successful evidence.
- Documentation and traceability are current.
- No secrets, raw financial data, debug payloads, placeholders, or unrelated changes are included.

The final report should state:

- What changed.
- Which requirements were addressed.
- Which commands were run and their result.
- Any remaining risks, assumptions, or unverified checks.

## Official Codex Guidance

Codex loads repository-level `AGENTS.md` before work and combines it with more specific nested guidance. Place future subsystem-specific instructions near the relevant code only when they genuinely differ from this repository-level policy.

Reference: <https://learn.chatgpt.com/docs/agent-configuration/agents-md>
