export type SourceStatus = { last_ok: string | null; stale: boolean; note: string | null; new_notices: number }

export type Summary = {
  generated_at: string
  window: [string, string]
  synthetic_note: string
  sources: { fts: SourceStatus; cf: SourceStatus; counts?: Record<string, number> }
  projects: number
  opportunities: number
  market_potential_gbp: number
  must_win: { count: number; score_share: number }
  coverage: { winners: number; in_crm: number; crm_as_of?: string }
  match_eval: { suppliers: number; auto_correct: number; auto_links: number }
  rebalance: Record<'max_min_potential_per_rep' | 'gini_potential_per_rep' | 'reps_moved', { before: number; after: number }>
  impact: { metric: string; cautious: number; central: number; optimistic: number }[]
  proposals: Record<'pending' | 'approved' | 'rejected' | 'expired', number>
  audit_entries: number
  regions: Record<string, string>
}

export type Opportunity = {
  opp_key: string
  kind: 'award' | 'tender'
  ocid: string
  company_number: string | null
  company_name: string | null
  in_crm: boolean
  title: string
  buyer_name: string
  itl1: string | null
  postcode_area: string | null
  best_product_line: string | null
  value_gbp: number
  value_status: 'reported' | 'estimated'
  is_framework: boolean
  value_check: boolean
  p_win: number
  relevance: number
  score: number
  market_potential_gbp: number
  match_confidence: number | null
  notice_url: string | null
  tender_deadline: string | null
  crm_contacts: number
  must_win_rank: number | null
}

export type Territory = {
  territory_id: string
  itl1: string
  rep_count: number
  market_potential_gbp: number
  opportunities: number
  proposed_reps: number
  per_rep_now: number
  per_rep_proposed: number
}

export type Territories = { territories: Territory[]; areas: { postcode_area: string; territory_id: string }[]; area_names: Record<string, string> }

export type Rep = { rep_id: string; name: string; territory_id: string; selling_hours_per_week: number }
export type RepItem = { rep_id: string; priority: number; must_win: boolean; why: string; opp_key: string; action: string }
export type Reps = { reps: Rep[]; items: RepItem[] }

export type Decision = { decision: 'approve' | 'reject'; reason: string; by: string; at: string; seq: number }

export type Proposal = {
  id: string
  rule: 'contact_winner' | 'create_account' | 'brief_tender'
  text: string
  flags: string[]
  kind: 'award' | 'tender'
  ocid: string
  company_number: string | null
  company_name: string | null
  title: string
  buyer_name: string
  itl1: string | null
  product_line: string | null
  rep_id: string | null
  rep_name: string | null
  territory_id: string | null
  created_at: string
  expires_at: string
  status: 'pending' | 'approved' | 'rejected' | 'expired'
  decision?: Decision
  evidence: {
    notice_url: string | null
    value_gbp: number
    value_status: string
    market_potential_gbp: number
    p_win: number
    relevance: number
    score: number
    match_confidence: number | null
  }
}

export type AuditEntry = {
  seq: number
  at: string
  proposal_id: string
  proposal_hash: string
  decision: 'approve' | 'reject'
  reason: string
  by: string
  prev_hash: string
  hash: string
}

export type BuyerHealth = {
  buyer_name: string
  notices: number
  awarded: number
  share_with_value: number | null
  share_located: number | null
  share_suppliers_with_id: number | null
  median_publication_lag_days: number | null
  tenders_overdue_award: number
  data_health_score: number | null
}

export type Winner = {
  company_number: string
  name: string
  postcode: string | null
  itl1: string | null
  awards: number
  awarded_value_gbp: number | null
  in_crm: boolean
}

export type Dataset = {
  summary: Summary
  opportunities: Opportunity[]
  territories: Territories
  reps: Reps
  proposals: Proposal[]
  audit: AuditEntry[]
  health: BuyerHealth[]
  winners: Winner[]
}
