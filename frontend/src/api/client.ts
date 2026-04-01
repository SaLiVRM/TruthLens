import type {
  AnalyzeResponse,
  ArticleContentResponse,
  ArticleDetailResponse,
  ArticleListItem,
  CompareResponse,
  DashboardSummary,
  MapStatsResponse,
  RelatedArticle,
  WorkflowDefinition,
  WorkflowRunResponse,
} from './types'
import { getToken } from '../auth'

const defaultBase = 'http://127.0.0.1:8089'
const API_BASE_URL: string =
  (import.meta as any).env?.VITE_API_BASE_URL?.toString() || defaultBase

function buildUrl(path: string, params?: Record<string, string | number | undefined | null>) {
  const url = new URL(path, API_BASE_URL)
  if (params) {
    for (const [k, v] of Object.entries(params)) {
      if (v === undefined || v === null || v === '') continue
      url.searchParams.set(k, String(v))
    }
  }
  return url.toString()
}

function withAuthHeaders(init?: RequestInit): RequestInit {
  const t = getToken()
  const headers = new Headers(init?.headers)
  if (t) headers.set('Authorization', `Bearer ${t}`)
  if (init?.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  return { ...init, headers }
}

async function apiFetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, withAuthHeaders(init))
  const text = await res.text()
  if (!res.ok) {
    // 后端偶发返回 text/plain；这里把它作为 detail 抛出，便于前端展示
    throw new Error(`HTTP ${res.status}: ${text}`)
  }
  return text ? (JSON.parse(text) as T) : ({} as T)
}

export async function getHealth() {
  return apiFetchJson<{ ok: boolean; database: boolean }>(buildUrl('/health'))
}

export async function listArticles(params: {
  page: number
  page_size: number
  risk?: string
  from?: string
  to?: string
  q?: string
}): Promise<{ page: number; page_size: number; total: number; items: ArticleListItem[] }> {
  return apiFetchJson(buildUrl('/api/articles', params))
}

export async function getArticle(id: number): Promise<ArticleDetailResponse> {
  return apiFetchJson(buildUrl(`/api/articles/${id}`))
}

export async function getArticleContent(id: number): Promise<ArticleContentResponse> {
  return apiFetchJson(buildUrl(`/api/articles/${id}/content`))
}

export async function analyzeArticle(body: { url?: string; text?: string }): Promise<AnalyzeResponse> {
  return apiFetchJson(buildUrl('/api/analyze'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export async function extractArticle(id: number) {
  return apiFetchJson(buildUrl(`/api/articles/${id}/extract`), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({}),
  })
}

export async function scoreArticle(id: number) {
  return apiFetchJson(buildUrl(`/api/articles/${id}/score`), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({}),
  })
}

export async function reanalyzeArticle(id: number) {
  return apiFetchJson(buildUrl(`/api/articles/${id}/reanalyze`), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({}),
  })
}

export async function getRelated(id: number): Promise<{ article_id: number; related: RelatedArticle[] }> {
  return apiFetchJson(buildUrl(`/api/articles/${id}/related`))
}

export async function compare(ids: number[]): Promise<CompareResponse> {
  return apiFetchJson(buildUrl('/api/compare', { ids: ids.join(',') }))
}

export async function compareByItems(items: string[]): Promise<CompareResponse> {
  return apiFetchJson(buildUrl('/api/compare'), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ items }),
  })
}

export async function statsMap(params?: { risk?: string; from?: string; to?: string; q?: string }) {
  return apiFetchJson<MapStatsResponse>(buildUrl('/api/stats/map', params))
}

export async function getWorkflowDefinition() {
  return apiFetchJson<WorkflowDefinition>(buildUrl('/api/workflow/article-analysis/definition'))
}

export async function runWorkflowForArticle(articleId: number) {
  return apiFetchJson<WorkflowRunResponse>(buildUrl(`/api/workflow/article-analysis/run/${articleId}`), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({}),
  })
}

export async function registerUser(username: string, password: string) {
  return apiFetchJson<{ access_token: string; token_type: string; user_id: number; username: string }>(
    buildUrl('/api/user/register'),
    { method: 'POST', body: JSON.stringify({ username, password }) },
  )
}

export async function loginUser(username: string, password: string) {
  return apiFetchJson<{ access_token: string; token_type: string; user_id: number; username: string }>(
    buildUrl('/api/user/login'),
    { method: 'POST', body: JSON.stringify({ username, password }) },
  )
}

export async function getMe() {
  return apiFetchJson<{ id: number; username: string; created_at: string | null }>(buildUrl('/api/user/me'))
}

export async function getUserHistory() {
  return apiFetchJson<{
    items: {
      article_id: number
      title: string
      url: string
      source: string
      viewed_at: string | null
    }[]
  }>(buildUrl('/api/user/history'))
}

export async function getUserFavorites() {
  return apiFetchJson<{
    items: {
      article_id: number
      title: string
      url: string
      source: string
      favorited_at: string | null
    }[]
  }>(buildUrl('/api/user/favorites'))
}

export async function getUserAnalysis() {
  return apiFetchJson<{
    items: { id: number; input_text: string | null; result: unknown; created_at: string | null }[]
  }>(buildUrl('/api/user/analysis'))
}

export async function postUserHistory(articleId: number) {
  return apiFetchJson<{ ok: boolean }>(buildUrl('/api/user/history'), {
    method: 'POST',
    body: JSON.stringify({ article_id: articleId }),
  })
}

export async function postUserFavorite(articleId: number) {
  return apiFetchJson<{ ok: boolean }>(buildUrl('/api/user/favorites'), {
    method: 'POST',
    body: JSON.stringify({ article_id: articleId }),
  })
}

export async function deleteUserFavorite(articleId: number) {
  return apiFetchJson<{ ok: boolean }>(buildUrl(`/api/user/favorites/${articleId}`), { method: 'DELETE' })
}

export async function getDashboardSummary() {
  return apiFetchJson<DashboardSummary>(buildUrl('/api/dashboard/summary'))
}

export async function getDashboardConfig() {
  return apiFetchJson<{ config: Record<string, boolean> }>(buildUrl('/api/dashboard/config'))
}

export async function putDashboardConfig(config: Record<string, boolean>) {
  return apiFetchJson<{ config: Record<string, boolean> }>(buildUrl('/api/dashboard/config'), {
    method: 'PUT',
    body: JSON.stringify({ config }),
  })
}

