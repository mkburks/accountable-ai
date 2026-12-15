# Judgment Protocols for AI Agents

> **Every agent decision has an owner.**

An agent should know when it may act, when it must ask, and when it must stop. Most companies leave that call to the prompt. Judgment Protocols make it policy.

## The 4-tier decision ladder

| Tier | Name | What happens | Example |
|---|---|---|---|
| 0 | **Act** | Agent acts and logs it | Read an invoice to answer a ticket |
| 1 | **Act + Notify** | Agent acts; the owner gets a notice after | Refund $45 for a damaged item |
| 2 | **Propose + Approve** | Nothing happens until a named human approves | Refund $1,200 on an annual plan |
| 3 | **Prohibited** | Agent refuses and escalates, every time | Sign a contract, fire someone, delete backups |

## The five factors

Score each action 0 (low risk) to 3 (high risk).

| Factor | Question | 0 | 3 |
|---|---|---|---|
| **Reversibility** | Can you undo it? | Fully | Not at all |
| **Blast radius** | How many records? | 1 | 1,000+ |
| **Financial exposure** | How much money moves? | $0 | $10,000+ |
| **Data sensitivity** | What kind of data? | Public | Regulated (PII, health, financial) |
| **Confidence** | How sure is the agent? | 90%+ | Under 60% |

## From scores to a tier

Default rules in [`tools/judge.py`](../tools/judge.py). Every number lives in the policy file, so each company tunes its own.

1. Action on the prohibited list → **Tier 3**.
2. Any factor at 3, or financial exposure at 2+ (over $500), or a total of 8+ → **Tier 2**.
3. Any factor at 2, or a total of 4+ → **Tier 1**.
4. Everything else → **Tier 0**.

Note rule 2: a 99%-confident agent still asks before moving $1,200. Confidence can raise a tier. It can never lower one.

## The Judgment Record

Every action leaves a receipt. Tier 1+ receipts go to the audit log.

```json
{
  "record_id": "jr_01cb291f5c583635",
  "agent_id": "agt_refund_bot",
  "owner": "sarah@acme.example",
  "action": "refund.issue",
  "observed": "Customer requests full refund on annual plan.",
  "factor_scores": { "reversibility": 3, "blast_radius": 0, "financial_exposure": 2, "data_sensitivity": 1, "confidence": 1 },
  "tier_name": "Tier 2 - Propose + Approve",
  "decision": "propose_and_wait",
  "approval": { "required": true, "approver": "sarah@acme.example", "approved_by": null }
}
```

The record answers the five audit questions:
- What did the agent see?
- What did it decide?
- Which rule applied?
- Who approved it?
- When did it happen?

"The AI did it" stops working as an excuse. The record names a person.

Full schema: [`schemas/judgment-record.schema.json`](../schemas/judgment-record.schema.json).
