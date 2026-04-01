<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import type { RelatedArticle, WorkflowRunResponse } from '../api/types'
import {
  getArticle,
  getArticleContent,
  getRelated,
  postUserFavorite,
  postUserHistory,
  reanalyzeArticle,
  runWorkflowForArticle,
} from '../api/client'
import { getToken } from '../auth'
import RiskBadge from '../components/RiskBadge.vue'

const route = useRoute()
const router = useRouter()

const articleId = Number(route.params.id)

const loading = ref(false)
const err = ref<string | null>(null)

const article = ref<any>(null)
const contentBlock = ref<{ content: string; title: string; url: string } | null>(null)
const related = ref<RelatedArticle[]>([])

const contentLoading = ref(false)

const reanalyzing = ref(false)
const favoriting = ref(false)
const favorited = ref(false)
const showWorkflow = ref(false)
const workflowLoading = ref(false)
const workflowTrace = ref<WorkflowRunResponse | null>(null)
const workflowErr = ref<string | null>(null)

const summaryText = computed(() => {
  const evs = article.value?.extraction?.events || []
  const claims = evs[0]?.claims || []
  if (claims?.length) return claims.slice(0, 3).join(' ')
  const c = (contentBlock.value?.content || article.value?.content || '').trim()
  if (!c) return article.value?.title || ''
  const one = c.replace(/\s+/g, ' ')
  return one.slice(0, 420) + (one.length > 420 ? '…' : '')
})

const semanticPanel = computed(() => {
  const comp = article.value?.score?.components || {}
  const S = Number(comp.semantic_hype ?? 0.5)
  const hypeLevel = S >= 0.65 ? '高' : S >= 0.5 ? '中' : '低'
  return {
    sentiment: '中性（MVP）',
    exaggeration: hypeLevel,
    inflammatory: S >= 0.65 ? '偏高' : '低',
    s: S,
  }
})

const fakeScore100 = computed(() => {
  const fs = article.value?.score?.fake_score
  if (fs == null) return null
  return Math.round(Math.min(100, Math.max(0, Number(fs) * 100)))
})

const canOpenSource = computed(() => {
  const u = (contentBlock.value?.url || article.value?.url || '').trim()
  return u.startsWith('http://') || u.startsWith('https://')
})

async function refresh() {
  loading.value = true
  err.value = null
  try {
    const [res, rel] = await Promise.all([getArticle(articleId), getRelated(articleId)])
    article.value = res
    related.value = rel.related || []
    workflowTrace.value = null
    workflowErr.value = null
  } catch (e: any) {
    err.value = e?.message || '请求失败'
  } finally {
    loading.value = false
  }
}

async function loadContentOnly() {
  contentLoading.value = true
  try {
    const c = await getArticleContent(articleId)
    contentBlock.value = { content: c.content, title: c.title, url: c.url }
  } catch {
    contentBlock.value = null
  } finally {
    contentLoading.value = false
  }
}

async function onReanalyze() {
  reanalyzing.value = true
  try {
    await reanalyzeArticle(articleId)
    await Promise.all([refresh(), loadContentOnly()])
  } finally {
    reanalyzing.value = false
  }
}

async function toggleWorkflow() {
  showWorkflow.value = !showWorkflow.value
  if (!showWorkflow.value || workflowTrace.value) return
  workflowLoading.value = true
  workflowErr.value = null
  try {
    workflowTrace.value = await runWorkflowForArticle(articleId)
  } catch (e: any) {
    workflowErr.value = e?.message || '工作流执行失败'
  } finally {
    workflowLoading.value = false
  }
}

function openSource() {
  const u = contentBlock.value?.url || article.value?.url
  if (u && u.startsWith('http')) window.open(u, '_blank', 'noopener,noreferrer')
}

async function onFavorite() {
  if (!getToken()) return
  favoriting.value = true
  try {
    await postUserFavorite(articleId)
    favorited.value = true
  } catch {
    /* ignore */
  } finally {
    favoriting.value = false
  }
}

onMounted(async () => {
  await Promise.all([refresh(), loadContentOnly()])
  if (getToken()) {
    postUserHistory(articleId).catch(() => {})
  }
})
</script>

<template>
  <div class="page">
    <button class="btnGhost" @click="router.push({ name: 'home' })">返回</button>

    <section class="card hero">
      <div class="heroTitle">{{ article?.title || contentBlock?.title || '…' }}</div>
      <div class="heroMeta">
        <span class="metaItem">来源：{{ article?.source || '-' }}</span>
        <span class="metaItem">发布时间：{{ article?.published_at || '-' }}</span>
        <RiskBadge v-if="article?.score?.bucket" :bucket="article?.score?.bucket" />
      </div>
      <div class="actionsRow">
        <button class="btnPrimary" :disabled="reanalyzing || loading" @click="onReanalyze">
          {{ reanalyzing ? '重算中…' : '重新抽取并评分' }}
        </button>
        <button
          v-if="getToken()"
          type="button"
          class="btnSecondary"
          :disabled="favoriting || favorited"
          @click="onFavorite"
        >
          {{ favorited ? '已收藏' : '收藏' }}
        </button>
      </div>
    </section>

    <div v-if="err" class="card error">{{ err }}</div>

    <div class="split">
      <section class="card col left">
        <div class="sectionTitle">新闻正文</div>
        <div v-if="loading || contentLoading" class="loading">加载正文…</div>
        <div v-else class="bodyText">
          {{ contentBlock?.content || article?.content || '暂无正文' }}
        </div>
        <div class="linkRow">
          <button type="button" class="btnLink" :disabled="!canOpenSource" @click="openSource">
            原文链接
          </button>
        </div>
      </section>

      <section class="card col right">
        <div class="sectionTitle">AI 摘要</div>
        <div class="summary">{{ summaryText || '—' }}</div>

        <div class="sectionTitle rowTitle">
          FakeScore
          <RiskBadge v-if="article?.score?.bucket" :bucket="article?.score?.bucket" />
        </div>
        <div v-if="fakeScore100 != null" class="scoreBig">{{ fakeScore100 }}<span class="unit">/100</span></div>
        <div v-else class="muted">尚未评分（请重算）</div>

        <div class="sectionTitle">风险解释</div>
        <ul v-if="article?.score?.reasons?.length" class="reasons">
          <li v-for="(r, i) in article.score.reasons" :key="i">{{ r }}</li>
        </ul>
        <div v-else class="muted">—</div>

        <div class="sectionTitle">语义分析（情绪 / 夸张 / 煽动）</div>
        <div class="semGrid">
          <div class="semItem"><span class="sk">情绪倾向</span>{{ semanticPanel.sentiment }}</div>
          <div class="semItem"><span class="sk">夸张程度</span>{{ semanticPanel.exaggeration }}</div>
          <div class="semItem"><span class="sk">煽动性措辞</span>{{ semanticPanel.inflammatory }}</div>
        </div>

        <div class="sectionTitle">相关推荐</div>
        <div v-if="!related.length" class="muted">暂无相关候选</div>
        <div v-else class="relMini">
          <div
            v-for="r in related"
            :key="r.id"
            class="relRow"
            role="button"
            tabindex="0"
            @click="router.push({ name: 'article', params: { id: r.id } })"
          >
            <span class="relT">{{ r.title }}</span>
            <RiskBadge v-if="r.bucket" class="relB" :bucket="r.bucket" />
          </div>
        </div>

        <div class="wfToggle">
          <button type="button" class="btnGhost tight" @click="toggleWorkflow">
            {{ showWorkflow ? '收起' : '展开' }}分析流程（workflow trace）
          </button>
        </div>
        <div v-if="showWorkflow" class="wfBody">
          <div v-if="workflowLoading" class="loading">运行工作流…</div>
          <div v-else-if="workflowErr" class="error">{{ workflowErr }}</div>
          <div v-else-if="workflowTrace?.trace?.length" class="trace">
            <div v-for="(step, idx) in workflowTrace.trace" :key="idx" class="traceStep">
              <div class="traceHead">
                <span class="tLabel">{{ step.label }}</span>
                <span class="tStat">{{ step.status }}</span>
                <span class="tMs">{{ step.duration_ms }}ms</span>
              </div>
              <pre class="tOut">{{ JSON.stringify(step.output, null, 2) }}</pre>
            </div>
          </div>
          <div v-else class="muted">无 trace</div>
        </div>
      </section>
    </div>

    <section class="card extra">
      <div class="sectionTitle">抽取事件结构</div>
      <div v-if="loading" class="loading">加载中…</div>
      <div v-else>
        <div v-if="article?.extraction?.events?.length" class="events">
          <div v-for="(ev, idx) in article.extraction.events" :key="idx" class="event">
            <div class="eventRow">
              <div class="k">event_type</div>
              <div class="v">{{ ev.event_type || '-' }}</div>
            </div>
            <div class="eventRow">
              <div class="k">locations</div>
              <div class="v">
                <span v-if="ev.locations?.length">{{ ev.locations.join('、') }}</span>
                <span v-else class="muted">无</span>
              </div>
            </div>
            <div class="eventRow">
              <div class="k">claims</div>
              <div class="v">
                <ul class="claims">
                  <li v-for="(c, i) in ev.claims || []" :key="i">{{ c }}</li>
                </ul>
              </div>
            </div>
          </div>
        </div>
        <div v-else class="muted">尚未抽取</div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.page {
  padding: 16px;
  max-width: 1200px;
  margin: 0 auto;
  padding-bottom: 88px;
}

.btnGhost {
  height: 36px;
  padding: 0 12px;
  border-radius: 10px;
  border: 1px solid #e9edf2;
  background: #ffffff;
  color: #1a1a1a;
  font-weight: 800;
  cursor: pointer;
}

.btnGhost.tight {
  font-size: 12px;
  height: 32px;
}

.hero {
  padding: 14px;
  margin-top: 10px;
}

.heroTitle {
  font-size: 18px;
  font-weight: 950;
  color: #1a1a1a;
  line-height: 1.4;
}

.heroMeta {
  margin-top: 10px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.metaItem {
  color: #5c6b7a;
  font-size: 12px;
  font-weight: 700;
}

.actionsRow {
  margin-top: 12px;
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.btnPrimary {
  height: 40px;
  padding: 0 14px;
  border-radius: 10px;
  border: 1px solid transparent;
  background: #1565c0;
  color: white;
  font-weight: 900;
  cursor: pointer;
}

.btnPrimary:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.btnSecondary {
  height: 40px;
  padding: 0 14px;
  border-radius: 10px;
  border: 1px solid #1565c0;
  background: #fff;
  color: #1565c0;
  font-weight: 900;
  cursor: pointer;
}

.btnSecondary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btnLink {
  margin-top: 12px;
  border: none;
  background: none;
  color: #1565c0;
  font-weight: 800;
  cursor: pointer;
  padding: 0;
  text-decoration: underline;
}

.btnLink:disabled {
  opacity: 0.4;
  cursor: not-allowed;
  text-decoration: none;
}

.split {
  margin-top: 14px;
  display: grid;
  grid-template-columns: 1fr;
  gap: 14px;
}

@media (min-width: 960px) {
  .split {
    grid-template-columns: 1fr 1fr;
    align-items: start;
  }
}

.col {
  padding: 14px;
}

.sectionTitle {
  font-weight: 950;
  color: #1a1a1a;
  font-size: 14px;
  margin: 16px 0 8px;
}

.sectionTitle:first-child {
  margin-top: 0;
}

.rowTitle {
  display: flex;
  align-items: center;
  gap: 10px;
}

.summary {
  font-size: 14px;
  line-height: 1.55;
  color: #1a1a1a;
}

.scoreBig {
  font-size: 34px;
  font-weight: 950;
  color: #0d47a1;
}

.unit {
  font-size: 16px;
  font-weight: 800;
  color: #5c6b7a;
  margin-left: 4px;
}

.reasons {
  margin: 0;
  padding-left: 18px;
  font-size: 13px;
  line-height: 1.5;
}

.semGrid {
  display: grid;
  gap: 8px;
}

.semItem {
  font-size: 13px;
  display: flex;
  gap: 10px;
}

.sk {
  color: #5c6b7a;
  font-weight: 800;
  min-width: 88px;
}

.relMini {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.relRow {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  padding: 10px;
  border: 1px solid #eef2f6;
  border-radius: 10px;
  cursor: pointer;
}

.relT {
  font-size: 13px;
  font-weight: 700;
  line-height: 1.35;
}

.bodyText {
  white-space: pre-wrap;
  font-size: 14px;
  line-height: 1.6;
  color: #1a1a1a;
  max-height: min(70vh, 640px);
  overflow: auto;
}

.linkRow {
  margin-top: 12px;
}

.wfToggle {
  margin-top: 18px;
}

.wfBody {
  margin-top: 10px;
  padding-top: 8px;
  border-top: 1px solid #eef2f6;
}

.traceStep {
  margin-bottom: 12px;
  border: 1px solid #eef2f6;
  border-radius: 10px;
  padding: 10px;
}

.traceHead {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  font-size: 12px;
  font-weight: 800;
}

.tLabel {
  color: #1a1a1a;
}

.tStat {
  color: #1565c0;
}

.tMs {
  color: #5c6b7a;
}

.tOut {
  margin: 8px 0 0;
  font-size: 11px;
  background: #f6f8fa;
  padding: 8px;
  border-radius: 8px;
  overflow: auto;
  max-height: 200px;
}

.extra {
  margin-top: 14px;
  padding: 14px;
}

.event {
  border: 1px solid #eef2f6;
  border-radius: 12px;
  padding: 12px;
  margin-bottom: 12px;
}

.eventRow {
  display: grid;
  grid-template-columns: 100px 1fr;
  gap: 10px;
  margin-top: 8px;
}

.k {
  color: #5c6b7a;
  font-weight: 900;
  font-size: 12px;
}

.v {
  font-size: 13px;
}

.claims {
  margin: 0;
  padding-left: 18px;
}

.loading {
  color: #5c6b7a;
  font-size: 13px;
}

.error {
  color: #b00020;
  font-weight: 800;
  padding: 12px;
  margin-top: 10px;
}

.muted {
  color: #5c6b7a;
  font-size: 13px;
}
</style>
