<script setup lang="ts">
import type { ArticleListItem } from '../api/types'
import RiskBadge from './RiskBadge.vue'

defineProps<{
  item: ArticleListItem
}>()
</script>

<template>
  <article class="card">
    <div v-if="item.image_url" class="thumbWrap">
      <img class="thumb" :src="item.image_url" alt="" loading="lazy" />
    </div>
    <div v-else class="thumbPh" aria-hidden="true" />
    <div class="topRow">
      <div class="title">{{ item.title }}</div>
      <RiskBadge class="risk" :bucket="item.bucket as any" />
    </div>

    <div class="meta">
      <span class="label">来源：</span>
      <span>{{ item.source }}</span>
    </div>
    <div class="meta">
      <span class="label">发布时间：</span>
      <span>{{ item.published_at || '-' }}</span>
    </div>

    <div class="scoreRow">
      <span class="scoreLabel">FakeScore：</span>
      <span class="scoreValue">{{ item.fake_score ?? '-' }}</span>
    </div>

    <div class="preview">{{ item.preview }}</div>
  </article>
</template>

<style scoped>
.card {
  background: #ffffff;
  border: 1px solid #e9edf2;
  border-radius: 12px;
  padding: 14px 14px;
  box-shadow: 0 1px 0 rgba(0, 0, 0, 0.02);
  overflow: hidden;
}

.thumbWrap {
  margin: -14px -14px 10px -14px;
  max-height: 160px;
  overflow: hidden;
  background: #eef2f6;
}

.thumb {
  width: 100%;
  height: 140px;
  object-fit: cover;
  display: block;
}

.thumbPh {
  margin: -14px -14px 10px -14px;
  height: 72px;
  background: linear-gradient(135deg, #e3f2fd, #f5f5f5);
}

.topRow {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}

.title {
  color: #1a1a1a;
  font-size: 15px;
  font-weight: 700;
  line-height: 1.35;
}

.meta {
  margin-top: 6px;
  color: #5c6b7a;
  font-size: 12px;
}

.label {
  font-weight: 700;
  color: #5c6b7a;
}

.scoreRow {
  margin-top: 10px;
  display: flex;
  align-items: baseline;
  gap: 8px;
  color: #1a1a1a;
}

.scoreLabel {
  font-size: 12px;
  color: #5c6b7a;
  font-weight: 700;
}

.scoreValue {
  font-size: 16px;
  font-weight: 900;
}

.preview {
  margin-top: 10px;
  color: #5c6b7a;
  font-size: 12px;
  line-height: 1.55;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
}
</style>

