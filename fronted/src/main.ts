import { createApp } from 'vue'
import { pinia } from './stores/app'
import './styles/tokens.css'
import './styles/ui.css'
import App from './App.vue'

createApp(App).use(pinia).mount('#app')
