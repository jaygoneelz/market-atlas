import type { Dataset, Opportunity, Proposal } from '../../app/src/lib/types'

export class ToolInputError extends Error {}

const SYNTHETIC = 'CRM fields (in_crm, crm_contacts, p_win, reps, territories, proposals) come from a synthetic CRM for a fictional supplier.'

const round = (v: number | null | undefined, dp = 0) => (v == null ? null : Math.round(v * 10 ** dp) / 10 ** dp)

function brief(o: Opportunity) {
  return {
    opp_key: o.opp_key,
    kind: o.kind,
    title: o.title,
    buyer: o.buyer_name,
    winner: o.company_name,
    winner_in_crm: o.kind === 'award' ? o.in_crm : null,
    crm_contacts: o.kind === 'award' ? o.crm_contacts : null,
    region: o.itl1,
    postcode_area: o.postcode_area,
    product_line: o.best_product_line,
    value_gbp: round(o.value_gbp),
    value_status: o.value_status,
    flags: [o.is_framework && 'framework value', o.value_check && 'confirm scope'].filter(Boolean),
    p_win: round(o.p_win, 3),
    score_gbp: round(o.score),
    must_win_rank: o.must_win_rank,
    notice_url: o.notice_url,
  }
}

/** Resolves a place the way a person types it: a postcode area ("M"), a town ("Manchester") or a region ("North West"). */
export function resolvePlace(data: Dataset, place: string): { areas: Set<string>; regions: Set<string>; label: string } {
  const q = place.trim().toLowerCase()
  if (!q) throw new ToolInputError('place is empty')
  const regions = new Set(
    Object.entries(data.summary.regions)
      .filter(([code, name]) => code.toLowerCase() === q || name.toLowerCase() === q || name.toLowerCase().startsWith(q))
      .map(([code]) => code),
  )
  const areas = new Set(
    Object.entries(data.territories.area_names)
      .filter(([area, town]) => area.toLowerCase() === q || town.toLowerCase() === q)
      .map(([area]) => area),
  )
  if (!areas.size && !regions.size) {
    throw new ToolInputError(`"${place}" isn't a postcode area, town or region I know. Try a postcode area like "M" or a region like "North West".`)
  }
  const label = [...areas].map((a) => `${a} (${data.territories.area_names[a]})`).concat([...regions].map((r) => data.summary.regions[r]!)).join(', ')
  return { areas, regions, label }
}

function inPlace(o: Opportunity, p: { areas: Set<string>; regions: Set<string> }) {
  // a named town or postcode area is matched on the project's postcode; a region on its region
  if (p.areas.size) return o.postcode_area != null && p.areas.has(o.postcode_area)
  return o.itl1 != null && p.regions.has(o.itl1)
}

export function summary(data: Dataset) {
  const s = data.summary
  return {
    notice_window: s.window,
    snapshot_built: s.generated_at,
    projects: s.projects,
    opportunities: s.opportunities,
    market_potential_gbp: round(s.market_potential_gbp),
    must_win: { count: s.must_win.count, share_of_score: round(s.must_win.score_share, 3) },
    award_winners_in_crm: s.coverage,
    supplier_matching_test: s.match_eval,
    territory_imbalance: s.rebalance,
    proposals: s.proposals,
    sources: s.sources,
    note: s.synthetic_note,
  }
}

type MustWinArgs = { place?: string; withoutCrmContact?: boolean; scope?: 'must_win' | 'all'; limit?: number }

function mustWinRows(data: Dataset, args: MustWinArgs, scope: 'must_win' | 'all') {
  const place = args.place ? resolvePlace(data, args.place) : null
  let rows = data.opportunities.filter((o) => (scope === 'all' || o.must_win_rank != null) && (!place || inPlace(o, place)))
  if (args.withoutCrmContact) rows = rows.filter((o) => o.kind === 'award' && (!o.in_crm || o.crm_contacts === 0))
  return { rows, place }
}

export function findMustWin(data: Dataset, args: MustWinArgs) {
  const limit = Math.min(Math.max(args.limit ?? 20, 1), 100)
  const scope = args.scope ?? 'must_win'
  const { rows, place } = mustWinRows(data, args, scope)
  const result = {
    place: place?.label ?? 'anywhere',
    scope,
    without_crm_contact: !!args.withoutCrmContact,
    matches: rows.length,
    items: rows.slice(0, limit).map(brief),
    note: `${SYNTHETIC} "No CRM contact" means the winning company isn't in that CRM or has no contacts recorded; tenders not yet awarded have no winner, so they are left out of that filter.`,
  }
  if (!rows.length && scope === 'must_win') {
    const wider = mustWinRows(data, args, 'all').rows.slice(0, 5).map(brief)
    return { ...result, nearest_outside_must_win: wider, explanation: `None of the ${data.summary.must_win.count} must-win items match; these are the highest-scoring items that do.` }
  }
  return result
}

export function searchOpportunities(data: Dataset, args: { query?: string; place?: string; productLine?: string; kind?: 'award' | 'tender'; limit?: number }) {
  const limit = Math.min(Math.max(args.limit ?? 20, 1), 100)
  const q = args.query?.trim().toLowerCase()
  const place = args.place ? resolvePlace(data, args.place) : null
  const rows = data.opportunities.filter(
    (o) =>
      (!q || o.title.toLowerCase().includes(q) || o.buyer_name.toLowerCase().includes(q) || (o.company_name ?? '').toLowerCase().includes(q)) &&
      (!place || inPlace(o, place)) &&
      (!args.productLine || o.best_product_line === args.productLine) &&
      (!args.kind || o.kind === args.kind),
  )
  return { matches: rows.length, items: rows.slice(0, limit).map(brief), place: place?.label ?? 'anywhere', note: SYNTHETIC }
}

export function account(data: Dataset, args: { company: string }) {
  const q = args.company.trim().toLowerCase()
  if (!q) throw new ToolInputError('company is empty')
  const hits = data.winners.filter((w) => w.company_number.toLowerCase() === q || w.name.toLowerCase().includes(q))
  if (!hits.length) return { matches: 0, note: 'No award winner in this window matches that name or company number.' }
  return {
    matches: hits.length,
    accounts: hits.slice(0, 5).map((w) => ({
      company_number: w.company_number,
      name: w.name,
      postcode: w.postcode,
      region: w.itl1 ? data.summary.regions[w.itl1] : null,
      awards: w.awards,
      attributed_value_gbp: round(w.awarded_value_gbp),
      in_crm: w.in_crm,
      opportunities: data.opportunities.filter((o) => o.company_number === w.company_number).map(brief),
    })),
    note: SYNTHETIC,
  }
}

export function territory(data: Dataset, args: { territory?: string; region?: string }) {
  const t = data.territories
  let rows = t.territories
  if (args.territory) rows = rows.filter((r) => r.territory_id.toLowerCase() === args.territory!.trim().toLowerCase())
  if (args.region) {
    const p = resolvePlace(data, args.region)
    const regions = p.regions.size ? p.regions : new Set(t.territories.filter((r) => t.areas.some((a) => p.areas.has(a.postcode_area) && a.territory_id === r.territory_id)).map((r) => r.itl1))
    rows = rows.filter((r) => regions.has(r.itl1))
  }
  if (!rows.length) throw new ToolInputError('No territory matches. Territory ids look like "TLD-01".')
  return {
    territories: rows.map((r) => ({
      ...r,
      market_potential_gbp: round(r.market_potential_gbp),
      per_rep_now: round(r.per_rep_now),
      per_rep_proposed: round(r.per_rep_proposed),
      opportunities: round(r.opportunities, 1),
      postcode_areas: t.areas.filter((a) => a.territory_id === r.territory_id).map((a) => a.postcode_area),
    })),
    rebalance: data.summary.rebalance,
    note: `${SYNTHETIC} Potential is from real notices; headcount and the rebalance are for the fictional supplier.`,
  }
}

export function repPriorities(data: Dataset, args: { rep: string }) {
  const q = args.rep.trim().toLowerCase()
  const reps = data.reps.reps.filter((r) => r.rep_id.toLowerCase() === q || r.name.toLowerCase().includes(q))
  if (!reps.length) throw new ToolInputError(`No rep matches "${args.rep}". Rep ids look like "R0042".`)
  const opps = new Map(data.opportunities.map((o) => [o.opp_key, o]))
  return {
    reps: reps.slice(0, 3).map((r) => ({
      ...r,
      priorities: data.reps.items
        .filter((i) => i.rep_id === r.rep_id)
        .map((i) => ({ priority: i.priority, must_win: i.must_win, action: i.action, assigned_by: i.why, ...brief(opps.get(i.opp_key)!) })),
    })),
    note: SYNTHETIC,
  }
}

export function proposedActions(data: Dataset, args: { status?: Proposal['status'] | 'all'; rep?: string; limit?: number }) {
  const limit = Math.min(Math.max(args.limit ?? 20, 1), 100)
  const status = args.status ?? 'pending'
  const rep = args.rep?.trim().toLowerCase()
  const rows = data.proposals.filter(
    (p) => (status === 'all' || p.status === status) && (!rep || p.rep_id?.toLowerCase() === rep || (p.rep_name ?? '').toLowerCase().includes(rep)),
  )
  return {
    status,
    matches: rows.length,
    proposals: rows.slice(0, limit).map((p) => ({
      id: p.id,
      rule: p.rule,
      text: p.text,
      flags: p.flags,
      rep: p.rep_name,
      status: p.status,
      decision: p.decision ?? null,
      expires_at: p.expires_at,
      evidence: p.evidence,
    })),
    note: `${SYNTHETIC} This server is read-only: decisions are recorded with "python -m atlas.agent.audit <id> approve|reject".`,
  }
}

export function buyerDataHealth(data: Dataset, args: { buyer?: string; limit?: number }) {
  const limit = Math.min(Math.max(args.limit ?? 10, 1), 100)
  const q = args.buyer?.trim().toLowerCase()
  const rows = data.health.filter((b) => !q || b.buyer_name.toLowerCase().includes(q))
  return {
    matches: rows.length,
    buyers: rows.slice(0, limit),
    note: 'Share of each buyer\'s notices with a value, a placeable region and suppliers with a Companies House number, in this window. Lowest scores first. Measures what was published, not how well a buyer runs procurement.',
  }
}

export function explainScore(data: Dataset, args: { opportunity: string }) {
  const q = args.opportunity.trim()
  const o = data.opportunities.find((x) => x.opp_key === q || x.ocid === q)
  if (!o) throw new ToolInputError(`No opportunity "${q}". Pass an opp_key from another tool's result, or an OCID.`)
  const materialsShare = o.market_potential_gbp / (o.value_gbp * o.relevance)
  return {
    title: o.title,
    formula: 'score = value x materials_share x p_win x relevance',
    value_gbp: round(o.value_gbp),
    value_status: o.value_status,
    framework_value_counted_at_a_quarter: o.is_framework,
    materials_share: round(materialsShare, 3),
    relevance: o.relevance,
    product_line: o.best_product_line,
    p_win: round(o.p_win, 4),
    p_win_basis: o.kind === 'tender' ? 'base win rate x tender-stage factor (no winner yet)' : o.in_crm ? "win rate for the account's CRM relationship tier" : 'win rate for accounts with no relationship x not-in-CRM factor',
    score_gbp: round(o.score),
    must_win_rank: o.must_win_rank,
    notice_url: o.notice_url,
    note: `${SYNTHETIC} Every assumption is listed in docs/decision-pack.md.`,
  }
}
