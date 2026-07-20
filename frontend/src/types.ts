export type Account = { id: string; name: string; type: string; active: boolean; version: number }
export type Category = { id: string; name: string; active: boolean; version: number }
export type Transaction = {
  id: string
  account_id: string
  date: string
  description?: string
  original_description?: string
  merchant_key: string
  amount_clp: number
  direction: 'expense' | 'income'
  category_id: string | null
  confidence_bp: number
  source: string
  status: string
  version: number
}
export type Dashboard = {
  month: string
  spent_clp: number
  income_clp: number
  available_clp: number
  consumed_bp: number
  projected_clp: number | null
  alert: string | null
  stale: boolean
  data_through: string | null
  categories: { category: string; spent_clp: number }[]
  comparison: { total_delta_clp: number; contributions: { category: string; delta_clp: number }[] } | null
  budget: { total_limit_clp: number; version: number }
}
export type ReviewQueue = {
  transactions: Transaction[]
  duplicate_candidates: { id: string; transaction_a_id: string; transaction_b_id: string; status: string; version: number }[]
  transfer_candidates: { id: string; debit_transaction_id: string; credit_transaction_id: string; status: string; version: number }[]
  subscription_candidates: Subscription[]
}
export type Subscription = {
  id: string
  merchant_key: string
  cadence: string
  expected_amount_clp: number
  status: string
  last_reviewed_at: string | null
  next_review_at: string | null
  version: number
}
export type ActionItem = {
  id: string
  type: string
  title: string
  reason_code: string
  saving_type: string | null
  saving_amount_clp: number | null
  status: string
  snoozed_until: string | null
  version: number
}
