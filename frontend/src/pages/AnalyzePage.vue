<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import type { AnalyzeResponse } from '../api/types'
import { analyzeArticle } from '../api/client'
import RiskBadge from '../components/RiskBadge.vue'

const router = useRouter()

const mode = ref<'url' | 'text'>('text')
const url = ref('')
const text = ref('')
const loading = ref(false)
const err = ref<string | null>(null)
const result = ref<AnalyzeResponse | null>(null)

async function onSubmit() {
  loading.value = true
  err.value = null
  result.value = null
  try {
    const body =
      mode.value === 'url' ? { url: url.value.trim() } : { text: text.value.trim() }
    if (mode.value === 'url' && !body.url) {
      err.value = '请输入 URL'
      return
    }
    if (mode.value === 'text' && !body.text) {
      err.value = '请输入正文'
      return
    }
    result.value = await analyzeArticle(body)
  } catch (e: any) {
    err.value = e?.message || '分析失败'
  } finally {
    loading.value = false
  }
}

function goArticle() {
  if (result.value?.article_id) {
    router.push({ name: 'article', params: { id: result.value.article_id } })
  }
}
</script>

<template>
  <div class="page">
    <div class="topRow">
      <button class="btnGhost" @click="router.push({ name: 'home' })">返回</button>
      <h1 class="title">主动分析</h1>
    </div>

    <section class="card">
      <div class="tabs">
        <button type="button" :class="{ on: mode === 'text' }" @click="mode = 'text'">粘贴正文</button>
        <button type="button" :class="{ on: mode === 'url' }" @click="mode = 'url'">新闻 URL</button>
      </div>

      <div v-if="mode === 'url'" class="field">
        <label class="label">URL</label>
        <input v-model="url" class="input" placeholder="https://..." />
      </div>
      <div v-else class="field">
        <label class="label">正文</label>
        <textarea v-model="text" class="textarea" rows="10" placeholder="粘贴新闻全文或片段…" />
      </div>

      <div class="actions">
        <button type="button" class="btnPrimary" :disabled="loading" @click="onSubmit">
          {{ loading ? '分析中…' : '开始分析' }}
        </button>
      </div>

      <div v-if="err" class="err">{{ err }}</div>
    </section>

    <section v-if="result" class="card out">
      <div class="outHead">
        <h2 class="outTitle">分析结果</h2>
        <RiskBadge v-if="result.risk_level" :bucket="result.risk_level as any" />
      </div>
      <div class="scoreLine">FakeScore：<strong>{{ result.fake_score }}</strong> / 100</div>
      <div class="block">
        <div class="bk">摘要</div>
        <p>{{ result.summary }}</p>
      </div>
      <div class="block">
        <div class="bk">风险原因</div>
        <ul>
          <li v-for="(r, i) in result.reasons" :key="i">{{ r }}</li>
        </ul>
      </div>
      <div class="block">
        <div class="bk">语义</div>
        <p>
          夸张：{{ result.semantic.exaggeration }}；煽动性：{{ result.semantic.inflammatory_language }}；S={{
            result.semantic.semantic_hype_score
          }}
        </p>
      </div>
      <div v-if="result.related?.length" class="block">
        <div class="bk">相关</div>
        <ul class="rels">
          <li v-for="r in result.related" :key="r.id">
            <button type="button" class="linkish" @click="router.push({ name: 'article', params: { id: r.id } })">
              {{ r.title }}
            </button>
          </li>
        </ul>
      </div>
      <button type="button" class="btnSecondary" @click="goArticle">打开完整分析页</button>
    </section>
  </div>
</template>

<style scoped>
.page {
  padding: 16px;
  max-width: 720px;
  margin: 0 auto;
  padding-bottom: 88px;
}

.topRow {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.title {
  font-size: 20px;
  margin: 0;
}

.btnGhost {
  height: 36px;
  padding: 0 12px;
  border-radius: 10px;
  border: 1px solid #e9edf2;
  background: #fff;
  font-weight: 800;
  cursor: pointer;
}

.card {
  background: #fff;
  border: 1px solid #e9edf2;
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 14px;
}

.tabs {
  display: flex;
  gap: 8px;
  margin-bottom: 14px;
}

.tabs button {
  flex: 1;
  padding: 10px;
  border-radius: 10px;
  border: 1px solid #e9edf2;
  background: #f6f8fa;
  font-weight: 800;
  cursor: pointer;
}

.tabs button.on {
  background: #1565c0;
  color: #fff;
  border-color: #1565c0;
}

.field {
  margin-bottom: 12px;
}

.label {
  display: block;
  font-size: 12px;
  font-weight: 800;
  color: #5c6b7a;
  margin-bottom: 6px;
}

.input,
.textarea {
  width: 100%;
  box-sizing: border-box;
  border: 1px solid #e9edf2;
  border-radius: 10px;
  padding: 10px;
  font-size: 14px;
}

.textarea {
  resize: vertical;
  font-family: inherit;
}

.actions {
  margin-top: 12px;
}

.btnPrimary {
  height: 44px;
  padding: 0 18px;
  border-radius: 10px;
  border: none;
  background: #1565c0;
  color: #fff;
  font-weight: 900;
  cursor: pointer;
}

.btnPrimary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.err {
  margin-top: 12px;
  color: #b00020;
  font-weight: 700;
}

.outHead {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 8px;
}

.outTitle {
  margin: 0;
  font-size: 18px;
}

.scoreLine {
  margin-bottom: 12px;
  font-size: 15px;
}

.block {
  margin-bottom: 12px;
  font-size: 14px;
  line-height: 1.5;
}

.bk {
  font-weight: 900;
  font-size: 12px;
  color: #5c6b7a;
  margin-bottom: 4px;
}

.rels {
  margin: 0;
  padding-left: 18px;
}

.linkish {
  border: none;
  background: none;
  padding: 0;
  color: #1565c0;
  font-weight: 700;
  cursor: pointer;
  text-align: left;
  text-decoration: underline;
}

.btnSecondary {
  margin-top: 12px;
  height: 40px;
  padding: 0 14px;
  border-radius: 10px;
  border: 1px solid #1565c0;
  background: #fff;
  color: #1565c0;
  font-weight: 900;
  cursor: pointer;
}
</style>
