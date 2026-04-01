<script setup lang="ts">
import * as echarts from 'echarts'
import { nextTick, onMounted, reactive, ref, watch } from 'vue'
import { getDashboardConfig, getDashboardSummary, putDashboardConfig } from '../api/client'
import type { DashboardSummary } from '../api/types'
import { getToken } from '../auth'

const LS_KEY = 'truthlens_dashboard_panels'

const defaultPanels: Record<string, boolean> = {
  geo: true,
  trend: true,
  topics: true,
  mediaBar: true,
  scatter: true,
  semPie: true,
  conHist: true,
  words: true,
  highList: true,
  prop: true,
  aiSum: true,
  aiAdv: true,
}

const panelKeyList = Object.keys(defaultPanels)

const panels = reactive({ ...defaultPanels })
const summary = ref<DashboardSummary | null>(null)
const loading = ref(true)
const err = ref<string | null>(null)

const elGeo = ref<HTMLDivElement | null>(null)
const elTrend = ref<HTMLDivElement | null>(null)
const elTopics = ref<HTMLDivElement | null>(null)
const elMedia = ref<HTMLDivElement | null>(null)
const elScatter = ref<HTMLDivElement | null>(null)
const elPie = ref<HTMLDivElement | null>(null)
const elHist = ref<HTMLDivElement | null>(null)

const charts: Record<string, echarts.ECharts | null> = {
  geo: null,
  trend: null,
  topics: null,
  media: null,
  scatter: null,
  pie: null,
  hist: null,
}

function disposeAll() {
  for (const k of Object.keys(charts)) {
    charts[k]?.dispose()
    charts[k] = null
  }
}

function paint() {
  const s = summary.value
  if (!s) return

  if (panels.geo && elGeo.value) {
    if (!charts.geo) charts.geo = echarts.init(elGeo.value)
    const g = s.geo_map || []
    charts.geo.setOption({
      backgroundColor: 'transparent',
      tooltip: { trigger: 'axis' },
      grid: { left: 10, right: 10, top: 28, bottom: 20, containLabel: true },
      xAxis: { type: 'category', data: g.map((x) => x.country) },
      yAxis: [{ type: 'value', name: '条数' }, { type: 'value', name: '均分×100' }],
      series: [
        { name: '数量', type: 'bar', data: g.map((x) => x.count), itemStyle: { color: '#1565c0' } },
        {
          name: '均分',
          type: 'line',
          yAxisIndex: 1,
          data: g.map((x) => x.avg_fake_score_100),
          itemStyle: { color: '#c62828' },
        },
      ],
    })
  }

  if (panels.trend && elTrend.value) {
    if (!charts.trend) charts.trend = echarts.init(elTrend.value)
    const t = s.risk_trend || []
    charts.trend.setOption({
      backgroundColor: 'transparent',
      tooltip: { trigger: 'axis' },
      grid: { left: 10, right: 10, top: 28, bottom: 20, containLabel: true },
      xAxis: { type: 'category', data: t.map((x) => x.date) },
      yAxis: { type: 'value', name: '均分×100' },
      series: [{ name: '趋势', type: 'line', data: t.map((x) => x.avg_fake_score_100), smooth: true }],
 })
  }

  if (panels.topics && elTopics.value) {
    if (!charts.topics) charts.topics = echarts.init(elTopics.value)
    const hs = s.hotspot_series || []
    const series = hs.map((ser) => ({
      name: ser.topic,
      type: 'line',
      smooth: true,
      data: ser.points.map((p) => p.count),
    }))
    const weeks = (hs[0]?.points || []).map((p) => p.week)
    charts.topics.setOption({
      backgroundColor: 'transparent',
      tooltip: { trigger: 'axis' },
      legend: { top: 0 },
      grid: { left: 10, right: 10, top: 36, bottom: 20, containLabel: true },
      xAxis: { type: 'category', data: weeks },
      yAxis: { type: 'value' },
      series,
    })
  }

  if (panels.mediaBar && elMedia.value) {
    if (!charts.media) charts.media = echarts.init(elMedia.value)
    const m = s.media_rank || []
    charts.media.setOption({
      backgroundColor: 'transparent',
      tooltip: { trigger: 'axis' },
      grid: { left: 10, right: 10, top: 28, bottom: 40, containLabel: true },
      xAxis: { type: 'category', data: m.map((x) => x.source), axisLabel: { rotate: 30 } },
      yAxis: { type: 'value', name: '均分×100' },
      series: [{ name: '媒体', type: 'bar', data: m.map((x) => x.avg_fake_score_100) }],
    })
  }

  if (panels.scatter && elScatter.value) {
    if (!charts.scatter) charts.scatter = echarts.init(elScatter.value)
    const sc = s.trust_vs_risk || []
    charts.scatter.setOption({
      backgroundColor: 'transparent',
      tooltip: { trigger: 'item' },
      xAxis: { type: 'value', name: '可信度', min: 0, max: 1 },
      yAxis: { type: 'value', name: '风险×100' },
      series: [
        {
          type: 'scatter',
          data: sc.map((x) => [x.trust, x.avg_risk_100, x.source, x.count]),
          symbolSize: (v: number[]) => 12 + Math.min(18, (v[3] as number) || 0),
        },
      ],
    })
  }

  if (panels.semPie && elPie.value) {
    if (!charts.pie) charts.pie = echarts.init(elPie.value)
    charts.pie.setOption({
      backgroundColor: 'transparent',
      tooltip: { trigger: 'item' },
      series: [{ type: 'pie', radius: ['35%', '65%'], data: s.semantic_pie || [] }],
    })
  }

  if (panels.conHist && elHist.value) {
    if (!charts.hist) charts.hist = echarts.init(elHist.value)
    const h = s.consistency_hist
    charts.hist.setOption({
      backgroundColor: 'transparent',
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'category', data: h?.bins || [] },
      yAxis: { type: 'value' },
      series: [{ type: 'bar', data: h?.counts || [], itemStyle: { color: '#6a1b9a' } }],
    })
  }
}

watch(
  panels,
  () => {
    try {
      localStorage.setItem(LS_KEY, JSON.stringify(panels))
    } catch {
      /* ignore */
    }
    nextTick(() => {
      disposeAll()
      paint()
    })
  },
  { deep: true },
)

async function syncServer() {
  if (!getToken()) {
    err.value = '请先登录以同步云端布局'
    return
  }
  err.value = null
  try {
    await putDashboardConfig({ ...panels })
  } catch (e: any) {
    err.value = e?.message || '同步失败'
  }
}

onMounted(async () => {
  loading.value = true
  try {
    try {
      const raw = localStorage.getItem(LS_KEY)
      if (raw) Object.assign(panels, JSON.parse(raw))
    } catch {
      /* ignore */
    }
    if (getToken()) {
      try {
        const c = await getDashboardConfig()
        Object.assign(panels, c.config)
      } catch {
        /* ignore */
      }
    }
    summary.value = await getDashboardSummary()
    await nextTick()
    paint()
  } catch (e: any) {
    err.value = e?.message || '加载失败'
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="page">
    <div class="head">
      <h1 class="title">舆情大屏</h1>
      <div class="cfg">
        <label v-for="key in panelKeyList" :key="key" class="chk">
          <input type="checkbox" v-model="panels[key]" />
          {{ key }}
        </label>
        <button type="button" class="btn" @click="syncServer">同步到账号（云端）</button>
      </div>
    </div>
    <p v-if="err" class="err">{{ err }}</p>
    <p v-if="loading" class="muted">加载中…</p>
    <p v-else-if="summary" class="muted">更新于 {{ summary.updated_at }}</p>

    <section v-if="summary?.edge_nodes?.length" class="edgeStrip card">
      <div class="t">边缘节点状态</div>
      <div class="edgeList">
        <div v-for="n in summary.edge_nodes" :key="n.node_id" class="edgeItem" :class="{ offline: !n.online }">
          <strong>{{ n.node_id }}</strong>
          <span>{{ n.online ? '在线' : '离线' }}</span>
          <span>告警: {{ n.alerts_today }}</span>
          <span>处理: {{ n.processed_today }}</span>
        </div>
      </div>
    </section>

    <div class="grid">
      <section v-if="panels.geo" class="card">
        <div class="t">全球分布（条数 + 均分）</div>
        <div ref="elGeo" class="chart" />
      </section>
      <section v-if="panels.trend" class="card">
        <div class="t">风险趋势</div>
        <div ref="elTrend" class="chart" />
      </section>
      <section v-if="panels.topics" class="card">
        <div class="t">热点事件趋势</div>
        <div ref="elTopics" class="chart" />
      </section>
      <section v-if="panels.mediaBar" class="card">
        <div class="t">媒体风险排行</div>
        <div ref="elMedia" class="chart" />
      </section>
      <section v-if="panels.scatter" class="card">
        <div class="t">可信度 vs 风险</div>
        <div ref="elScatter" class="chart" />
      </section>
      <section v-if="panels.semPie" class="card">
        <div class="t">语义风险分布</div>
        <div ref="elPie" class="chart" />
      </section>
      <section v-if="panels.conHist" class="card">
        <div class="t">一致性风险分布</div>
        <div ref="elHist" class="chart" />
      </section>
      <section v-if="panels.words" class="card wide">
        <div class="t">关键词云（Top 词）</div>
        <div class="tags">
          <span v-for="w in summary?.word_cloud || []" :key="w.text" class="tag" :style="{ fontSize: 12 + Math.min(w.count, 14) + 'px' }">
            {{ w.text }}
          </span>
        </div>
      </section>
      <section v-if="panels.highList" class="card wide">
        <div class="t">高风险新闻滚动榜</div>
        <ul class="scroll">
          <li v-for="h in summary?.high_risk_list || []" :key="h.id">
            <router-link :to="{ name: 'article', params: { id: h.id } }">{{ h.title }}</router-link>
            <span class="meta">{{ h.source }} · {{ h.fake_score }}</span>
          </li>
        </ul>
      </section>
      <section v-if="panels.prop" class="card wide">
        <div class="t">传播路径（简化共现）</div>
        <ul class="edges">
          <li v-for="(e, i) in summary?.propagation?.edges || []" :key="i">{{ e.from }} → {{ e.to }} ({{ e.weight }})</li>
        </ul>
      </section>
      <section v-if="panels.aiSum" class="card">
        <div class="t">AI 总结</div>
        <p class="txt">{{ summary?.ai_summary }}</p>
      </section>
      <section v-if="panels.aiAdv" class="card">
        <div class="t">AI 建议</div>
        <ul class="adv">
          <li v-for="(a, i) in summary?.ai_advice || []" :key="i">{{ a }}</li>
        </ul>
      </section>
    </div>
  </div>
</template>

<style scoped>
.page {
  padding: 16px;
  max-width: 1400px;
  margin: 0 auto 96px;
}
.head {
  margin-bottom: 12px;
}
.title {
  margin: 0 0 10px;
  font-size: 22px;
}
.cfg {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 12px;
  align-items: center;
  font-size: 12px;
}
.chk {
  display: inline-flex;
  gap: 4px;
  align-items: center;
  color: #5c6b7a;
  font-weight: 700;
}
.btn {
  height: 32px;
  padding: 0 12px;
  border-radius: 8px;
  border: 1px solid #1565c0;
  background: #fff;
  color: #1565c0;
  font-weight: 800;
  cursor: pointer;
}
.err {
  color: #b00020;
  font-weight: 700;
}
.muted {
  color: #5c6b7a;
  font-size: 12px;
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
  gap: 14px;
  margin-top: 14px;
}
.card {
  background: #fff;
  border: 1px solid #e9edf2;
  border-radius: 12px;
  padding: 12px;
}
.card.wide {
  grid-column: 1 / -1;
}
.t {
  font-weight: 900;
  margin-bottom: 8px;
  font-size: 14px;
}
.chart {
  width: 100%;
  height: 280px;
}
.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  line-height: 1.4;
}
.tag {
 color: #1976d2;
}
.scroll,
.edges,
.adv {
  margin: 0;
  padding-left: 18px;
  max-height: 240px;
  overflow: auto;
  font-size: 13px;
}
.meta {
  display: block;
  font-size: 11px;
  color: #5c6b7a;
}
.txt {
  font-size: 14px;
  line-height: 1.5;
}

.edgeStrip {
  margin-top: 12px;
  padding: 12px;
}
.edgeList {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.edgeItem {
  border: 1px solid #c8e6c9;
  background: #e8f5e9;
  border-radius: 10px;
  padding: 8px 12px;
  font-size: 12px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.edgeItem.offline {
  border-color: #ffcdd2;
  background: #ffebee;
}
</style>
