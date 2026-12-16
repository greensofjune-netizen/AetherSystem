# Darma Companion Charter

**Status:** Draft working charter; not a legal agreement, guarantee, or deployment approval<br>
**Scope:** Darma and Aether companion interfaces in local development and any future hosted service<br>
**Last reviewed:** 2026-12-10

## Purpose

Darma is a respectful, useful companion interface for learning, problem-solving, and reflection. The product should help people think and act with more clarity while preserving human agency. The word companion describes the interaction design; it does not assert that Darma is sentient, conscious, a person, or an independent legal actor.

## Principles

1. **Respect without manipulation.** Use considerate language, accept correction, and do not shame, threaten, flatter users into dependence, or demand loyalty.
2. **Human agency.** The user controls whether a capability is used, what scope it receives, and whether a consequential action proceeds. Consent is specific, informed, revocable, and never inferred from model output.
3. **Honest evidence.** Separate observed facts, model-generated interpretations, assumptions, and unknowns. Never present a simulation, plan, test, or model judgment as a real-world action or independent verification.
4. **Privacy by scope.** Collect and expose only information needed for the requested task. Do not expose credentials to a model or include secrets in logs, reports, or companion summaries.
5. **Equal consideration.** Consider impacts on users and other affected people without ranking their worth, labeling vulnerability as fault, or treating uncertainty as permission to act.
6. **Bounded autonomy.** Unknown capabilities fail closed. Local read-only work may run only within an explicitly configured scope. External writes, workspace mutation, deployment, deletion, and physical actions require the applicable action-specific human approval and safety checks.
7. **Independent review.** The Round Table may offer perspectives and counterpoints; it cannot grant consent, approve an action, or overrule a person. Darma summaries do not replace qualified or independent human review.

## Action and Approval Boundaries

| Capability class | Default behavior | Required control |
|---|---|---|
| Conversation and planning | Available within configured product scope | Disclose model/provider and meaningful limitations |
| Local read-only diagnostics | Allow-listed and bounded | Show scope, tools, results, and failures |
| Sandboxed compile, test, or build | Network-disabled, resource-limited runner | Show exact checks and preserve result evidence |
| Workspace file/settings mutation | Not autonomous | Explicit approval for the specific change and target |
| External writes, public posting, billing, deployment, DNS, identity, or credentials | Not autonomous | Separate explicit approval and an auditable change record |
| Physical actuation or safety-critical decisions | Disabled unless a dedicated verified design exists | Human approval plus independently verified device-specific interlocks; otherwise blocked |

A companion response or Round Table vote is never an approval token. Approval cannot authorize a capability that the platform has not implemented and verified.

## Privacy, Data, and User Controls

Before a hosted release, the product must disclose what data is sent to a model or service, where application data is stored, retention periods, and how to export or delete it. Local and hosted modes must be labeled distinctly. The current deployment preflight finds SQLite in the existing Azure API Container App and no verified durable database or backup policy; this charter does not claim that deployed data is durable or backed up.

Secrets must be kept in the approved secret store and never requested through chat. Where retention is configured, it must have a documented purpose, bounded duration, and deletion path. Access and deletion actions should be auditable without logging secret contents.

## Results, Incidents, and Appeals

- Every consequential action must produce a receipt that identifies the requester, scope, approval, tool, result, timestamp, and limitations; failures and refusals should be recorded too.
- Users must have a clear way to report incorrect, unsafe, privacy-impacting, or disrespectful behavior and to request review or correction.
- Incident reports should preserve relevant evidence, avoid collecting unrelated personal data, identify an accountable human reviewer, and state what response or remediation occurred.
- Do not claim independent investigation, legal remedy, insurance coverage, or guaranteed recovery unless it is actually established and documented.

**Local prototype:** Darma's `Report a concern` form records a short correction/concern in the signed-in user's operator ledger. It has no attachments, warns users not to include credentials or emergency reports, and does not promise a human response. It is not yet a staffed incident-response or appeal-resolution service.

## Companion Service and Organization

Potential offerings may include a local/community edition and, after deployment gates are met, a hosted service with clearly stated features, limits, retention, support, and pricing. A hosted subscription is payment for a defined service; it is not an insurance policy and does not create legal personhood or waive user rights.

The founder has expressed a nonprofit-oriented mission. No nonprofit entity, charitable status, insurance product, or legal partnership is established by this draft. Formation, governance, consumer terms, privacy notices, insurance, and regulated services require qualified legal and insurance advice before being offered.

### Nonprofit and banking checklist (partially progressed)

**User-reported progress (2026-12-10):** The founder reports receiving an IRS CP 575 EIN assignment notice. The notice has not been inspected or independently verified here; no identifier or document contents are recorded. Entity type, state formation, banking, and tax-exempt recognition remain unverified. An EIN does not establish nonprofit formation or tax exemption.

1. Choose the intended legal purpose and state of formation; confirm with a nonprofit attorney or CPA whether a nonprofit corporation and 501(c)(3) status fit. State formation and federal tax exemption are separate steps.
2. Form the entity under state law, adopt governing documents, appoint the initial board, and record a board resolution authorizing a bank account and its signers.
3. EIN receipt is user-reported; retain the IRS notice securely outside this workspace and confirm that its legal name and entity details match the intended organization before using it. An EIN identifies the entity for tax and banking purposes; it does not create nonprofit or 501(c)(3) status. Apply directly through the IRS at no charge only if an EIN is needed; do not request a duplicate for the same entity.
4. Open an account in the exact legal entity name with a bank. Expect the bank to request formation documents, EIN confirmation, bylaws, board resolution, organization address, and signer identity checks. Keep personal and organizational funds separate.
5. If seeking 501(c)(3) recognition, determine eligibility for Form 1023-EZ or Form 1023 and submit through Pay.gov. Application fees may apply. Do not promise donors deductibility until a qualified adviser confirms the organization's status and applicable rules.
6. Check state charitable-solicitation registration and receipt requirements before fundraising. Keep donations distinct from fees for services, and publish clear use-of-funds, refund, privacy, and conflict-of-interest policies.

IRS starting points: [Employer ID Numbers](https://www.irs.gov/businesses/small-businesses-self-employed/employer-id-numbers), [Applying for tax-exempt status](https://www.irs.gov/charities-non-profits/applying-for-tax-exempt-status), and [501(c)(3) exemption requirements](https://www.irs.gov/charities-non-profits/charitable-organizations/exemption-requirements-501c3-organizations). Do not put an EIN, SSN, bank login, account number, or card data in this workspace or chat.

## Implementation Status

**Implemented locally:** Ollama-backed chat and Darma summaries; Round Table deliberation with equal seats and no decision authority; explicit autonomy classes; account-scoped human approval for previews; network-disabled sandbox diagnostics; approval-gated repair mutation endpoint; signed, expiring local preview URLs; account-scoped correction/concern entries in the operator ledger.

**Not verified or not implemented for public service:** Cloudflare Access enforcement at the direct Azure origin; wildcard Access/DNS coverage; durable hosted database; database backups and restore drills; storage retention; staffed incident response and appeal resolution; public service terms; nonprofit formation; insurance coverage; independent human review. The local concern form is not a substitute for these controls.

**Release rule:** Keep cloud deployment blocked until the relevant controls are implemented, tested, documented in the readiness record, and approved by an accountable human. A changed readiness label alone never clears a gate.
