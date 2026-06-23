<script setup>
import { ref, watch, nextTick, onMounted, onUpdated, inject } from 'vue'
import { useAppStore } from '../stores/app'
import { storeToRefs } from 'pinia'
import katex from 'katex'

const store = useAppStore()
const { currentLatex, currentImage, hasResult, activeTab } = storeToRefs(store)
const formulaEl = ref(null)
const copied = ref(false)
const showToast = inject('toast')

function renderKatex() {
  if (!formulaEl.value || !currentLatex.value) return
  try {
    katex.render(currentLatex.value, formulaEl.value, {
      displayMode: true,
      throwOnError: false,
      trust: true,
    })
  } catch {
    formulaEl.value.textContent = currentLatex.value
  }
}

let lastLatex = ''
function tryRender() {
  if (!formulaEl.value || !currentLatex.value) return
  if (currentLatex.value === lastLatex && formulaEl.value.textContent) return
  lastLatex = currentLatex.value
  renderKatex()
}
watch(currentLatex, () => nextTick(tryRender))
watch(hasResult, (v) => { if (v) nextTick(tryRender) })
onMounted(() => nextTick(tryRender))
onUpdated(() => { if (hasResult.value) nextTick(tryRender) })

async function copy(text) {
  try {
    await navigator.clipboard.writeText(text)
    copied.value = true; setTimeout(() => { copied.value = false }, 1500)
    showToast('Copied!')
  } catch (e) {
    console.error('Copy failed:', e)
    showToast('Copy failed', 'error')
  }
}
function clearResult() { store.clearResult(); store.activeTab = 'render' }

const copyModes = [
  { key: 'latex', label: '复制 LaTeX', icon: 'copy', fmt: (t) => t },
  { key: 'inline', label: '行内公式', icon: 'edit', fmt: (t) => `$${t}$` },
  { key: 'display', label: '行间公式', icon: 'file', fmt: (t) => `\\[${t}\\]` },
]
</script>
<template>
  <transition name="fade">
    <div v-if="hasResult" class="result-card">
      <div class="result-tabs">
        <button class="result-tab" :class="{ active: activeTab === 'render' }" @click="store.activeTab = 'render'">公式预览</button>
        <button class="result-tab" :class="{ active: activeTab === 'latex' }" @click="store.activeTab = 'latex'">LaTeX 代码</button>
        <button class="result-close-btn" @click="clearResult" title="关闭">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="result-body">
        <div class="tab-panel" :class="{ active: activeTab === 'render' }"><div class="formula-area" ref="formulaEl"></div></div>
        <div class="tab-panel" :class="{ active: activeTab === 'latex' }"><div class="latex-area">{{ currentLatex }}</div></div>
      </div>
      <div class="result-actions">
        <button
          v-for="mode in copyModes"
          :key="mode.key"
          class="btn"
          :class="{ 'btn-primary': mode.key === 'latex', 'btn-copied': copied && mode.key === 'latex' }"
          @click="copy(mode.fmt(currentLatex))"
        >
          <svg v-if="mode.key === 'latex'" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="9" y="9" width="13" height="13"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
          <svg v-else-if="mode.key === 'inline'" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
          <svg v-else width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
          {{ mode.key === 'latex' && copied ? '已复制!' : mode.label }}
        </button>
      </div>
    </div>
  </transition>
</template>
