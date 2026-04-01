<script setup lang="ts">
import { onMounted, ref } from 'vue'
import * as echarts from 'echarts'

const el = ref<HTMLDivElement | null>(null)
let chart: echarts.ECharts | null = null

const NODE_COLOR = {
  source: '#1565C0',
  media: '#2E7D32',
  aggregator: '#5C6B7A',
  social: '#C62828',
}

function render() {
  if (!el.value) return
  if (!chart) chart = echarts.init(el.value)

  const option: echarts.EChartsOption = {
    backgroundColor: 'transparent',
    tooltip: { show: false },
    series: [
      {
        type: 'graph',
        layout: 'force',
        force: { repulsion: 140, edgeLength: 90 },
        roam: true,
        label: {
          show: true,
          color: '#1A1A1A',
          fontWeight: 600,
        },
        edgeSymbol: ['none', 'arrow'],
        edgeSymbolSize: [6, 10],
        data: [
          { name: '通讯社', category: 'source' },
          { name: '国际媒体', category: 'media' },
          { name: '聚合平台', category: 'aggregator' },
          { name: '社交平台', category: 'social' },
        ],
        categories: [
          { name: 'source', itemStyle: { color: NODE_COLOR.source } },
          { name: 'media', itemStyle: { color: NODE_COLOR.media } },
          { name: 'aggregator', itemStyle: { color: NODE_COLOR.aggregator } },
          { name: 'social', itemStyle: { color: NODE_COLOR.social } },
        ],
        links: [
          { source: '通讯社', target: '国际媒体', label: { show: true, formatter: '发稿/转载' } },
          { source: '国际媒体', target: '聚合平台', label: { show: true, formatter: '二次传播' } },
          { source: '聚合平台', target: '社交平台', label: { show: true, formatter: '转发/讨论' } },
        ],
        lineStyle: { color: '#5C6B7A', width: 2, curveness: 0.25 },
      },
    ],
  }

  chart.setOption(option)
}

onMounted(() => {
  render()
  window.addEventListener('resize', () => chart?.resize())
})
</script>

<template>
  <div class="wrap">
    <div class="note">结构示意，非实时社交数据</div>
    <div ref="el" style="width: 100%; height: 420px" />
  </div>
</template>

<style scoped>
.wrap {
  width: 100%;
}

.note {
  color: #5c6b7a;
  font-size: 14px;
  margin-bottom: 8px;
}
</style>

