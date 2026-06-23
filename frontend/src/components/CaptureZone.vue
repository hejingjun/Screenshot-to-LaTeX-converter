<script setup>
import { ref, onMounted, onUnmounted, inject } from 'vue'
import { useAppStore } from '../stores/app'
import { getApi } from '../composables/usePywebview'

const store = useAppStore()
const dragover = ref(false)
const fileInput = ref(null)
const loading = ref(false)
const showToast = inject('toast')

async function handleFile(file) {
  if (!file || !file.type.startsWith('image/')) { showToast('Not an image', 'error'); return }
  const reader = new FileReader()
  reader.onload = async (e) => {
    const dataUrl = e.target.result
    loading.value = true
    try {
      const api = await getApi()
      if (api) {
        const b64 = dataUrl.split(',')[1]
        store.setResult(await api.recognize_b64(b64), dataUrl)
      }
    } catch (e) { showToast('Recognition failed', 'error') }
    finally { loading.value = false }
  }
  reader.readAsDataURL(file)
}

function onFileChange(e) { if (e.target.files[0]) handleFile(e.target.files[0]); e.target.value = '' }
function onDrop(e) { e.preventDefault(); dragover.value = false; if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]) }
function onPaste(e) { const items = e.clipboardData?.items; if (!items) return; for (const item of items) { if (item.type.startsWith('image/')) { e.preventDefault(); handleFile(item.getAsFile()); return } } }

onMounted(() => document.addEventListener('paste', onPaste))
onUnmounted(() => document.removeEventListener('paste', onPaste))
</script>
<template>
  <div class="upload-zone" :class="{ dragover }" @dragover.prevent="dragover = true" @dragleave="dragover = false" @drop="onDrop" @click="fileInput?.click()">
    <input ref="fileInput" type="file" accept="image/*" hidden @change="onFileChange" />
    <div class="upload-icon">
      <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/></svg>
    </div>
    <div class="upload-title">点击上传 / 拖拽图片 / <kbd>Ctrl+V</kbd> 粘贴截图</div>
    <div class="upload-hint">支持 PNG / JPG / BMP / WebP 格式</div>
    <div v-if="loading" class="loading-overlay">
      <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" class="spin"><line x1="12" y1="2" x2="12" y2="6"/><line x1="12" y1="18" x2="12" y2="22"/><line x1="4.93" y1="4.93" x2="7.76" y2="7.76"/><line x1="16.24" y1="16.24" x2="19.07" y2="19.07"/><line x1="2" y1="12" x2="6" y2="12"/><line x1="18" y1="12" x2="22" y2="12"/><line x1="4.93" y1="19.07" x2="7.76" y2="16.24"/><line x1="16.24" y1="7.76" x2="19.07" y2="4.93"/></svg>
      <span>识别中...</span>
    </div>
  </div>
</template>
<style scoped>
.upload-zone { position: relative; border: 1.5px dashed rgba(255,255,255,0.1); border-radius: 16px; padding: 2rem 1.25rem; text-align: center; cursor: pointer; background: var(--bg-card); transition: all 0.25s ease; }
.upload-zone:hover, .upload-zone.dragover { border-color: var(--glass-border-hover); background: var(--accent-subtle); box-shadow: 0 0 30px var(--accent-glow); }
.upload-icon { display: inline-flex; padding: 0.75rem; border-radius: 16px; background: var(--accent-subtle); color: var(--accent); margin-bottom: 0.75rem; }
.upload-title { font-size: 0.88rem; font-weight: 500; color: var(--text); margin-bottom: 0.15rem; }
.upload-title kbd { display: inline-block; padding: 0.05rem 0.4rem; border-radius: 4px; background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.1); font-size: 0.75rem; color: var(--text-dim); font-family: inherit; }
.upload-hint { font-size: 0.72rem; color: var(--text-faint); margin-top: 0.25rem; }
.loading-overlay { position: absolute; inset: 0; background: rgba(12,14,23,0.85); backdrop-filter: blur(6px); display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.75rem; border-radius: 16px; font-size: 0.85rem; color: var(--text-dim); }
.spin { animation: spin 1s linear infinite; } @keyframes spin { to { transform: rotate(360deg); } }
</style>
