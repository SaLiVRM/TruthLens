<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { compare, compareByItems, listArticles } from '../api/client'
import type { ArticleListItem, CompareItem } from '../api/types'
import RiskBadge from '../components/RiskBadge.vue'

const router = useRouter()

const idsText = ref('1,6,8')
const loading = ref(false)
const items = ref<CompareItem[]>([])
const err = ref<string | null>(null)

const suggestions = ref<ArticleListItem[]>([])

const postItemsText = ref(
  'TruthLens compare A: Election news in Taiwan region 2026.\nTruthLens compare B: Different framing of Taiwan election coverage.',
)

const serverMeta = ref<{
  same_event?: boolean
  differences?: string[]
  conflicts?: string[]
  ranking?: { article_id: number; title: string; fake_score: number; risk_level?: string | null }[]
} | null>(null)

async function loadSuggestions() {
  // 拉一页数据给你选（不做分页，MVP）
  const res = await listArticles({ page: 1, page_size: 20, risk: undefined, q: undefined })
  suggestions.value = res.items || []
}

function parseIds(text: string): number[] {
  return Array.from(
    new Set(
      text
        .split(',')
        .map((x) => x.trim())
        .filter(Boolean)
        .map((x) => Number(x))
        .filter((n) => Number.isFinite(n) && n > 0),
    ),
  )
}

async function onCompare() {
  loading.value = true
  err.value = null
  try {
    const ids = parseIds(idsText.value)
    const res = await compare(ids)
    items.value = res.items || []
    serverMeta.value = {
      same_event: res.same_event,
      differences: res.differences,
      conflicts: res.conflicts,
      ranking: res.ranking,
    }
  } catch (e: any) {
    err.value = e?.message || '对比失败'
  } finally {
    loading.value = false
  }
}

function event0(it: CompareItem) {
  const evs = it.extraction?.events || []
  return evs.length ? evs[0] : null
}

const diff = computed(() => {
  const buckets = items.value.map((x) => x.score?.bucket || '')
  const types = items.value.map((x) => event0(x)?.event_type || '')
  const locs = items.value.map((x) => (event0(x)?.locations || []).join('、'))
  const dates = items.value.map((x) => (event0(x)?.dates || []).join('、'))

  const isAllSame = (arr: string[]) => new Set(arr).size <= 1
  return {
    bucketDiff: !isAllSame(buckets),
    typeDiff: !isAllSame(types),
    locDiff: !isAllSame(locs),
    dateDiff: !isAllSame(dates),
  }
})

onMounted(async () => {
  try {
    await loadSuggestions()
  } finally {
    await onCompare()
  }
})

async function onComparePost() {
  loading.value = true
  err.value = null
  try {
    const lines = postItemsText.value
      .split('\n')
      .map((s) => s.trim())
      .filter(Boolean)
    if (lines.length < 2) {
      err.value = 'POST 对比：至少两行，每行一个 URL 或一段正文'
      return
    }
    const res = await compareByItems(lines.slice(0, 15))
    items.value = res.items || []
    serverMeta.value = {
      same_event: res.same_event,
      differences: res.differences,
      conflicts: res.conflicts,
      ranking: res.ranking,
    }
  } catch (e: any) {
    err.value = e?.message || '对比失败'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="page">
    <div class="topRow">
      <button class="btnGhost" @click="router.push({ name: 'home' })">返回</button>
      <div class="title">多源对比（MVP）</div>
    </div>

    <section class="card control">
      <div class="row">
        <div class="field">
          <div class="label">要对比的 article_id 列表</div>
          <input v-model="idsText" class="input" placeholder="例如：1,6,8" />
        </div>
        <div class="actions">
          <button class="btnPrimary" :disabled="loading" @click="onCompare">执行对比</button>
        </div>
      </div>

      <div class="hint">
        差异高亮规则：数字/地点/时间不一致 → 背景 `#FFF8E1`。当前桶一致性：{{
          diff.bucketDiff ? '有差异' : '一致'
        }}
      </div>

      <div class="suggest" v-if="suggestions.length">
        <div class="label">快速选择（最多 3 个，点击填入）</div>
        <div class="chips">
          <button
            v-for="s in suggestions.slice(0, 12)"
            :key="s.id"
            class="chip"
            @click="
              () => {
                const ids = parseIds(idsText);
                if (ids.includes(s.id)) return;
                const next = ids.length >= 3 ? ids : [...ids, s.id];
                idsText = next.join(',');
              }
            "
          >
            {{ s.id }}
          </button>
        </div>
      </div>
    </section>

    <section class="card control postCtl">
      <div class="label">POST /api/compare：每行一条 URL 或正文（2–15 条）</div>
      <textarea v-model="postItemsText" class="textarea" rows="5" />
      <div class="actions">
        <button type="button" class="btnPrimary" :disabled="loading" @click="onComparePost">执行 POST 对比</button>
      </div>
    </section>

    <section v-if="serverMeta && (serverMeta.ranking?.length || serverMeta.differences?.length)" class="card metaCard">
      <div class="metaTitle">多源结论（后端）</div>
      <div v-if="serverMeta.same_event !== undefined" class="metaLine">
        同事件倾向：<strong>{{ serverMeta.same_event ? '是' : '否' }}</strong>
      </div>
      <ul v-if="serverMeta.differences?.length" class="miniList">
        <li v-for="(d, i) in serverMeta.differences" :key="'d' + i">{{ d }}</li>
      </ul>
      <ul v-if="serverMeta.conflicts?.length" class="miniList warn">
        <li v-for="(c, i) in serverMeta.conflicts" :key="'c' + i">{{ c }}</li>
      </ul>
      <div v-if="serverMeta.ranking?.length" class="rank">
        <div class="metaLine">风险排序（0–100）</div>
        <ol>
          <li v-for="r in serverMeta.ranking" :key="r.article_id">
            #{{ r.article_id }} {{ r.title }} — {{ r.fake_score }}（{{ r.risk_level }}）
          </li>
        </ol>
      </div>
    </section>

    <section class="cards">
      <div v-if="loading" class="loading">加载中…</div>
      <div v-else-if="err" class="error">{{ err }}</div>
      <div v-else-if="items.length === 0" class="empty">暂无对比结果</div>

      <div v-else class="cardGrid">
        <div
          v-for="it in items"
          :key="it.id"
          class="compCard"
          :style="{
            background:
              diff.bucketDiff || diff.typeDiff || diff.locDiff || diff.dateDiff ? '#ffffff' : '#ffffff',
          }"
        >
          <div class="compHeader">
            <div class="compTitle">{{ it.title }}</div>
            <RiskBadge v-if="it.score?.bucket" :bucket="it.score.bucket" />
          </div>
          <div class="meta">
            <div class="metaLine">
              <span class="k">来源：</span>
              <span class="v">{{ it.source }}</span>
            </div>
            <div class="metaLine">
              <span class="k">发布时间：</span>
              <span class="v" :class="{ highlight: diff.dateDiff }">{{ event0(it)?.dates?.[0] || it.published_at || '-' }}</span>
            </div>
          </div>

          <div class="diffBox" :class="{ highlight: diff.bucketDiff }">
            <div class="diffK">FakeScore</div>
            <div class="diffV">{{ it.score?.fake_score ?? '-' }}</div>
          </div>

          <div class="fieldGrid">
            <div class="fieldItem" :class="{ highlight: diff.typeDiff }">
              <div class="fieldK">event_type</div>
              <div class="fieldV">{{ event0(it)?.event_type || '-' }}</div>
            </div>
            <div class="fieldItem" :class="{ highlight: diff.locDiff }">
              <div class="fieldK">locations</div>
              <div class="fieldV">{{ (event0(it)?.locations || []).join('、') || '-' }}</div>
            </div>
            <div class="fieldItem" :class="{ highlight: diff.dateDiff }">
              <div class="fieldK">dates</div>
              <div class="fieldV">{{ (event0(it)?.dates || []).join('、') || '-' }}</div>
            </div>
          </div>

          <div class="claims">
            <div class="fieldK">claims</div>
            <ul class="claimList">
              <li v-for="(c, i) in event0(it)?.claims || []" :key="i">{{ c }}</li>
              <li v-if="!(event0(it)?.claims && event0(it)?.claims.length)" class="muted">无</li>
            </ul>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.page {
  padding: 16px;
  max-width: 1100px;
  margin: 0 auto;
}

.topRow {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.title {
  font-weight: 950;
  font-size: 16px;
  color: #1a1a1a;
}

.btnGhost {
  height: 36px;
  padding: 0 12px;
  border-radius: 10px;
  border: 1px solid #e9edf2;
  background: #ffffff;
  color: #1a1a1a;
  font-weight: 900;
  cursor: pointer;
}

.card {
  background: #ffffff;
  border: 1px solid #e9edf2;
  border-radius: 12px;
}

.control {
  padding: 14px;
}

.postCtl {
  margin-top: 12px;
}

.textarea {
  width: 100%;
  box-sizing: border-box;
  margin-top: 8px;
  padding: 10px;
  border-radius: 10px;
  border: 1px solid #e9edf2;
  font-family: inherit;
  font-size: 13px;
}

.metaCard {
  margin-top: 12px;
  padding: 14px;
}

.metaTitle {
  font-weight: 950;
  margin-bottom: 8px;
}

.metaLine {
  font-size: 13px;
  margin-bottom: 6px;
}

.miniList {
  margin: 6px 0;
  padding-left: 18px;
  font-size: 12px;
}

.miniList.warn {
  color: #b00020;
}

.rank ol {
  margin: 6px 0 0;
  padding-left: 18px;
  font-size: 12px;
}

.row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: end;
}

.field {
  flex: 1;
  min-width: 280px;
}

.label {
  color: #5c6b7a;
  font-weight: 900;
  font-size: 12px;
  margin-bottom: 6px;
}

.input {
  width: 100%;
  height: 40px;
  padding: 0 12px;
  border-radius: 10px;
  border: 1px solid #e9edf2;
}

.actions {
  display: flex;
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

.hint {
  margin-top: 10px;
  color: #5c6b7a;
  font-size: 12px;
}

.suggest {
  margin-top: 12px;
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
}

.chip {
  height: 30px;
  padding: 0 10px;
  border-radius: 999px;
  border: 1px solid #e9edf2;
  background: #ffffff;
  cursor: pointer;
  font-weight: 900;
  color: #1a1a1a;
  font-size: 12px;
}

.cards {
  margin-top: 14px;
}

.loading {
  color: #5c6b7a;
  font-size: 13px;
}

.error {
  color: #b00020;
  font-weight: 900;
}

.empty {
  color: #5c6b7a;
  font-weight: 900;
}

.cardGrid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
}

.compCard {
  border: 1px solid #e9edf2;
  border-radius: 12px;
  padding: 14px;
  background: #ffffff;
}

.compHeader {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.compTitle {
  color: #1a1a1a;
  font-weight: 950;
  font-size: 14px;
  line-height: 1.4;
}

.meta {
  margin-top: 10px;
}

.metaLine {
  margin-top: 6px;
  color: #5c6b7a;
  font-size: 12px;
  font-weight: 800;
}

.k {
  color: #5c6b7a;
}

.v {
  color: #1a1a1a;
  font-weight: 950;
}

.diffBox {
  margin-top: 12px;
  border-radius: 12px;
  border: 1px solid #eef2f6;
  padding: 10px;
}

.diffK {
  color: #5c6b7a;
  font-weight: 900;
  font-size: 12px;
}

.diffV {
  margin-top: 6px;
  font-size: 22px;
  font-weight: 980;
  color: #1a1a1a;
}

.fieldGrid {
  margin-top: 12px;
  display: grid;
  grid-template-columns: 1fr;
  gap: 10px;
}

.fieldItem {
  border-radius: 12px;
  border: 1px solid #eef2f6;
  padding: 10px;
}

.fieldItem.highlight {
  background: #fff8e1;
}

.fieldK {
  color: #5c6b7a;
  font-weight: 900;
  font-size: 12px;
}

.fieldV {
  margin-top: 6px;
  color: #1a1a1a;
  font-weight: 950;
  font-size: 13px;
  line-height: 1.4;
}

.claims {
  margin-top: 12px;
}

.claimList {
  margin: 8px 0 0 0;
  padding-left: 18px;
  color: #1a1a1a;
  font-size: 12px;
}

.muted {
  color: #5c6b7a;
}

@media (min-width: 900px) {
  .cardGrid {
    grid-template-columns: 1fr 1fr 1fr;
  }
}
</style>

