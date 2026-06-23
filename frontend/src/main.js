import { createApp } from 'vue'
import { createPinia } from 'pinia'
import 'katex/dist/katex.min.css'
import App from './App.vue'
import './assets/styles.css'

const app = createApp(App)
app.use(createPinia())
app.mount('#app')
