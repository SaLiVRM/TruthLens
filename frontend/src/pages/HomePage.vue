<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import type { ArticleListItem, MapStatsItem } from '../api/types'
import { listArticles, statsMap } from '../api/client'
import RiskDistributionChart from '../components/RiskDistributionChart.vue'
import ArticleCard from '../components/ArticleCard.vue'
import { useRouter } from 'vue-router'

const router = useRouter()

const filters = reactive<{
  risk: string
  q: string
  from: string
  to: string
}>({
  risk: 'high_risk',
  q: '',
  from: '',
  to: '',
})

const mapLoading = ref(false)
const mapItems = ref<MapStatsItem[]>([])

const listLoading = ref(false)
const listItems = ref<ArticleListItem[]>([])
const total = ref(0)
const page = ref(1)
const page_size = 20

async function refreshMap() {
  mapLoading.value = true
  try {
    const riskParam = filters.risk ? filters.risk : undefined
    const res = await statsMap({
      risk: riskParam,
      q: filters.q || undefined,
      from: filters.from || undefined,
      to: filters.to || undefined,
    })
    mapItems.value = res.items || []
  } finally {
    mapLoading.value = false
  }
}

async function refreshList() {
  listLoading.value = true
  try {
    const res = await listArticles({
      page: page.value,
      page_size,
      risk: filters.risk ? filters.risk : undefined,
      q: filters.q || undefined,
      from: filters.from || undefined,
      to: filters.to || undefined,
    })
    listItems.value = res.items || []
    total.value = res.total || 0
  } finally {
    listLoading.value = false
  }
}

function riskLabel(v: string) {
  if (v === 'trusted') return '可信'
  if (v === 'suspicious') return '存疑'
  if (v === 'high_risk' || v === 'high') return '高风险'
  return v
}

function goDetail(id: number) {
  router.push({ name: 'article', params: { id } })
}

onMounted(async () => {
  await refreshMap()
  await refreshList()
})
</script>

<template>
  <div class="page">
    <section class="card filterCard">
      <div class="filterRow">
        <div class="field">
          <div class="fieldLabel">风险档位</div>
          <select v-model="filters.risk" class="input">
            <option value="trusted">可信</option>
            <option value="suspicious">存疑</option>
            <option value="high_risk">高风险</option>
          </select>
        </div>

        <div class="field">
          <div class="fieldLabel">关键词</div>
          <input v-model="filters.q" class="input" placeholder="q（标题/正文/来源/链接）" />
        </div>

        <div class="field">
          <div class="fieldLabel">从</div>
          <input v-model="filters.from" type="date" class="input" />
        </div>

        <div class="field">
          <div class="fieldLabel">到</div>
          <input v-model="filters.to" type="date" class="input" />
        </div>

        <div class="actions">
          <button type="button" class="btnGhost" @click="router.push({ name: 'analyze' })">主动分析</button>
          <button class="btnPrimary" :disabled="listLoading || mapLoading" @click="refreshMap(); refreshList()">
            刷新
          </button>
        </div>
      </div>
      <div class="help">
        当前筛选：风险={{ riskLabel(filters.risk) }}，共 {{ total }} 条（仅用于 MVP 演示）。
      </div>
    </section>

    <section class="grid">
      <div class="left">
        <div class="card chartCard">
          <div class="chartTitle">舆情风险分布（按地点候选 + FakeScore 档位统计）</div>
          <div v-if="mapLoading" class="loading">加载中…</div>
          <RiskDistributionChart :items="mapItems" v-else />
        </div>
      </div>

      <div class="right">
        <div class="card listCard">
          <div class="listTitle">文章列表</div>
          <div v-if="listLoading" class="loading">加载中…</div>
          <div v-else class="list">
            <div v-if="listItems.length === 0" class="empty">暂无数据</div>
            <div
              v-for="it in listItems"
              :key="it.id"
              class="listItem"
              @click="goDetail(it.id)"
              role="button"
              tabindex="0"
            >
              <ArticleCard :item="it" />
            </div>
          </div>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.page {
  padding: 16px;
  max-width: 1200px;
  margin: 0 auto;
}

.card {
  background: #ffffff;
  border: 1px solid #e9edf2;
  border-radius: 12px;
}

.filterCard {
  padding: 14px;
}

.filterRow {
  display: grid;
  grid-template-columns: 160px 1fr 140px 140px 120px;
  gap: 12px;
  align-items: end;
}

.fieldLabel {
  color: #5c6b7a;
  font-weight: 700;
  font-size: 12px;
  margin-bottom: 6px;
}

.input {
  width: 100%;
  height: 40px;
  padding: 0 12px;
  border-radius: 10px;
  border: 1px solid #e9edf2;
  outline: none;
}

.actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

.btnGhost {
  height: 40px;
  padding: 0 14px;
  border-radius: 10px;
  border: 1px solid #e9edf2;
  background: #fff;
  font-weight: 800;
  cursor: pointer;
  color: #1565c0;
}

.btnPrimary {
  height: 40px;
  padding: 0 14px;
  border-radius: 10px;
  border: 1px solid transparent;
  background: #1565c0;
  color: white;
  font-weight: 800;
  cursor: pointer;
}

.btnPrimary:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.help {
  margin-top: 10px;
  color: #5c6b7a;
  font-size: 12px;
}

.grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 14px;
  margin-top: 14px;
}

.chartTitle,
.listTitle {
  padding: 14px 14px 6px 14px;
  font-weight: 900;
  color: #1a1a1a;
  font-size: 14px;
}

.chartCard {
  padding-bottom: 14px;
}

.listCard {
  padding-bottom: 14px;
}

.list {
  padding: 10px 12px 0 12px;
  display: grid;
  gap: 10px;
}

.listItem {
  cursor: pointer;
}

.loading {
  padding: 14px;
  color: #5c6b7a;
  font-size: 13px;
}

.empty {
  padding: 10px;
  color: #5c6b7a;
  font-size: 13px;
}

@media (min-width: 900px) {
  .grid {
    grid-template-columns: 1fr 1.1fr;
  }
}

@media (max-width: 520px) {
  .filterRow {
    grid-template-columns: 1fr 1fr;
    gap: 10px;
  }
  .actions {
    grid-column: 1 / -1;
  }
}
</style>

