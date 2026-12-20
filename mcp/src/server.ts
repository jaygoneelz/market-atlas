import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { McpServer } from '@modelcontextprotocol/sdk/server/mcp.js'
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js'
import { z } from 'zod'
import type { Dataset } from '../../app/src/lib/types'
import { account, buyerDataHealth, explainScore, findMustWin, proposedActions, repPriorities, searchOpportunities, summary, territory, ToolInputError } from './tools'

const here = fileURLToPath(new URL('.', import.meta.url))
const dataDir = process.env.MARKET_ATLAS_DATA ?? resolve(here, '../../app/public/data')
const FILES = ['summary', 'opportunities', 'territories', 'reps', 'proposals', 'audit', 'health', 'winners'] as const

let cached: Dataset | null = null
function data(): Dataset {
  cached ??= Object.fromEntries(FILES.map((f) => [f, JSON.parse(readFileSync(resolve(dataDir, `${f}.json`), 'utf8'))])) as unknown as Dataset
  return cached
}

function respond(run: () => unknown) {
  try {
    return { content: [{ type: 'text' as const, text: JSON.stringify(run(), null, 2) }] }
  } catch (e) {
    const message = e instanceof ToolInputError || e instanceof Error ? e.message : String(e)
    return { content: [{ type: 'text' as const, text: message }], isError: true }
  }
}

const readOnly = { readOnlyHint: true, openWorldHint: false }
const place = z.string().optional().describe('A postcode area ("M"), town ("Manchester") or region ("North West")')
const limit = z.number().int().min(1).max(100).optional()

const server = new McpServer({ name: 'market-atlas', version: '1.0.0' })

server.registerTool(
  'summary',
  { title: 'Snapshot summary', description: 'Headline figures for the current snapshot: notice window, projects, market potential, must-win share, CRM coverage, matching accuracy, territory imbalance and proposal counts.', annotations: readOnly },
  () => respond(() => summary(data())),
)

server.registerTool(
  'find_must_win',
  {
    title: 'Find must-win opportunities',
    description: 'Must-win opportunities (the smallest set holding half of total score), optionally in a place and optionally only where the winning company has no CRM contact. Set scope "all" to search every scored opportunity.',
    inputSchema: {
      place,
      without_crm_contact: z.boolean().optional().describe('Only awards whose winner is not in the CRM or has no contacts'),
      scope: z.enum(['must_win', 'all']).optional(),
      limit,
    },
    annotations: readOnly,
  },
  (a) => respond(() => findMustWin(data(), { place: a.place, withoutCrmContact: a.without_crm_contact, scope: a.scope, limit: a.limit })),
)

server.registerTool(
  'search_opportunities',
  {
    title: 'Search opportunities',
    description: 'Search scored awards and tenders not yet awarded by text (title, buyer, winner), place, product line or kind, highest score first.',
    inputSchema: {
      query: z.string().optional(),
      place,
      product_line: z.enum(['roofing_cladding', 'drainage_groundworks', 'insulation', 'concrete_aggregates', 'timber_joinery']).optional(),
      kind: z.enum(['award', 'tender']).optional(),
      limit,
    },
    annotations: readOnly,
  },
  (a) => respond(() => searchOpportunities(data(), { query: a.query, place: a.place, productLine: a.product_line, kind: a.kind, limit: a.limit })),
)

server.registerTool(
  'account',
  { title: 'Look up an account', description: 'An award-winning company by name or Companies House number: awards, attributed value, CRM status and its opportunities.', inputSchema: { company: z.string() }, annotations: readOnly },
  (a) => respond(() => account(data(), a)),
)

server.registerTool(
  'territory',
  { title: 'Territory potential', description: 'Market potential, headcount and proposed headcount for a territory id ("TLD-01") or every territory in a region or place.', inputSchema: { territory: z.string().optional(), region: z.string().optional() }, annotations: readOnly },
  (a) => respond(() => territory(data(), a)),
)

server.registerTool(
  'rep_priorities',
  { title: "A rep's weekly priorities", description: "A rep's up-to-10 priority items for the week, by rep id or name.", inputSchema: { rep: z.string() }, annotations: readOnly },
  (a) => respond(() => repPriorities(data(), a)),
)

server.registerTool(
  'proposed_actions',
  {
    title: 'Proposed actions',
    description: "The agent's proposals by status (pending by default) and optionally by rep. Read-only: it cannot approve or reject.",
    inputSchema: { status: z.enum(['pending', 'approved', 'rejected', 'expired', 'all']).optional(), rep: z.string().optional(), limit },
    annotations: readOnly,
  },
  (a) => respond(() => proposedActions(data(), a)),
)

server.registerTool(
  'buyer_data_health',
  { title: 'Buyer data health', description: "How complete each buyer's published notices are, lowest first, optionally filtered by buyer name.", inputSchema: { buyer: z.string().optional(), limit }, annotations: readOnly },
  (a) => respond(() => buyerDataHealth(data(), a)),
)

server.registerTool(
  'explain_score',
  { title: 'Explain a score', description: 'Breaks one opportunity\'s score into value, materials share, p(win) and relevance.', inputSchema: { opportunity: z.string().describe('opp_key from another tool, or an OCID') }, annotations: readOnly },
  (a) => respond(() => explainScore(data(), a)),
)

await server.connect(new StdioServerTransport())
