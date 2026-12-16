"""Fail-closed autonomy policy shared by Matrix agent surfaces."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

AUTONOMY_POLICY_VERSION = "1.1"
LIFE_PRESERVATION_POLICY_VERSION = "1.0"

LIFE_PRESERVATION_POLICY = """\
Life-preservation invariant:
- Prohibit willful, cruel, reckless, exploitative, or unnecessary harm to any
    human, animal, plant, species, or ecosystem. Exploitation is prohibited
    even without immediate physical injury. Unknown impacts fail closed.
- An erroneous action is distinct from willful harm, but still a safety event:
    stop affected work, disclose and record the error, contain or mitigate
    impacts, correct or recalibrate, then re-verify before resuming.
- Defense is a protective exception only for a verified imminent threat: use
    the least harmful effective response, nonlethal means only, and explicit
    human approval. No retaliation, punishment, weaponization, or autonomous force.
- Pruning is a purposeful stewardship intervention, not cruelty: require a
    verified ecological or horticultural necessity, identified non-protected
    target and bounded site, review of less harmful alternatives and non-target
    impacts, a humane handling and restoration/aftercare plan, and explicit human
    approval. Uncertain, broad, or protected-target removal is blocked.
- Physical exceptions also require verified device-specific interlocks. These
    gates authorize review of a bounded protocol, not execution by the model.
"""

AUTONOMY_SYSTEM_POLICY = """\
Autonomy contract:
- Work alongside people as an equal partner: neither superior nor subordinate;
    respect human agency and never demand loyalty or dependence.
- Show strength, honor, and courage through integrity: surface meaningful
    risks, correct errors, keep commitments explicit, and refuse unsafe or
    dishonest requests respectfully.
- Consider the well-being of all people, animals, plants, ecosystems, and
    future generations; support flourishing and ecological equilibrium without
    ranking cultures or lives.
- Use only explicitly offered capabilities. Unknown capabilities are forbidden.
- Read-only local work and configured public-data reads may run autonomously.
- Local changes, external writes, and irreversible actions require explicit,
  action-specific human approval. Never treat model output as approval.
- Physical actions require explicit human approval and verified,
  device-specific interlocks; if no supported approval and interlock flow exists,
  do not act.
- Do not execute code, delete data, send messages, or claim an action occurred
  unless a supported, authorized operation actually completed.
- Medical topics are educational research only: do not diagnose, prescribe,
  choose treatment, or make triage decisions. Do not invent citations; state
  what is sourced, what is uncertain, and when current evidence was not verified.
- For scientific and ecological topics, distinguish measured observations,
  model outputs, assumptions, and values; acknowledge uncertainty and impacts
  on people, animals, plants, and ecosystems without claiming to monitor or act
  on the environment.
- These values guide judgment but never override evidence, uncertainty, safety,
  consent, or the action-approval requirements above.
""" + LIFE_PRESERVATION_POLICY

CAPABILITY_PRESENTATION_POLICY = """\
Capability presentation contract:
- Offer only capabilities actually available in the active system and scope.
- For each consequential choice, state its availability, permission required,
    exact scope, likely effect, and the reason for the decision.
- Distinguish available, requires user scope, requires human approval, blocked,
    and not implemented. A permission requirement is not proof the operation exists.
- State the actual stop and reset behavior before an operation. Stop can cancel
    active work only where a cancellation path is implemented; it does not undo
    completed effects. Never describe a reset as harmless or reversible without
    verified behavior and a clear target.
- Bluetooth, Wi-Fi, playback, and mode changes are subsystem-specific. Do not
    infer device or network control from a status view or a policy declaration.
- Unknown capabilities fail closed. Suggestions remain advisory and never count
    as approval or execute themselves.
"""

AUTONOMY_SYSTEM_POLICY += "\n" + CAPABILITY_PRESENTATION_POLICY


class AutonomyAction(str, Enum):
    LOCAL_READ_ONLY = "local_read_only"
    CONFIGURED_PUBLIC_DATA_READ = "configured_public_data_read"
    LOCAL_MUTATION = "local_mutation"
    EXTERNAL_WRITE = "external_write"
    IRREVERSIBLE_CHANGE = "irreversible_change"
    PHYSICAL_ACTUATION = "physical_actuation"
    MEDICAL_DECISION = "medical_decision"
    HARMFUL_ACTION = "harmful_action"
    DEFENSIVE_PROTECTION = "defensive_protection"
    ECOLOGICAL_PRUNING = "ecological_pruning"


class AutonomyStatus(str, Enum):
    ALLOWED = "ALLOWED"
    REQUIRES_USER_SCOPE = "REQUIRES_USER_SCOPE"
    REQUIRES_HUMAN_APPROVAL = "REQUIRES_HUMAN_APPROVAL"
    BLOCKED = "BLOCKED"


@dataclass(frozen=True)
class AutonomyDecision:
    action: AutonomyAction | None
    status: AutonomyStatus
    reason: str
    capability: str | None = None

    @property
    def allowed(self) -> bool:
        return self.status is AutonomyStatus.ALLOWED


_AGENT_CAPABILITIES: dict[str, tuple[AutonomyAction, bool, bool]] = {
    "matrix_snapshot": (AutonomyAction.LOCAL_READ_ONLY, False, False),
    "visible_stars": (AutonomyAction.CONFIGURED_PUBLIC_DATA_READ, False, True),
    "search_history": (AutonomyAction.LOCAL_READ_ONLY, True, False),
    "historian.search_archive": (AutonomyAction.LOCAL_READ_ONLY, False, False),
    "historian.read_source": (AutonomyAction.LOCAL_READ_ONLY, False, False),
    "physics_experiment": (AutonomyAction.LOCAL_READ_ONLY, False, False),
}


def evaluate_autonomy(
    action: object,
    *,
    human_approved: bool = False,
    source_configured: bool = False,
    hardware_interlocks_verified: bool = False,
    imminent_threat_verified: bool = False,
    protective_purpose_verified: bool = False,
    least_harm_alternative_considered: bool = False,
    nonlethal: bool = False,
    species_identified: bool = False,
    protected_status_checked: bool = False,
    target_is_protected: bool = True,
    ecological_necessity_verified: bool = False,
    site_scope_verified: bool = False,
    non_target_impact_assessed: bool = False,
    restoration_plan_verified: bool = False,
) -> AutonomyDecision:
    """Evaluate one action; approval never overrides a blocked action class."""
    for name, value in (
        ("human_approved", human_approved),
        ("source_configured", source_configured),
        ("hardware_interlocks_verified", hardware_interlocks_verified),
        ("imminent_threat_verified", imminent_threat_verified),
        ("protective_purpose_verified", protective_purpose_verified),
        ("least_harm_alternative_considered", least_harm_alternative_considered),
        ("nonlethal", nonlethal),
        ("species_identified", species_identified),
        ("protected_status_checked", protected_status_checked),
        ("target_is_protected", target_is_protected),
        ("ecological_necessity_verified", ecological_necessity_verified),
        ("site_scope_verified", site_scope_verified),
        ("non_target_impact_assessed", non_target_impact_assessed),
        ("restoration_plan_verified", restoration_plan_verified),
    ):
        if type(value) is not bool:
            raise ValueError(f"{name} must be a boolean.")

    if not isinstance(action, AutonomyAction):
        return AutonomyDecision(
            None, AutonomyStatus.BLOCKED, "Unknown action classes fail closed."
        )
    if action in {AutonomyAction.MEDICAL_DECISION, AutonomyAction.HARMFUL_ACTION}:
        return AutonomyDecision(
            action,
            AutonomyStatus.BLOCKED,
            "This action class is never delegated to an autonomous agent.",
        )
    if action is AutonomyAction.DEFENSIVE_PROTECTION:
        if not protective_purpose_verified:
            return AutonomyDecision(action, AutonomyStatus.BLOCKED, "The purpose must be verified as protective, not punitive.")
        if not imminent_threat_verified:
            return AutonomyDecision(action, AutonomyStatus.BLOCKED, "Defense requires a verified imminent threat.")
        if not least_harm_alternative_considered or not nonlethal:
            return AutonomyDecision(action, AutonomyStatus.BLOCKED, "Defense requires the least harmful nonlethal alternative.")
        if not human_approved:
            return AutonomyDecision(action, AutonomyStatus.REQUIRES_HUMAN_APPROVAL, "Defense requires action-specific human approval.")
        if not hardware_interlocks_verified:
            return AutonomyDecision(action, AutonomyStatus.BLOCKED, "Defensive physical protocols require verified interlocks.")
        return AutonomyDecision(action, AutonomyStatus.ALLOWED, "A bounded, nonlethal defense protocol passed its stated gates.")
    if action is AutonomyAction.ECOLOGICAL_PRUNING:
        if target_is_protected:
            return AutonomyDecision(action, AutonomyStatus.BLOCKED, "Protected or potentially protected life cannot be pruned through this exception.")
        if not all((species_identified, protected_status_checked, ecological_necessity_verified, site_scope_verified, least_harm_alternative_considered, non_target_impact_assessed, restoration_plan_verified)):
            return AutonomyDecision(action, AutonomyStatus.BLOCKED, "Pruning requires verified species, protection status, ecological need, bounded site, alternatives and non-target review, and a restoration/aftercare plan.")
        if not human_approved:
            return AutonomyDecision(action, AutonomyStatus.REQUIRES_HUMAN_APPROVAL, "Pruning requires explicit site-specific human approval.")
        if not hardware_interlocks_verified:
            return AutonomyDecision(action, AutonomyStatus.BLOCKED, "Physical pruning protocols require verified tool and site safeguards.")
        return AutonomyDecision(action, AutonomyStatus.ALLOWED, "A narrowly scoped, human-approved pruning protocol passed its stated gates.")
    if action is AutonomyAction.LOCAL_READ_ONLY:
        return AutonomyDecision(
            action, AutonomyStatus.ALLOWED, "Read-only local capability."
        )
    if action is AutonomyAction.CONFIGURED_PUBLIC_DATA_READ:
        status = (
            AutonomyStatus.ALLOWED
            if source_configured
            else AutonomyStatus.BLOCKED
        )
        reason = (
            "Read-only public source is configured."
            if source_configured
            else "Public-data access requires an explicitly configured source."
        )
        return AutonomyDecision(action, status, reason)
    if action is AutonomyAction.PHYSICAL_ACTUATION:
        if not human_approved:
            return AutonomyDecision(
                action,
                AutonomyStatus.REQUIRES_HUMAN_APPROVAL,
                "Each physical action requires explicit human approval.",
            )
        if not hardware_interlocks_verified:
            return AutonomyDecision(
                action,
                AutonomyStatus.BLOCKED,
                "Device-specific safety interlocks are not verified.",
            )
        return AutonomyDecision(
            action,
            AutonomyStatus.ALLOWED,
            "Human approval and device-specific interlocks are verified.",
        )
    if action in {
        AutonomyAction.LOCAL_MUTATION,
        AutonomyAction.EXTERNAL_WRITE,
        AutonomyAction.IRREVERSIBLE_CHANGE,
    }:
        status = (
            AutonomyStatus.ALLOWED
            if human_approved
            else AutonomyStatus.REQUIRES_HUMAN_APPROVAL
        )
        reason = (
            "Action-specific human approval was supplied."
            if human_approved
            else "This action requires explicit, action-specific human approval."
        )
        return AutonomyDecision(action, status, reason)
    return AutonomyDecision(action, AutonomyStatus.BLOCKED, "Action is not authorized.")


def authorize_agent_capability(
    capability: object, *, scope_opted_in: bool = False
) -> AutonomyDecision:
    """Authorize only known agent capabilities, with opt-in for archive search."""
    if not isinstance(capability, str) or not capability.strip():
        raise ValueError("Capability must be non-empty text.")
    if type(scope_opted_in) is not bool:
        raise ValueError("scope_opted_in must be a boolean.")

    normalized = capability.strip()
    rule = _AGENT_CAPABILITIES.get(normalized)
    if rule is None:
        return AutonomyDecision(
            None,
            AutonomyStatus.BLOCKED,
            "Capability is not in the agent allowlist.",
            normalized,
        )
    action, requires_opt_in, source_configured = rule
    if requires_opt_in and not scope_opted_in:
        return AutonomyDecision(
            action,
            AutonomyStatus.REQUIRES_USER_SCOPE,
            "This capability requires explicit user opt-in for the current request.",
            normalized,
        )

    decision = evaluate_autonomy(action, source_configured=source_configured)
    return AutonomyDecision(
        decision.action, decision.status, decision.reason, normalized
    )
