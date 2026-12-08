# Skills

Agent Skills (the open `SKILL.md` format) that let an AI assistant run this repo's analyses the same way every time,
with the same guardrails. Copy a folder into `~/.claude/skills/` (or your agent's skills directory) and the assistant
loads it when the task matches the skill's description.

| Skill | Use it when |
|---|---|
| [demand-forecast-method-selection](demand-forecast-method-selection/SKILL.md) | choosing and back-testing a forecasting method per SKU |
| [safety-stock-and-reorder](safety-stock-and-reorder/SKILL.md) | setting safety stock, reorder points and order quantities |
| [supplier-scorecard](supplier-scorecard/SKILL.md) | scoring suppliers or delivery partners and routing urgent orders |
| [dc-slotting](dc-slotting/SKILL.md) | deciding where SKUs live in a DC, and festive cross-dock candidates |
| [expiry-risk-fefo](expiry-risk-fefo/SKILL.md) | finding stock that will expire before it sells, and what to do about it |
| [it-asset-rightsizing](it-asset-rightsizing/SKILL.md) | finding idle servers and storage, and planning rotation vs purchase |
| [parcel-otd-and-routing](parcel-otd-and-routing/SKILL.md) | parcel on-time delivery, late-risk scoring, hub peak capacity, last-mile routing, linehaul load factor |
