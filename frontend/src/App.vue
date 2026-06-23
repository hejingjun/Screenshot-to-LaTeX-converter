<script setup>
import { ref, onMounted, watch, provide } from 'vue'
import { useAppStore } from './stores/app'
import { usePywebview, getApi } from './composables/usePywebview'
import CaptureZone from './components/CaptureZone.vue'
import ResultPanel from './components/ResultPanel.vue'
import HistoryList from './components/HistoryList.vue'

const store = useAppStore()
const { isDesktop, ready } = usePywebview()
const toastList = ref([])
let tid = 0

function showToast(msg, type = 'success') {
  const id = ++tid
  toastList.value.push({ id, msg, type })
  setTimeout(() => { toastList.value = toastList.value.filter(t => t.id !== id) }, 2500)
}
provide('toast', showToast)

onMounted(() => {
  document.documentElement.setAttribute('data-theme', store.darkMode ? 'dark' : 'light')
})

watch(ready, (v) => { if (v && isDesktop.value) store.loadHistoryFromBackend() })

function minimize() { getApi().then(a => a?.minimize_to_tray()) }
function quit() { getApi().then(a => a?.quit_app()) }
</script>

<template>
  <div class="titlebar">
    <div class="titlebar-left">
      <span class="titlebar-dot" :class="store.status"></span>
      公式识别
      <span class="titlebar-status">
        {{ store.status === 'ready' ? '已就绪' : store.status === 'error' ? '加载失败' : '加载中...' }}
      </span>
    </div>
    <div class="titlebar-right">
      <button class="titlebar-btn" @click="store.toggleTheme()" title="切换主题">
        <svg v-if="store.darkMode" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>
        <svg v-else width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
      </button>
      <button class="titlebar-btn" @click="minimize" title="隐藏到托盘">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="5" y1="12" x2="19" y2="12"/></svg>
      </button>
      <button class="titlebar-btn close" @click="quit" title="退出">
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
      </button>
    </div>
  </div>

  <div class="section">
    <CaptureZone />
  </div>
  <div class="section" v-if="store.hasResult">
    <ResultPanel />
  </div>
  <div class="section" v-if="store.history.length">
    <div style="padding: 0.4rem 0">
      <HistoryList />
    </div>
  </div>

  <div class="toast-container">
    <div v-for="t in toastList" :key="t.id" class="toast" :class="'toast-' + t.type">{{ t.msg }}</div>
  </div>
</template>

<style scoped>
.titlebar-left { font-size: 0.9rem; font-weight: 600; }
</style>
