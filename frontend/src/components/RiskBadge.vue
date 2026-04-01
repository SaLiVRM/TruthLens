<script setup lang="ts">
import { computed } from 'vue'
import type { RiskBucket } from '../api/types'

const props = defineProps<{
  bucket?: RiskBucket | string | null
}>()

const normalized = computed(() => (props.bucket || '').toString())

const style = computed(() => {
  const b = normalized.value.toLowerCase()
  if (b.includes('high')) return { background: '#FEE', color: '#C62828', borderColor: '#C62828' }
  if (b.includes('susp')) return { background: '#FFF7E1', color: '#F9A825', borderColor: '#F9A825' }
  return { background: '#EEF8EF', color: '#2E7D32', borderColor: '#2E7D32' }
})
</script>

<template>
  <span class="badge" :style="style">
    {{ bucket || '-' }}
  </span>
</template>

<style scoped>
.badge {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  border: 1px solid;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.2px;
}
</style>

