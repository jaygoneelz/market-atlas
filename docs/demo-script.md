# Demo script (2 minutes 40 seconds)

Screen recording of the live site, a terminal and the board memo. Timings are cumulative. Say the synthetic-CRM line
out loud once; it's also on every page.

| Time | Screen | What I say |
|---|---|---|
| 0:00 | Overview page | "This is Market Atlas. Every morning it reads the UK's newly published public construction tenders and awards, works out which real companies won them, and tells a building-products supplier where to put its sales effort. The supplier and its CRM are fictional; the market data is real." |
| 0:20 | Point at the four headline cards | "Three months of notices roll up to 2,741 projects. 29 opportunities hold half of the weighted score. And 345 of the 585 companies that won work aren't in this CRM. The generator sets that share, but with a real customer list it's the same query." |
| 0:40 | Data-quality report, matching table | "The hard part is the data. Only 30% of award rows carry a company number. To check the matching, I hid the number on the suppliers that have one and matched them blind: 404 of 407 automatic links were right. Anything less certain is flagged, not trusted." |
| 1:00 | Territories page, toggle Current → Proposed | "Potential per rep varies 104 times between the best- and worst-served territories. Moving 47 of 300 reps brings that to 39 times without changing headcount. I'd treat that as a starting point: three months is a thin base for moving people." |
| 1:20 | Proposed actions page | "This is what the daily agent produced. Each proposal says which rule fired, the evidence, a link to the public notice, and flags like 'verify match first' or 'confirm scope'. Nothing is sent to anyone. A person approves or rejects." |
| 1:35 | Click Reject without a reason, then with one | "Rejecting needs a reason. The site's static, so it shows the command, or the GitHub workflow, that records the decision in a hash-chained log. Edit an old line and the chain check fails." |
| 1:50 | Terminal: MCP client asking "which must-win projects in Manchester have no CRM contact?" | "There's a read-only MCP server over the same data, so an assistant can answer questions like this one. The honest answer is none, so it shows the closest matches instead." |
| 2:05 | GitHub Actions run list | "It runs at 06:17 every day on GitHub Actions. If one government site is down, it keeps that source's last good data and says so on the site instead of failing." |
| 2:20 | Board memo PDF, page 1 then page 2 | "And the handover: a two-page board memo with the ask, an impact range with every assumption shown, and the risks. The ask is an eight-week pilot in two regions before anyone changes territories." |
| 2:35 | README results table | "Every number here comes from a run, and the README shows how to reproduce each one." |

**Before recording:** run `npm run dev` or use the live site, clear the site's local storage so no decisions are
pre-recorded, and have the MCP smoke test ready (`cd mcp && npm run smoke`) or a client already connected.
