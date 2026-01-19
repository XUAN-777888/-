<template>
  <div id="app">
    <router-view />
  </div>
</template>

<script lang="ts" setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'

const router = useRouter()

onMounted(() => {
  console.log('App.vue mounted, 当前路径:', window.location.hash)
  
  // 检查用户是否登录
  const isLoggedIn = localStorage.getItem('user') !== null
  
  // 如果未登录，强制跳转到登录页
  if (!isLoggedIn) {
    console.log('用户未登录，重定向到登录页')
    router.replace('/login')
  } else if (window.location.hash === '#/home' || window.location.hash === '#/') {
    // 已登录用户，如果是首页则重定向到案例详情页
    console.log('已登录用户，重定向到案例详情页')
    router.replace('/case/17d95eef-dd15-4bc3-b8bf-0eee754bd785')
  }
})
</script>

<style>
body {
  font-size: 16px;
  background-color: #f8f8f8;
  -webkit-font-smoothing: antialiased;
  margin: 0;
  padding: 0;
}
</style>