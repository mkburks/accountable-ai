# Agent Directory: Active Directory-style permissions for AI

IT solved "who can touch what" for humans 25 years ago. Agents need the same thing: identities, groups, and inherited policy.

## Building blocks

| Block | Human version | Agent version |
|---|---|---|
| **Identity** | Employee account | Agent ID + owner + purpose + expiry date. No anonymous bots. |
| **Org Unit (OU)** | Department | Finance, HR, Sales. Policies flow down to child OUs. |
| **Security Group** | Role | "Refund Issuers", "Invoice Readers". Grant the role, never raw permissions. |
| **Group Policy** | GPO | OU-wide rules, e.g. "No HR agent exports data outside the company." |
| **Delegation chain** | Manager approval | An agent never holds more power than its human owner. |

## The delegation rule

If Sarah can approve $10,000, her agent tops out at $10,000. If Omar can't touch payroll, neither can any agent Omar owns.

```
Sarah (limit $10,000)
 └── agt_refund_bot
       ├── $45 refund      → allowed
       ├── $1,200 refund   → allowed, Tier 2 (needs Sarah's approval)
       └── $25,000 refund  → denied: exceeds owner limit
```

## Four governance rules

1. **Least privilege by default.** New agents start with zero access.
2. **90-day access reviews.** Owners re-certify each agent, or its identity expires and access stops.
3. **Kill switch.** Disable one agent, one group, or a whole OU in a single change.
4. **Separation of duties.** The agent that creates a payment can't approve it.

## Order of checks

`tools/judge.py` runs these before scoring any action:

1. Is the agent registered? (no → deny)
2. Is the agent or any parent OU disabled? (kill switch)
3. Has the identity expired?
4. Does a group grant this action? (least privilege)
5. Does any OU in the chain deny it, or cap the data level? (group policy)
6. Does the owner hold this action and this dollar limit? (delegation)
7. Is the agent approving its own work? (separation of duties)

Every failed check becomes a line in the Judgment Record, so a denial explains itself.

## Example directory

See [`examples/policy.json`](../examples/policy.json): a fictional company with 5 OUs, 7 groups, 3 human owners and 6 agents, including one expired pilot and one agent inside a switched-off OU.
