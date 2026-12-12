import { createApp } from 'vue'
import '@fontsource-variable/plus-jakarta-sans'
import '@fontsource-variable/jetbrains-mono'
import './style.css'
import './lib/tema.js'
import App from './App.vue'
import { router } from './router.js'

createApp(App).use(router).mount('#app')
