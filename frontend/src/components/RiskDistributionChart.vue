<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts'
import type { MapStatsItem } from '../api/types'

const props = defineProps<{
  items: MapStatsItem[]
}>()

const el = ref<HTMLDivElement | null>(null)
let chart: echarts.ECharts | null = null

const COLORS = {
  high_risk: '#C62828',
  suspicious: '#F9A825',
  trusted: '#2E7D32',
}

function render() {
  if (!el.value) return
  if (!chart) chart = echarts.init(el.value)

  const countries = props.items.map((x) => x.country)
  const trusted = props.items.map((x) => x.trusted)
  const suspicious = props.items.map((x) => x.suspicious)
  const high_risk = props.items.map((x) => x.high_risk)

  const option: echarts.EChartsOption = {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
    },
    legend: {
      top: 6,
      left: 'center',
      textStyle: { color: '#5C6B7A' },
    },
    grid: { left: 10, right: 10, top: 40, bottom: 30, containLabel: true },
    xAxis: {
      type: 'category',
      data: countries,
      axisLabel: { color: '#5C6B7A' },
    },
    yAxis: {
      type: 'value',
      name: '条数',
      nameTextStyle: { color: '#5C6B7A' },
      axisLabel: { color: '#5C6B7A' },
    },
    series: [
      {
        name: '可信',
        type: 'bar',
        stack: 'risk',
        data: trusted,
        itemStyle: { color: COLORS.trusted },
      },
      {
        name: '存疑',
        type: 'bar',
        stack: 'risk',
        data: suspicious,
        itemStyle: { color: COLORS.suspicious },
      },
      {
        name: '高风险',
        type: 'bar',
        stack: 'risk',
        data: high_risk,
        itemStyle: { color: COLORS.high_risk },
      },
    ],
  }

  chart.setOption(option)
}

onMounted(() => {
  render()
  window.addEventListener('resize', () => chart?.resize())
})

watch(
  () => props.items,
  () => render(),
  { deep: true }
)
</script>

<template>
  <div ref="el" style="width: 100%; height: 320px" />
</template>

