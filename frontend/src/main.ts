import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './styles/main.css'
import './styles/refinements.css'
import './styles/biotech.css'
import './styles/ark-pixel.css'
import './styles/compact-ui.css'

createApp(App).use(router).mount('#app')
