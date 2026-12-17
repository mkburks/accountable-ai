# Accountable AI

### Identity + Judgment = Accountable AI

**A governance framework, a working policy engine, and a Claude skill for companies that let AI agents take real actions.**

![tests](https://github.com/myblackguard/accountable-ai/actions/workflows/tests.yml/badge.svg) ![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue) ![Claude Skill](https://img.shields.io/badge/Claude-Skill-D97757) ![License: MIT](https://img.shields.io/badge/License-MIT-green)

Your agents can refund customers, update the CRM and email vendors. Can you answer these three questions for every action?

- Was this agent **allowed** to do it?
- Should it have **asked first**?
- Which **person** answers for it?

This repo answers all three, in code.

## Two parts, one rule

| Part | Answers | Doc |
|---|---|---|
| **Agent Directory** | Is this agent allowed to do this at all? | [docs/agent-directory.md](docs/agent-directory.md) |
| **Judgment Protocols** | Allowed, but should it act, notify, ask, or stop? | [docs/judgment-protocols.md](docs/judgment-protocols.md) |

> **Every agent decision has an owner.**

## See it run

```bash
git clone https://github.com/myblackguard/accountable-ai.git
cd accountable-ai
python tools/judge.py --policy examples/policy.json --demo
```

```
REQUEST                     DECISION              WHY
------------------------------------------------------------------------------------------
00-read-invoice             act                   scored: peak 1, total 1
01-draft-reply              act_and_notify        scored: peak 2, total 3
02-crm-update               act_and_notify        scored: peak 2, total 3
03-refund-small             act_and_notify        scored: peak 2, total 4
04-refund-large             propose_and_wait      scored: peak 3, total 7
05-refund-over-limit        deny                  delegation: $25,000 exceeds owner limit $10,000
06-self-approve             deny                  separation_of_duties: agent cannot approve what it created
07-hr-export                deny                  group_policy: OU 'HR' denies 'data.export_external'
08-sign-contract            refuse_and_escalate   prohibited: 'contract.sign' is Tier 3 for every agent
09-expired-agent            deny                  expired: identity lapsed 2026-09-30 (access review missed)
10-kill-switch              deny                  kill_switch: OU 'Labs' disabled
11-bulk-unsure              propose_and_wait      scored: peak 3, total 10
12-unknown-bot              deny                  unknown_agent: no anonymous bots
```

Thirteen scenarios, one fictional company, zero dependencies. Each run writes a [Judgment Record](examples/judgment-record.json): the receipt you hand an auditor.

## The ladder

| Tier | Decision | Example |
|---|---|---|
| 0 | Act | Read an invoice |
| 1 | Act + notify owner | $45 refund for a damaged item |
| 2 | Propose, wait for a named human | $1,200 refund, or a 5,000-record change at 55% confidence |
| 3 | Refuse and escalate | Sign a contract |

Five factors decide the tier: **reversibility, blast radius, financial exposure, data sensitivity, confidence.**

## Use it as a Claude skill

The [`skills/judgment-protocols`](skills/judgment-protocols) folder turns Claude into a governance reviewer. It can:

- judge a proposed agent action and write the Judgment Record
- design an agent directory (OUs, groups, owners, limits) for a company
- map controls to NIST AI RMF, ISO/IEC 42001 and the EU AI Act

**Claude.ai:** zip `skills/judgment-protocols` and upload it in your skills settings.
**Claude Code:** `cp -r skills/judgment-protocols ~/.claude/skills/`

Try: *"Our support agent wants to refund $900 with 80% confidence. What tier is that, and who approves?"*

## Repo layout

```
docs/          framework write-ups + standards mapping
tools/judge.py reference engine (permissions → scoring → tier → record)
schemas/       JSON Schemas for agent identities and Judgment Records
examples/      fictional company policy + 13 action requests
tests/         14 unit tests, run on every push
skills/        the Claude skill
```

## Run the tests

```bash
python -m unittest discover tests -v
```

## Roadmap

- [ ] Approval webhook: Tier 2 requests post to Slack and wait for a click
- [ ] Access-review report: agents expiring in the next 30 days
- [ ] Hosted dashboard for identities, tiers and records

## Built by

**Michael Burks Jr.** I build AI agents, Claude skills and operator dashboards, and I help companies put guardrails on them.
More work: [github.com/myblackguard](https://github.com/myblackguard)

Which of your agents would fail the delegation check today?
