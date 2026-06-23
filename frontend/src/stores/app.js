import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { getApi } from '../composables/usePywebview'

export const useAppStore = defineStore('app', () => {
  // State
  const status = ref('loading')        // 'loading' | 'ready' | 'error'
  const currentLatex = ref('')
  const currentImage = ref('')
  const history = ref([])
  const activeTab = ref('render')
  const darkMode = ref(JSON.parse(localStorage.getItem('dark_mode') || 'true'))

  // Computed
  const hasResult = computed(() => !!currentLatex.value)

  function toggleTheme() {
    darkMode.value = !darkMode.value
    localStorage.setItem('dark_mode', JSON.stringify(darkMode.value))
    document.documentElement.setAttribute('data-theme', darkMode.value ? 'dark' : 'light')
  }

  // Actions
  function setResult(latex, image) {
    currentLatex.value = latex
    currentImage.value = image
    addToHistory(latex, image)
  }

  function addToHistory(latex, image) {
    const item = {
      latex,
      image,
      time: new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' }),
    }
    history.value.unshift(item)
    if (history.value.length > 5) history.value.pop()
    persistHistory()
  }

  function clearHistory() {
    history.value = []
    getApi().then(api => api?.clear_history())
  }

  function selectHistoryItem(item) {
    currentLatex.value = item.latex
    currentImage.value = item.image
  }

  function persistHistory() {
    getApi().then(api => {
      if (api && currentLatex.value) {
        api.save_history(currentLatex.value, currentImage.value)
      }
    })
  }

  function clearResult() {
    currentLatex.value = ''
    currentImage.value = ''
  }

  // Load history from Python on startup
  async function loadHistoryFromBackend() {
    const api = await getApi()
    if (!api) return

    try {
      const h = await api.get_history()
      if (h && h.length) {
        history.value = h.slice(0, 5)
      }
    } catch (e) {
      console.error("Failed to load history from backend:", e)
    }

    // Poll model status until ready/error, replacing the old window.onModelReady callback
    pollModelStatus(api)
  }

  async function pollModelStatus(api) {
    for (let i = 0; i < 120; i++) {
      const s = await api.get_model_status()
      if (s === 'ready') { status.value = 'ready'; return }
      if (s === 'error') { status.value = 'error'; return }
      await new Promise(r => setTimeout(r, 1000))
    }
    status.value = 'error'
    console.error('Model load timed out')
  }

  return {
    status, currentLatex, currentImage, history, activeTab, darkMode,
    hasResult,
    setResult, clearResult, clearHistory, selectHistoryItem, loadHistoryFromBackend,
    toggleTheme,
  }
})
