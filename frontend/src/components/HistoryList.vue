<script setup>
import { inject } from 'vue'
import { useAppStore } from '../stores/app'
import { storeToRefs } from 'pinia'

const store = useAppStore()
const { history } = storeToRefs(store)
const showToast = inject('toast')

async function copyItem(item) {
  try {
    await navigator.clipboard.writeText(item.latex)
    showToast('Copied!')
  } catch (e) {
    console.error('Copy failed:', e)
    showToast('Copy failed', 'error')
  }
}
</script>
<template>
  <transition name="fade">
    <div v-if="history.length" class="history-section">
      <div class="history-header">
        <span class="history-label">
          <svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
          History
        </span>
        <button class="history-clear-btn" @click="store.clearHistory()">清空</button>
      </div>
      <div class="history-list">
        <div v-for="(item, i) in history" :key="i" class="history-item" @click="store.selectHistoryItem(item)">
          <img v-if="item.image" :src="item.image" class="history-thumb" />
          <div class="history-info">
            <div class="history-formula">{{ item.latex }}</div>
            <div class="history-time">{{ item.time }}</div>
          </div>
          <button class="history-copy-btn" @click.stop="copyItem(item)">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="9" y="9" width="13" height="13"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>
          </button>
        </div>
      </div>
    </div>
  </transition>
</template>
<style scoped>
.history-section { margin-top: 0.75rem; animation: fadeUp 0.35s ease; }
.history-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.5rem; padding: 0 0.25rem; }
.history-label { display: flex; align-items: center; gap: 0.4rem; font-size: 0.72rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-faint); }
.history-clear-btn { background: none; border: none; color: var(--text-faint); font-size: 0.72rem; cursor: pointer; font-family: inherit; transition: color 0.2s; }
.history-clear-btn:hover { color: #ef4444; }
.history-list { display: flex; flex-direction: column; gap: 0.3rem; }
.history-item { display: flex; align-items: center; gap: 0.65rem; padding: 0.5rem 0.7rem; background: var(--bg-card); border: 1px solid var(--glass-border); border-radius: var(--radius-sm); cursor: pointer; transition: all 0.2s ease; }
.history-item:hover { background: var(--bg-card-hover); border-color: rgba(255,255,255,0.12); }
.history-thumb { width: 36px; height: 36px; object-fit: contain; border-radius: 6px; background: #fff; flex-shrink: 0; }
.history-info { flex: 1; min-width: 0; }
.history-formula { font-family: 'JetBrains Mono','Fira Code',Consolas,monospace; font-size: 0.78rem; color: rgba(255,255,255,0.85); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.history-time { font-size: 0.65rem; color: var(--text-faint); margin-top: 0.1rem; }
.history-copy-btn { background: none; border: none; color: var(--text-faint); cursor: pointer; padding: 0.3rem; border-radius: 6px; transition: all 0.2s; }
.history-copy-btn:hover { color: var(--accent); background: var(--accent-subtle); }
@keyframes fadeUp { from { opacity:0; transform:translateY(8px); } to { opacity:1; transform:translateY(0); } }
</style>
