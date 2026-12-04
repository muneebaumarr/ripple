# Working on Ripple

1. Check Git status and preserve existing work. Application development belongs on `feature/app`. The database teammate owns Supabase Auth, migrations and database security on `feature/database`. Agree the shared contract before writing a Supabase adapter.
2. Work on the approved phase in [the implementation plan](docs/implementation-plan.md). Run its checks and report the outcome before moving on. Wait for approval before starting Phase 01. Obtain approval before pushing or merging.
3. Read [architecture](docs/architecture.md) when changing module boundaries, permissions or workflow rules. Read [API contracts](docs/api-contract.md) when changing HTTP behavior and [the database draft](docs/database-contract-draft.md) when working on persistence.
4. Read [the PRD](docs/PRD.md) when changing scope or acceptance criteria. Follow [the design system](docs/design-system.md) for UI and copy.

Use typed inputs and outputs, validate at the API boundary, and enforce role and resource scope in the backend. Use synthetic demo data and environment variables for secrets. Keep hospital staff responsible for clinical decisions and agent outreach approval. Cover critical behavior with automated tests.
