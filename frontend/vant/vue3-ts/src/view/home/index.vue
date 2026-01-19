<template>
  <div class="home">
    <van-nav-bar title="利亚德光电股份有限公司素材中心" />
    
    <div style="padding: 20px;">
      <h1>欢迎使用案例素材管理平台</h1>
      <p>这是一个移动端界面，用于展示和管理案例素材。</p>
      
      <!-- 用户信息显示 -->
      <div style="margin-top: 20px; padding: 15px; background: #f0f9ff; border-radius: 8px;">
        <h3>当前用户信息：</h3>
        <p v-if="userInfo">用户名: {{ userInfo.username }}</p>
        <p v-if="userInfo?.groups?.length">用户组: {{ userInfo.groups.join(', ') }}</p>
      </div>
      
      <div style="margin-top: 30px;">
          <van-button type="primary" block @click="goToGoods">
            前往商品页面（测试路由）
          </van-button>
          
          <van-button type="default" block @click="testApi" style="margin-top: 15px;">
            测试API接口
          </van-button>
          
          <van-button type="success" block @click="goToCart" style="margin-top: 15px;">
            前往购物车
          </van-button>
          
          <van-button type="warning" block @click="goToUser" style="margin-top: 15px;">
            前往用户中心
          </van-button>
          
          <van-button type="danger" block @click="handleLogout" style="margin-top: 15px;">
            退出登录
          </van-button>
        </div>
      
      <!-- 显示当前路由信息 -->
      <div style="margin-top: 30px; padding: 15px; background: #f5f5f5; border-radius: 8px;">
        <h3>当前路由信息：</h3>
        <p>路径: {{ currentPath }}</p>
        <p>完整URL: {{ fullUrl }}</p>
      </div>
    </div>
  </div>
</template>

<script lang="ts" setup>
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { showToast } from 'vant'
import { logout, testApiConnection } from '@/api/index'

const router = useRouter()
const route = useRoute()

const currentPath = ref('')
const fullUrl = ref('')
const userInfo = ref(JSON.parse(localStorage.getItem('user') || 'null'))

onMounted(() => {
  currentPath.value = route.path
  fullUrl.value = window.location.href
  console.log('首页组件已加载，当前路由:', route)
  
  // 检查是否已登录
  if (!localStorage.getItem('user')) {
    router.push('/login')
  }
})

// 退出登录
const handleLogout = async () => {
  try {
    await logout()
    // 清除本地存储的用户信息
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    // 跳转到登录页
    router.push('/login')
    showToast('退出登录成功')
  } catch (error) {
    console.error('退出登录失败:', error)
    showToast('退出登录失败')
  }
}

const goToGoods = () => {
  router.push('/goods')
}

const goToCart = () => {
  router.push('/cart')
}

const goToUser = () => {
  router.push('/user')
}

const testApi = async () => {
  try {
    showToast('测试API...')
    
    // 使用集中化的API函数测试连接
    const data = await testApiConnection()
    console.log('API响应JSON:', data)
    
    showToast(`API连接成功！案例总数: ${data.stats?.total_cases || 0}`)
    
  } catch (error: any) {
    console.error('API测试失败:', error)
    console.error('错误详情:', error.stack)
    
    // 检查是否是CORS错误
    if (error.name === 'TypeError' && error.message.includes('NetworkError')) {
      showToast('API测试失败: 网络错误或CORS问题')
    } else {
      showToast(`API测试失败: ${error.message}`)
    }
  }
}
</script>

<style scoped>
.home {
  min-height: 100vh;
  background-color: white;
}

h1 {
  color: #007d7e;
  margin-bottom: 15px;
}

p {
  color: #666;
  line-height: 1.6;
}
</style>
