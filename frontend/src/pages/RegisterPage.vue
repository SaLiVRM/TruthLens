<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { registerUser } from '../api/client'
import { setToken } from '../auth'

const router = useRouter()
const username = ref('')
const password = ref('')
const err = ref<string | null>(null)
const loading = ref(false)

async function onSubmit() {
  loading.value = true
  err.value = null
  try {
    const res = await registerUser(username.value.trim(), password.value)
    setToken(res.access_token)
    router.push({ name: 'home' })
  } catch (e: any) {
    err.value = e?.message || '注册失败'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="page">
    <h1 class="title">注册</h1>
    <section class="card">
      <div class="field">
        <label class="label">用户名</label>
        <input v-model="username" class="input" autocomplete="username" />
      </div>
      <div class="field">
        <label class="label">密码（至少 4 位）</label>
        <input v-model="password" type="password" class="input" autocomplete="new-password" />
      </div>
      <button type="button" class="btnPrimary" :disabled="loading" @click="onSubmit">注册并登录</button>
      <p v-if="err" class="err">{{ err }}</p>
      <router-link class="link" :to="{ name: 'login' }">已有账号？登录</router-link>
    </section>
  </div>
</template>

<style scoped>
.page {
  padding: 20px;
  max-width: 420px;
  margin: 0 auto;
}
.title {
  font-size: 22px;
  margin-bottom: 16px;
}
.card {
  background: #fff;
  border: 1px solid #e9edf2;
  border-radius: 12px;
  padding: 16px;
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
.input {
  width: 100%;
  box-sizing: border-box;
  height: 40px;
  padding: 0 12px;
  border-radius: 10px;
  border: 1px solid #e9edf2;
}
.btnPrimary {
  width: 100%;
  height: 44px;
  margin-top: 8px;
  border: none;
  border-radius: 10px;
  background: #1565c0;
  color: #fff;
  font-weight: 900;
  cursor: pointer;
}
.err {
  color: #b00020;
  font-size: 13px;
  margin-top: 10px;
}
.link {
  display: inline-block;
  margin-top: 14px;
  color: #1565c0;
  font-weight: 800;
}
</style>
