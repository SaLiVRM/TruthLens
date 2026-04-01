<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  getMe,
  getUserAnalysis,
  getUserFavorites,
  getUserHistory,
} from '../api/client'
import { clearToken, getToken } from '../auth'

const router = useRouter()
const tab = ref<'history' | 'favorites' | 'analysis'>('history')
const me = ref<{ id: number; username: string } | null>(null)
const historyItems = ref<any[]>([])
const favoriteItems = ref<any[]>([])
const analysisItems = ref<any[]>([])
const err = ref<string | null>(null)

async function load() {
  if (!getToken()) {
    router.push({ name: 'login' })
    return
  }
  err.value = null
  try {
    me.value = await getMe()
    const [h, f, a] = await Promise.all([getUserHistory(), getUserFavorites(), getUserAnalysis()])
    historyItems.value = h.items || []
    favoriteItems.value = f.items || []
    analysisItems.value = a.items || []
  } catch (e: any) {
    err.value = e?.message || '加载失败'
    if (String(e?.message || '').includes('401')) {
      clearToken()
      router.push({ name: 'login' })
    }
  }
}

function logout() {
  clearToken()
  router.push({ name: 'home' })
}

function goArticle(id: number) {
  router.push({ name: 'article', params: { id } })
}

onMounted(load)
</script>

<template>
  <div class="page">
    <div class="headRow">
      <h1 class="title">个人中心</h1>
      <button type="button" class="btnGhost" @click="logout">退出</button>
    </div>
    <p v-if="me" class="sub">用户：{{ me.username }}</p>
    <p v-if="err" class="err">{{ err }}</p>

    <div class="tabs">
      <button type="button" :class="{ on: tab === 'history' }" @click="tab = 'history'">浏览历史</button>
      <button type="button" :class="{ on: tab === 'favorites' }" @click="tab = 'favorites'">收藏</button>
      <button type="button" :class="{ on: tab === 'analysis' }" @click="tab = 'analysis'">分析记录</button>
    </div>

    <section v-if="tab === 'history'" class="card">
      <div v-if="!historyItems.length" class="muted">暂无记录</div>
      <ul v-else class="list">
        <li v-for="it in historyItems" :key="it.article_id + (it.viewed_at || '')">
          <button type="button" class="linkbtn" @click="goArticle(it.article_id)">{{ it.title }}</button>
          <span class="meta">{{ it.viewed_at }}</span>
        </li>
      </ul>
    </section>

    <section v-else-if="tab === 'favorites'" class="card">
      <div v-if="!favoriteItems.length" class="muted">暂无收藏</div>
      <ul v-else class="list">
        <li v-for="it in favoriteItems" :key="it.article_id">
          <button type="button" class="linkbtn" @click="goArticle(it.article_id)">{{ it.title }}</button>
        </li>
      </ul>
    </section>

    <section v-else class="card">
      <div v-if="!analysisItems.length" class="muted">暂无主动分析记录（登录后在「主动分析」提交会记入）</div>
      <ul v-else class="list">
        <li v-for="it in analysisItems" :key="it.id">
          <div class="snippet">{{ it.input_text?.slice(0, 120) }}…</div>
          <pre class="pre">{{ JSON.stringify(it.result, null, 2).slice(0, 400) }}…</pre>
          <div class="meta">{{ it.created_at }}</div>
        </li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
.page {
  padding: 16px;
  max-width: 800px;
  margin: 0 auto;
  padding-bottom: 88px;
}
.headRow {
  display: flex;
  justify-content: space-between;
  align-items: center;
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
  cursor: pointer;
  font-weight: 800;
}
.sub {
  color: #5c6b7a;
  font-size: 13px;
}
.err {
  color: #b00020;
}
.tabs {
  display: flex;
  gap: 8px;
  margin: 14px 0;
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
.card {
  border: 1px solid #e9edf2;
  border-radius: 12px;
  padding: 14px;
  background: #fff;
}
.list {
  list-style: none;
  margin: 0;
  padding: 0;
}
.list li {
  padding: 10px 0;
  border-bottom: 1px solid #eef2f6;
}
.linkbtn {
  border: none;
  background: none;
  color: #1565c0;
  font-weight: 800;
  cursor: pointer;
  text-align: left;
  padding: 0;
}
.meta {
  display: block;
  font-size: 11px;
  color: #5c6b7a;
  margin-top: 4px;
}
.muted {
  color: #5c6b7a;
}
.snippet {
  font-size: 13px;
}
.pre {
  font-size: 11px;
  background: #f6f8fa;
  padding: 8px;
  border-radius: 8px;
  overflow: auto;
  max-height: 160px;
}
</style>
