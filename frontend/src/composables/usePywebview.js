import { ref, onMounted } from 'vue'

const api = ref(null)
const isDesktop = ref(false)
const ready = ref(false)

function waitForPywebview() {
  return new Promise((resolve) => {
    if (window.pywebview && window.pywebview.api) {
      resolve(window.pywebview.api)
      return
    }
    const handler = () => {
      if (window.pywebview && window.pywebview.api) {
        window.removeEventListener('pywebviewready', handler)
        resolve(window.pywebview.api)
      }
    }
    window.addEventListener('pywebviewready', handler)
    setTimeout(() => {
      if (!window.pywebview) resolve(null)
    }, 3000)
  })
}

// Shared impl for both store and composable
export async function getApi() {
  if (api.value) return api.value
  const result = await waitForPywebview()
  api.value = result
  isDesktop.value = !!result
  ready.value = true
  return result
}

// Vue composable: delegates to getApi
export function usePywebview() {
  onMounted(async () => {
    if (!ready.value) await getApi()
  })

  return { api, isDesktop, ready }
}
