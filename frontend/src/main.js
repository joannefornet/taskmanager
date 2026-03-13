import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'

// 既存のCSSを読み込み
import './assets/style.css'

// BootstrapのCSS/JS (npm install bootstrap している場合)
// ※ CDNを利用している場合は index.html 側で読み込まれるため、ここはコメントアウトでも可
import 'bootstrap/dist/css/bootstrap.min.css'
import 'bootstrap'

const app = createApp(App)

app.use(createPinia())
app.use(router)

app.mount('#app')
