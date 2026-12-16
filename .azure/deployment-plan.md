# Aether Deployment Plan

**Status:** Draft — not approved for deployment<br>
**Updated:** 2026-12-10<br>
**Scope:** Existing Aether preview domain and Azure environment; no new resources or charges are authorized by this draft.

## Current Position

Local development is operational. The API uses PostgreSQL, Azurite, and a queue-triggered Functions worker. English chat uses local Ollama. Preview requests require human approval, run static checks in an isolated Docker sandbox, then serve a signed per-job `*.localhost` URL for one hour. Repair compile, test, and build diagnostics run in network-disabled containers; mutations remain blocked.

The declared public preview domain is `preview.aetherengineapi.com.co`. The refreshed readiness snapshot marks the deployment `STAGING_BLOCKED`: the custom hostname redirects unauthenticated requests to Cloudflare Access, but the externally reachable Azure Container App origin bypasses that edge gate. Its workspace API still requires an Aether session. The deployed API uses SQLite, and the Azure Storage account has no configured delete-retention/restore policy. These are release blockers, not claims that the current public endpoint is safe or ready.

## Deployment Principles

- Reuse and inventory existing Azure and Cloudflare resources before proposing new ones.
- Keep production and preview isolated from local development and from each other.
- Do not expose a preview origin until Access enforcement, authentication, tenant isolation, expiry, and deletion are verified.
- Use managed identity where supported; keep signing keys and provider credentials in Key Vault or an approved secret store.
- Use persistent PostgreSQL for deployed user/workspace state. Do not ship with ephemeral preview SQLite as the system of record.
- Retain the current static-only preview boundary. Executable workspace code stays in the network-disabled sandbox; serving snapshots must not grant access to workspace APIs or credentials.
- No production writes, DNS changes, payment-method changes, or resource creation without explicit human approval.

## Phases

### 1. Cost and Resource Inventory

- Identify the active Azure billing account, subscription, billing scope, currency, and account type.
- Review Cost Analysis for month-to-date and prior-month charges, grouped by service and resource; inspect invoices and existing budgets/alerts. The supplied Portal screenshot confirms an `Aether` budget of `$500.00` per month at the Eric billing-profile scope, expiring `2028-11-30`; verify its alert thresholds and recipients.
- Inventory the existing API Container App, Functions app/plan, PostgreSQL, Storage/Azurite replacement, ACR, Key Vault, Cloudflare Pages, Access applications, tunnels, and service tokens.
- Record which resources are already billed, idle, duplicated, ephemeral, or required for the proposed preview path.
- Reconcile the existing monthly budget with the actual cost baseline and confirm its alert thresholds and recipients. Azure budgets notify; they do not stop spending.

**Gate:** Cost baseline and monthly ceiling reviewed by the account owner. No payment instrument changes in this plan.

**TPV observation (2026-12-10):** The signed-in Portal showed one active subscription on Microsoft Azure Plan. The invoice-sections screenshot labels `$0.87` as current month-to-date charges and `$0.00` as last month's charges for the listed billing profile; these are usage estimates, not a final invoice amount. A subsequent Cost Analysis screenshot shows `$0.87` accumulated against the `$500.00` monthly Aether budget (about `0.17%`), with `$0.87` attributed to Container Registry, `<$0.01` to Storage, and `$0.00` to Bandwidth and Microsoft Defender; the resource-group view attributes `$0.87` to `aetheria-preview-rg` and the location view to `us east`. The Budgets screenshot confirms the budget is at the `Eric` billing-profile scope and expires `2028-11-30`. Alert thresholds and recipient configuration remain unverified. The earlier Cost Analysis React-frame loading failure is superseded by this later screenshot. No payment method or Azure resources were changed. The budget sends notifications only; it does not cap or stop charges.

**Budget update (user-reported 2026-12-10):** The user reports increasing the Aether budget to `$1,800/month`. This new amount, scope, expiry, alert thresholds, and recipients have not yet been independently verified in the Portal. Treat `$1,800` as an alert budget, not a spending cap, until the updated budget details are checked.

### 2. Identity, Domain, and Persistence Preflight

- Verify the existing Cloudflare Access application protects the exact preview host and its wildcard subdomains; test unauthenticated denial and authorized access.
- Verify tunnel/connector health and confirm the origin points only to the intended preview service. Do not expose the runner or storage service publicly.
- Verify the API and worker use the intended deployed database and queue/storage account; confirm backups, retention, restore procedure, and recovery-point expectations.
- Move secrets to the approved secret store and validate managed-identity permissions. Rotate or replace credentials only with explicit approval.
- Confirm session cookies, CORS, host validation, per-job capability expiry, cache policy, and workspace ownership checks for preview delivery.

**Gate:** Access policy, persistent storage, identity, and rollback are tested in staging. No public promotion while any check is unknown.

**TPV observation (2026-12-10, read-only):** Anonymous HTTPS requests to `preview.aetherengineapi.com.co/` and `/api/health` returned HTTP 302 to the Cloudflare Access login host. A random `tpv-check.preview.aetherengineapi.com.co` hostname did not resolve, so wildcard routing/policy could not be confirmed; the Access policy dashboard itself was not reviewed in this pass. The ACA API has external ingress enabled with no IP restrictions; its direct origin returned HTTP 200 for `/api/health` and HTTP 401 for `/api/workspaces` without a session. The outer Access gate is therefore bypassable at the origin even though application session auth remains active. The only Aether RG resources inventoried were the Container Apps environment, API Container App, ACR, StorageV2 account, and Event Grid topic; no PostgreSQL server or Function App appeared in the active subscription resource listing. The API Container App exposes `DATABASE_URL` configured as SQLite. Its StorageV2 account is Standard_LRS with HTTPS-only and public blob access disabled, but blob delete retention is disabled, container delete retention/restore policy are unset, and no management policy exists. **Staging gate remains blocked** until the origin is made private/restricted, wildcard Access is verified, a durable database and backup/retention path are provisioned, and the Functions/runner deployment shape is confirmed. No cloud configuration was changed during this preflight.

### 3. Staging Deployment

- Build pinned API, controller, Functions, and isolated-runner images from the reviewed source revision.
- Deploy to an isolated staging environment using existing resources where practical; capture exact image digests, configuration references, and migration state.
- Apply database migrations with backup/restore readiness verified; do not run seed data.
- Configure Storage Queue triggers and the private runner URL. Keep the runner private, HMAC-authenticated, and limited to the required preview/validation operations.
- Bind the preview host only behind verified Access; set a bounded preview lifetime and automatic snapshot cleanup.

**Gate:** Staging smoke, security, persistence, cost, and rollback checks pass before production traffic or public sharing.

### 4. Verification and Rollback

- Verify login/session, workspace ownership, quota, file revisions, chat provider status, queue processing, static preview pass/fail, signed-link expiry, and cross-account denial.
- Verify Darma reports the exact worker verdict separately from its model-generated summary.
- Verify preview HTML/CSS and supported assets render under the production-like host policy; test that scripts/network access cannot escape the preview boundary.
- Verify alerts fire at agreed thresholds and that projected monthly cost remains within the approved ceiling.
- Record test results, image digests, migration head, resource scope, and reviewer sign-off.
- Roll back traffic to the last known-good revision, preserve audit evidence, and revoke outstanding preview links if any security or persistence check fails.

**Gate:** Named human approval for public preview enablement and any production rollout.

## Required Decisions Before Deployment

- Azure billing scope, current baseline, and an approved monthly spending ceiling.
- Whether to reuse the current Azure/Cloudflare resources or create anything new.
- Persistent database and object-storage target, backup/retention policy, and restore objective.
- Cloudflare Access owner and proof that wildcard preview URLs are protected.
- Staging/production environments, operator/reviewer ownership, and rollback authority.
- Whether static HTML/CSS-only previews are sufficient for the first hosted milestone.

## Current Non-Goals

- No Azure resource provisioning, deployment, DNS change, tunnel change, card/payment change, or production secret rotation.
- No public unauthenticated preview URLs.
- No claim of institutional endorsement, independent certification, scientific proof, or independent human review.
