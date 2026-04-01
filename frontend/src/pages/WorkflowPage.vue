<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import type { WorkflowDefinition, WorkflowRunResponse, WorkflowTraceStep } from '../api/types'
import { getWorkflowDefinition, runWorkflowForArticle } from '../api/client'

const router = useRouter()

const loadingDef = ref(false)
const loadingRun = ref(false)
const def = ref<WorkflowDefinition | null>(null)
const runResult = ref<WorkflowRunResponse | null>(null)
const runError = ref<string | null>(null)
const articleIdInput = ref<string>('6')

const chartEl = ref<HTMLDivElement | null>(null)
let chart: echarts.ECharts | null = null

function buildGraphOptions(d: WorkflowDefinition, trace: WorkflowTraceStep[] | null): echarts.EChartsOption {
  const statusByNode = new Map<string, WorkflowTraceStep['status']>()
  if (trace) {
    for (const step of trace) statusByNode.set(step.node_id, step.status)
  }

  const colorByKind: Record<string, string> = {
    system: '#5C6B7A',
    llm: '#1565C0',
    analysis: '#2E7D32',
    scoring: '#F9A825',
    edge: '#C62828',
  }

  const nodes = d.nodes.map((n) => {
    const status = statusByNode.get(n.id)
    let borderColor = '#E9EDF2'
    if (status === 'ok') borderColor = '#2E7D32'
    if (status === 'deferred') borderColor = '#F9A825'

    return {
      id: n.id,
      name: n.label,
      value: n.description,
      category: n.kind,
      symbolSize: 90,
      itemStyle: {
        color: colorByKind[n.kind] || '#5C6B7A',
        borderColor,
        borderWidth: 2,
      },
      label: {
        show: true,
        formatter: n.label,
        color: '#FFFFFF',
        fontWeight: 700,
      },
    }
  })

  const edges = d.edges.map((e) => ({
    source: e.from_id,
    target: e.to_id,
  }))

  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'item',
      formatter(params: any) {
        if (params.dataType === 'node') {
          const node = d.nodes.find((x) => x.id === params.data.id)
          const status = statusByNode.get(params.data.id)
          const statusLabel = status === 'ok' ? '已执行' : status === 'deferred' ? '由边缘节点执行' : '未执行'
          return `<div style="max-width:260px;"><strong>${node?.label ?? ''}</strong><br/><span>${node?.description ?? ''}</span><br/><span>状态：${statusLabel}</span></div>`
        }
        return ''
      },
    },
    legend: {
      data: ['system', 'llm', 'analysis', 'scoring', 'edge'],
      bottom: 0,
      textStyle: { color: '#5C6B7A', fontSize: 11 },
    },
    series: [
      {
        type: 'graph',
        layout: 'force',
        roam: true,
        force: { repulsion: 220, edgeLength: 130 },
        label: { show: true },
        data: nodes,
        links: edges,
        categories: [
          { name: 'system' },
          { name: 'llm' },
          { name: 'analysis' },
          { name: 'scoring' },
          { name: 'edge' },
        ],
        edgeSymbol: ['none', 'arrow'],
        edgeSymbolSize: [6, 10],
        lineStyle: { color: '#B0BEC5', width: 2, curveness: 0.25 },
      },
    ],
  }
}

function renderGraph() {
  if (!chartEl.value || !def.value) return
  if (!chart) chart = echarts.init(chartEl.value)
  const trace = runResult.value ? runResult.value.trace : null
  chart.setOption(buildGraphOptions(def.value, trace))
}

async function loadDefinition() {
  loadingDef.value = true
  try {
    def.value = await getWorkflowDefinition()
    renderGraph()
  } finally {
    loadingDef.value = false
  }
}

async function onRun() {
  if (!def.value) return
  const id = Number(articleIdInput.value)
  if (!Number.isFinite(id) || id <= 0) {
    runError.value = '请输入有效的 article_id（正整数）'
    return
  }
  loadingRun.value = true
  runError.value = null
  try {
    runResult.value = await runWorkflowForArticle(id)
    renderGraph()
  } catch (e: any) {
    runError.value = e?.message ?? '执行失败'
  } finally {
    loadingRun.value = false
  }
}

onMounted(async () => {
  await loadDefinition()
  window.addEventListener('resize', () => chart?.resize())
})
</script>

<template>
  <div class="page">
    <div class="topRow">
      <button class="btnGhost" @click="router.push({ name: 'home' })">返回</button>
      <div class="title">文章分析工作流（TruthLens Agent Flow）</div>
    </div>

    <section class="card control">
      <div class="intro">
        该页面展示了我们在后端实现的文章分析工作流：从数据入库、事实抽取、语义误导分析、多源一致性计算到 FakeScore 汇总与边缘告警。
      </div>

      <div class="row">
        <div class="field">
          <div class="label">要运行工作流的 article_id</div>
          <input v-model="articleIdInput" class="input" placeholder="例如：6" />
        </div>
        <div class="actions">
          <button class="btnPrimary" :disabled="loadingRun" @click="onRun">
            {{ loadingRun ? '运行中…' : '对该文章执行工作流' }}
          </button>
        </div>
      </div>
      <div class="hint">
        提示：article_id 可在首页文章列表里看到。工作流执行会调用现有的抽取与评分逻辑，并在下方以节点颜色和右侧表格展示每一步的状态与耗时。
      </div>
      <div v-if="runError" class="error">{{ runError }}</div>
    </section>

    <section class="layout">
      <div class="left card">
        <div class="sectionTitle">工作流结构（类似 Dify 的节点图）</div>
        <div v-if="loadingDef" class="loading">加载工作流定义中…</div>
        <div v-else ref="chartEl" class="graph"></div>
      </div>

      <div class="right card" v-if="runResult">
        <div class="sectionTitle">
          最近一次运行结果（article_id={{ runResult.article_id }}）
        </div>
        <div class="trace">
          <div class="step" v-for="step in runResult.trace" :key="step.node_id">
            <div class="stepHeader">
              <div class="stepLabel">{{ step.label }}</div>
              <div class="stepMeta">
                <span class="pill" :data-status="step.status">
                  {{ step.status === 'ok' ? '已执行' : step.status === 'deferred' ? '由边缘节点执行' : step.status }}
                </span>
                <span class="duration">{{ step.duration_ms }} ms</span>
              </div>
            </div>
            <pre class="output">{{ JSON.stringify(step.output, null, 2) }}</pre>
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
  margin-bottom: 14px;
}

.intro {
  font-size: 13px;
  color: #5c6b7a;
  margin-bottom: 10px;
}

.row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: flex-end;
}

.field {
  flex: 1;
  min-width: 220px;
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

.error {
  margin-top: 8px;
  color: #b00020;
  font-weight: 800;
}

.layout {
  margin-top: 14px;
  display: grid;
  grid-template-columns: 1.3fr 1fr;
  gap: 14px;
}

.left,
.right {
  padding: 14px;
}

.sectionTitle {
  font-weight: 950;
  font-size: 14px;
  color: #1a1a1a;
  margin-bottom: 10px;
}

.loading {
  color: #5c6b7a;
  font-size: 13px;
}

.graph {
  width: 100%;
  height: 420px;
}

.trace {
  max-height: 420px;
  overflow: auto;
  display: grid;
  gap: 10px;
}

.step {
  border-radius: 10px;
  border: 1px solid #e9edf2;
  padding: 10px;
}

.stepHeader {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
}

.stepLabel {
  font-weight: 900;
  font-size: 13px;
  color: #1a1a1a;
}

.stepMeta {
  display: flex;
  align-items: center;
  gap: 8px;
}

.pill {
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 800;
  border: 1px solid #e9edf2;
  color: #5c6b7a;
}

.pill[data-status='ok'] {
  border-color: #2e7d32;
  color: #2e7d32;
  background: #eef8ef;
}

.pill[data-status='deferred'] {
  border-color: #f9a825;
  color: #f9a825;
  background: #fff8e1;
}

.duration {
  font-size: 11px;
  color: #5c6b7a;
}

.output {
  margin-top: 8px;
  font-size: 11px;
  background: #f4f6f8;
  padding: 8px;
  border-radius: 8px;
  overflow-x: auto;
}

@media (max-width: 900px) {
  .layout {
    grid-template-columns: 1fr;
  }
}
</style>

