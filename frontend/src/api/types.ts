export type RiskBucket = 'trusted' | 'suspicious' | 'high_risk'

export interface ArticleListItem {
  id: number
  url: string
  title: string
  source: string
  published_at: string | null
  ingested_at: string
  preview: string
  fake_score?: number | null
  bucket?: RiskBucket | string | null
  image_url?: string | null
}

export interface ArticleExtractionEvent {
  event_type: string | null
  locations: string[]
  dates: string[]
  participants: string[]
  claims: string[]
}

export interface ArticleExtraction {
  model: string | null
  events: ArticleExtractionEvent[]
}

export interface ArticleScore {
  fake_score: number
  bucket: RiskBucket | string
  reasons: string[]
  components: Record<string, unknown>
  updated_at: string | null
}

export interface ArticleDetailResponse {
  id: number
  url: string
  title: string
  content: string
  source: string
  published_at: string | null
  ingested_at: string
  lang: string
  raw_meta: unknown
  extraction: ArticleExtraction
  score: ArticleScore | null
}

export interface RelatedArticle {
  id: number
  url: string
  title: string
  source: string
  published_at: string | null
  similarity: number
  matched_event_type: boolean
  matched_locations: string[]
  location_overlap: number
  bucket?: RiskBucket | string | null
  fake_score?: number | null
}

export interface MapStatsItem {
  country: string
  trusted: number
  suspicious: number
  high_risk: number
  total: number
}

export interface MapStatsResponse {
  items: MapStatsItem[]
  updated_at: string
}

export interface CompareItem {
  id: number
  url: string
  title: string
  source: string
  published_at: string | null
  extraction: ArticleExtraction
  score: ArticleScore | null
}

export interface CompareRankingItem {
  article_id: number
  title: string
  fake_score: number
  risk_level?: string | null
}

export interface CompareResponse {
  ids: number[]
  items: CompareItem[]
  updated_at: string
  same_event?: boolean
  differences?: string[]
  conflicts?: string[]
  ranking?: CompareRankingItem[]
}

export interface ArticleContentResponse {
  id: number
  url: string
  title: string
  content: string
  source: string
  published_at: string | null
}

export interface AnalyzeResponse {
  article_id: number
  summary: string
  fake_score: number
  risk_level: string
  reasons: string[]
  events: ArticleExtractionEvent[]
  related: Array<{
    id: number
    url: string
    title: string
    source: string
    fake_score?: number | null
    risk_level?: string | null
  }>
  semantic: {
    sentiment: string
    exaggeration: string
    inflammatory_language: string
    semantic_hype_score: number
  }
  url: string
  title: string
}

export interface WorkflowNode {
  id: string
  label: string
  kind: string
  description: string
}

export interface WorkflowEdge {
  from_id: string
  to_id: string
}

export interface WorkflowDefinition {
  id: string
  name: string
  nodes: WorkflowNode[]
  edges: WorkflowEdge[]
  updated_at: string
}

export interface WorkflowTraceStep {
  node_id: string
  label: string
  status: string
  duration_ms: number
  output: Record<string, unknown>
}

export interface WorkflowRunResponse {
  workflow_id: string
  article_id: number
  trace: WorkflowTraceStep[]
  updated_at: string
}

export interface DashboardSummary {
  updated_at: string
  edge_nodes: {
    node_id: string
    online: boolean
    last_seen: string | null
    alerts_today: number
    processed_today: number
  }[]
  geo_map: { country: string; count: number; avg_fake_score_100: number }[]
  risk_trend: { date: string; avg_fake_score_100: number; count: number }[]
  hotspot_series: { topic: string; points: { week: string; count: number }[] }[]
  media_rank: { source: string; avg_fake_score_100: number; count: number }[]
  trust_vs_risk: { source: string; trust: number; avg_risk_100: number; count: number }[]
  semantic_pie: { name: string; value: number }[]
  consistency_hist: { bins: string[]; counts: number[] }
  word_cloud: { text: string; count: number }[]
  high_risk_list: { id: number; title: string; url: string; source: string; fake_score: number; bucket: string }[]
  propagation: { nodes: string[]; edges: { from: string; to: string; weight: number }[] }
  ai_summary: string
  ai_advice: string[]
}
