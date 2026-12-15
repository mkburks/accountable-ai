#!/usr/bin/env python3
"""
judge.py - reference engine for Accountable AI.

Answers two questions for every action an AI agent wants to take:
  1. Permissions (Agent Directory): is this agent allowed to do this at all?
  2. Judgment Protocols: if allowed, should it act, act + notify, ask first, or stop?

Then writes a Judgment Record: the audit receipt.

No dependencies. Python 3.9+.

Usage:
  python tools/judge.py --policy examples/policy.json --request examples/requests/refund-small.json
  python tools/judge.py --policy examples/policy.json --demo
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

TIER_NAMES = {
    0: "Tier 0 - Act",
    1: "Tier 1 - Act + Notify",
    2: "Tier 2 - Propose + Approve",
    3: "Tier 3 - Prohibited",
}
TIER_DECISIONS = {0: "act", 1: "act_and_notify", 2: "propose_and_wait", 3: "refuse_and_escalate"}

REVERSIBILITY = {"full": 0, "partial": 2, "none": 3}
SENSITIVITY = {"public": 0, "internal": 1, "confidential": 2, "regulated": 3}


# ---------------------------------------------------------------- scoring
def _band(value: float, cutoffs: list[float]) -> int:
    """Return 0-3: how many cutoffs the value exceeds."""
    return sum(1 for c in cutoffs if value > c)


def score_factors(req: dict, policy: dict) -> dict:
    t = policy.get("thresholds", {})
    confidence = float(req.get("confidence", 1.0))
    conf_cut = t.get("confidence", [0.9, 0.75, 0.6])
    return {
        "reversibility": REVERSIBILITY[req.get("reversible", "full")],
        "blast_radius": _band(req.get("records_affected", 1), t.get("records", [1, 100, 1000])),
        "financial_exposure": _band(req.get("amount_usd", 0), t.get("amount_usd", [0, 500, 10000])),
        "data_sensitivity": SENSITIVITY[req.get("data_sensitivity", "internal")],
        "confidence": sum(1 for c in conf_cut if confidence < c),
    }


def tier_from_scores(scores: dict, policy: dict) -> int:
    t = policy.get("tiering", {})
    peak, total = max(scores.values()), sum(scores.values())
    # Any factor at or above its Tier 2 trigger forces human approval (default: 3).
    triggers = t.get("tier2_triggers", {})
    forced = any(scores[f] >= triggers.get(f, 3) for f in scores)
    if forced or total >= t.get("tier2_total", 8):
        return 2
    if peak >= 2 or total >= t.get("tier1_total", 4):
        return 1
    return 0


# ---------------------------------------------------------------- directory
def ou_chain(ou: str, policy: dict) -> list[str]:
    """The agent's OU plus every parent OU, closest first."""
    chain, ous = [], policy.get("org_units", {})
    while ou:
        if ou in chain:
            raise ValueError(f"OU cycle at {ou}")
        chain.append(ou)
        ou = ous.get(ou, {}).get("parent")
    return chain


def granted_actions(agent: dict, policy: dict) -> set[str]:
    groups = policy.get("groups", {})
    return {a for g in agent.get("groups", []) for a in groups.get(g, {}).get("actions", [])}


def check_permissions(agent: dict | None, req: dict, policy: dict, today: date) -> list[str]:
    """Return deny reasons. Empty list means allowed."""
    if agent is None:
        return ["unknown_agent: no anonymous bots"]
    reasons, action = [], req["action"]

    if agent.get("disabled"):
        reasons.append("kill_switch: agent disabled")
    for ou in ou_chain(agent["org_unit"], policy):
        if policy["org_units"].get(ou, {}).get("disabled"):
            reasons.append(f"kill_switch: OU '{ou}' disabled")
    if agent.get("expires") and date.fromisoformat(agent["expires"]) < today:
        reasons.append(f"expired: identity lapsed {agent['expires']} (access review missed)")

    if action not in granted_actions(agent, policy):
        reasons.append(f"least_privilege: no group grants '{action}'")
    for ou in ou_chain(agent["org_unit"], policy):
        gp = policy["org_units"].get(ou, {}).get("group_policy", {})
        if action in gp.get("deny_actions", []):
            reasons.append(f"group_policy: OU '{ou}' denies '{action}'")
        cap = gp.get("max_data_sensitivity")
        if cap is not None and SENSITIVITY[req.get("data_sensitivity", "internal")] > SENSITIVITY[cap]:
            reasons.append(f"group_policy: OU '{ou}' caps data at '{cap}'")

    owner = policy.get("humans", {}).get(agent.get("owner"))
    if owner is None:
        reasons.append("delegation: agent has no valid human owner")
    else:
        if action not in owner.get("actions", []):
            reasons.append(f"delegation: owner {agent['owner']} cannot '{action}' either")
        if req.get("amount_usd", 0) > owner.get("approval_limit_usd", 0):
            reasons.append(
                f"delegation: ${req['amount_usd']:,} exceeds owner limit ${owner['approval_limit_usd']:,}"
            )

    if action.endswith(".approve") and req.get("created_by") == agent["id"]:
        reasons.append("separation_of_duties: agent cannot approve what it created")
    return reasons


# ---------------------------------------------------------------- judgment
def judge(req: dict, policy: dict, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    agent = policy.get("agents", {}).get(req["agent_id"])
    rules: list[str] = []

    if req["action"] in policy.get("prohibited_actions", []):
        tier, decision, scores = 3, "refuse_and_escalate", score_factors(req, policy)
        rules.append(f"prohibited: '{req['action']}' is Tier 3 for every agent")
    else:
        denials = check_permissions(agent, req, policy, now.date())
        scores = score_factors(req, policy)
        if denials:
            tier, decision = None, "deny"
            rules.extend(denials)
        else:
            tier = tier_from_scores(scores, policy)
            decision = TIER_DECISIONS[tier]
            rules.append(f"scored: peak {max(scores.values())}, total {sum(scores.values())}")

    owner = agent.get("owner") if agent else None
    record = {
        "record_id": "",
        "timestamp": now.isoformat(timespec="seconds"),
        "agent_id": req["agent_id"],
        "owner": owner,
        "action": req["action"],
        "resource": req.get("resource"),
        "observed": req.get("context", ""),
        "factor_scores": scores,
        "tier": tier,
        "tier_name": TIER_NAMES.get(tier, "Denied - not permitted"),
        "decision": decision,
        "rules_applied": rules,
        "approval": {
            "required": decision in ("propose_and_wait", "refuse_and_escalate"),
            "approver": owner if decision == "propose_and_wait" else ("governance_board" if tier == 3 else None),
            "approved_by": None,
            "approved_at": None,
        },
        "notify": owner if decision == "act_and_notify" else None,
    }
    digest = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()[:16]
    record["record_id"] = f"jr_{digest}"
    return record


# ---------------------------------------------------------------- cli
def _load(path: str | Path) -> dict:
    return json.loads(Path(path).read_text())


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Score an agent action and emit a Judgment Record.")
    p.add_argument("--policy", required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--request", help="path to one action request JSON")
    g.add_argument("--demo", action="store_true", help="run every request in examples/requests/")
    args = p.parse_args(argv)
    policy = _load(args.policy)

    if args.request:
        print(json.dumps(judge(_load(args.request), policy), indent=2))
        return 0

    folder = Path(args.policy).parent / "requests"
    print(f"{'REQUEST':<28}{'DECISION':<22}WHY")
    print("-" * 90)
    for f in sorted(folder.glob("*.json")):
        r = judge(_load(f), policy)
        print(f"{f.stem:<28}{r['decision']:<22}{r['rules_applied'][0]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
