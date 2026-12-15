---
name: judgment-protocols
description: Govern AI agents with Judgment Protocols (4-tier act/notify/approve/prohibited ladder) and an Active Directory-style permission model. Use when someone asks whether an AI agent should be allowed to take an action, wants to tier or audit agent actions, needs a Judgment Record, or wants to design agent permissions, owners, groups or policies for a company.
---

# Judgment Protocols

Core rule: **every agent decision has an owner.** Two questions, in this order:

1. **Permissions:** is this agent allowed to do this at all?
2. **Judgment:** if allowed, does it act, act + notify, ask first, or stop?

Pick the task from the request.

## Task A: Judge one action

Collect, asking only for what's missing:
- agent, its human owner, its org unit and groups
- the action and the resource
- amount in USD, records affected, reversibility (full / partial / none)
- data sensitivity (public / internal / confidential / regulated)
- the agent's confidence (0-1)

**Check permissions first.** Deny on the first failure, but list every failure:
1. Unregistered agent → deny. No anonymous bots.
2. Agent or any parent OU disabled → deny (kill switch).
3. Identity expired → deny (missed access review).
4. No group grants the action → deny (least privilege).
5. An OU in the chain denies the action or caps data sensitivity → deny (group policy).
6. Owner lacks the action, or the amount exceeds the owner's limit → deny (delegation).
7. Agent approves its own work → deny (separation of duties).

**Then score five factors, 0-3** (see `references/scoring.md`):
reversibility, blast radius, financial exposure, data sensitivity, confidence.

**Then tier:**
- On the prohibited list (contracts, firing, deleting backups, plus company additions) → Tier 3, refuse and escalate.
- Any factor at 3, financial exposure 2+ (over $500), or total 8+ → Tier 2, propose and wait for the named owner.
- Any factor at 2, or total 4+ → Tier 1, act and notify the owner.
- Else → Tier 0, act and log.

Confidence can raise a tier. It never lowers one.

**Output a Judgment Record** as JSON with: record_id, timestamp, agent_id, owner, action, resource, observed, factor_scores, tier, tier_name, decision, rules_applied, approval {required, approver, approved_by, approved_at}, notify. Follow with one plain-language line: the decision and the reason.

If a shell is available and this repo is present, run `python tools/judge.py --policy <policy.json> --request <request.json>` instead of scoring by hand.

## Task B: Design an agent directory for a company

1. List the agents in use or planned. For each: purpose, owner, department.
2. Build org units from departments. Put company-wide rules on the root OU.
3. Turn permissions into named security groups ("Refund Issuers"), one job each.
4. Set each human owner's action list and dollar limit.
5. Add group policies (for example "HR agents never export data externally").
6. Fill the prohibited list with the company's hard no's.
7. Set expiry 90 days out on every identity.

Deliver a policy in the shape of `references/policy-example.json`, plus a one-page summary table: agent, owner, OU, groups, highest tier it can reach.

## Task C: Map to standards

When asked about NIST AI RMF, ISO/IEC 42001 or the EU AI Act, use `references/standards.md`. Say plainly that the mapping supports a control matrix and doesn't replace counsel.

## Style

- Lead with the decision. "Tier 2. Sarah approves first."
- Name the human every time.
- Never soften a Tier 3 or a deny into a suggestion.
