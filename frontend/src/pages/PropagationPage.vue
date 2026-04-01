<script setup lang="ts">
import { useRouter } from 'vue-router'
import PropagationGraph from '../components/PropagationGraph.vue'

const router = useRouter()
</script>

<template>
  <div class="page">
    <div class="topRow">
      <button class="btnGhost" @click="router.push({ name: 'home' })">返回</button>
      <div class="title">传播路径示意（小白版）</div>
    </div>

    <section class="card">
      <div class="subNote">以下为传播结构示意，非实时社交数据</div>
      <PropagationGraph />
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

.title {
  font-weight: 950;
  font-size: 16px;
  color: #1a1a1a;
}

.card {
  background: #ffffff;
  border: 1px solid #e9edf2;
  border-radius: 12px;
  padding: 14px;
}

.subNote {
  color: #5c6b7a;
  font-weight: 900;
  font-size: 12px;
  margin-bottom: 10px;
}
</style>

