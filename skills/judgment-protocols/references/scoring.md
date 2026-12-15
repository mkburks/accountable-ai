# Scoring table

| Factor | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| Reversibility | full undo | – | partial undo | no undo |
| Blast radius (records) | 1 | 2-100 | 101-1,000 | 1,001+ |
| Financial exposure (USD) | $0 | $1-500 | $501-10,000 | $10,001+ |
| Data sensitivity | public | internal | confidential | regulated (PII, health, financial) |
| Confidence | 0.90+ | 0.75-0.89 | 0.60-0.74 | under 0.60 |

Default tier triggers:
- Tier 2: any factor at 3, financial exposure at 2+, or total 8+
- Tier 1: any factor at 2, or total 4+
- Tier 0: everything else

Companies may change every cutoff in their policy file.
