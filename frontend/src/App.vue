<script setup lang="ts">
import { useRoute, useRouter } from 'vue-router'
import { computed, onMounted, ref, watch } from 'vue'
import { getMe } from './api/client'
import { clearToken, getToken } from './auth'

const route = useRoute()
const router = useRouter()

const active = computed(() => route.name)
const displayName = ref<string | null>(null)

async function refreshUser() {
  if (!getToken()) {
    displayName.value = null
    return
  }
  try {
    const m = await getMe()
    displayName.value = m.username
  } catch {
    displayName.value = null
    clearToken()
  }
}

function logout() {
  clearToken()
  displayName.value = null
  router.push({ name: 'home' })
}

onMounted(refreshUser)
watch(
  () => route.fullPath,
  () => {
    refreshUser()
  },
)

function goCompare() {
  router.push({ name: 'compare' })
}

function goPropagation() {
  router.push({ name: 'propagation' })
}

function goWorkflow() {
  router.push({ name: 'workflow' })
}
</script>

<template>
  <div class="appShell">
    <header class="topBar">
      <div class="brand" @click="$router.push({ name: 'home' })" role="button" tabindex="0">
        <div class="brandTitle">TruthLens</div>
        <div class="brandSub">涉华报道多源核验</div>
      </div>

      <nav class="navDesktop">
        <router-link class="navLink" :class="{ active: active === 'home' }" :to="{ name: 'home' }">
          首页
        </router-link>
        <router-link class="navLink" :class="{ active: active === 'analyze' }" :to="{ name: 'analyze' }">
          主动分析
        </router-link>
        <router-link class="navLink" :class="{ active: active === 'compare' }" :to="{ name: 'compare' }">
          多源对比
        </router-link>
        <router-link
          class="navLink"
          :class="{ active: active === 'propagation' }"
          :to="{ name: 'propagation' }"
        >
          传播图
        </router-link>
        <router-link
          class="navLink"
          :class="{ active: active === 'workflow' }"
          :to="{ name: 'workflow' }"
        >
          工作流
        </router-link>
        <router-link
          class="navLink"
          :class="{ active: active === 'dashboard' }"
          :to="{ name: 'dashboard' }"
        >
          大屏
        </router-link>
        <router-link
          v-if="!displayName"
          class="navLink"
          :class="{ active: active === 'login' }"
          :to="{ name: 'login' }"
        >
          登录
        </router-link>
        <template v-else>
          <router-link class="navLink" :class="{ active: active === 'profile' }" :to="{ name: 'profile' }">
            {{ displayName }}
          </router-link>
          <button type="button" class="navBtnPlain" @click="logout">退出</button>
        </template>
      </nav>
    </header>

    <main class="main">
      <router-view />
    </main>

    <nav class="navMobile">
      <button class="navBtn" :class="{ active: active === 'home' }" @click="$router.push({ name: 'home' })">
        首页
      </button>
      <button class="navBtn" :class="{ active: active === 'analyze' }" @click="$router.push({ name: 'analyze' })">
        分析
      </button>
      <button class="navBtn" :class="{ active: active === 'compare' }" @click="goCompare">对比</button>
      <button class="navBtn" :class="{ active: active === 'propagation' }" @click="goPropagation">传播图</button>
      <button class="navBtn" :class="{ active: active === 'workflow' }" @click="goWorkflow">工作流</button>
    </nav>
  </div>
</template>
