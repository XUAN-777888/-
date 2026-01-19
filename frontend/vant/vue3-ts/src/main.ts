import { createApp } from 'vue'
import App from './App.vue'
import 'vant/es/toast/style'
import router from './router'

const app = createApp(App)

// 添加路由调试
router.beforeEach((to, from, next) => {
  console.log('路由切换:', from.path, '->', to.path)
  console.log('路由对象:', to)
  next()
})

app.use(router)
app.mount('#app')