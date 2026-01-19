<template>
  <div class="login-container">
    <div class="login-form">
      <h2 class="login-title">登录</h2>
      
      <van-cell-group>
        <van-field
          v-model="username"
          name="username"
          label="用户名"
          placeholder="请输入用户名"
          left-icon="user-o"
        />
        <van-field
          v-model="password"
          type="password"
          name="password"
          label="密码"
          placeholder="请输入密码"
          left-icon="lock-o"
        />
      </van-cell-group>
      
      <!-- 错误提示 -->
      <van-cell-group v-if="errorMessage">
        <van-cell class="error-message">
          <template #title>
            <van-icon name="cross-circle-o" color="#ee0a24" />
            <span>{{ errorMessage }}</span>
          </template>
        </van-cell>
      </van-cell-group>
      
      <div class="login-button">
        <van-button type="primary" block :loading="loading" @click="handleLogin">
          登录
        </van-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { showToast } from 'vant'
import { login, getCsrfToken } from '@/api'

const router = useRouter()
const route = useRoute()
const username = ref('')
const password = ref('')
const errorMessage = ref('')
const loading = ref(false)

// 登录方法
const handleLogin = async () => {
  // 简单校验
  if (!username.value.trim() || !password.value.trim()) {
    errorMessage.value = '请输入用户名和密码'
    return
  }

  loading.value = true
  errorMessage.value = ''

  try {
    // 先获取CSRF token
    await getCsrfToken()
    
    // 调用后端登录接口
    const response = await login(username.value, password.value)

    if (response.success) {
      // 保存用户信息到localStorage
      if (response.token) {
        localStorage.setItem('token', response.token)
        // 设置token有效期为7天
        const tokenExpiry = Date.now() + 7 * 24 * 60 * 60 * 1000;
        localStorage.setItem('tokenExpiry', tokenExpiry.toString());
      }
      if (response.user) {
        localStorage.setItem('user', JSON.stringify(response.user))
      }
      
      showToast('登录成功')
      const redirect = route.query.redirect as string | undefined
      if (redirect && !redirect.startsWith('/case/')) {
        router.replace(redirect)
        return
      }
      router.push('/cart')
    } else {
      errorMessage.value = response.message || '用户名或密码错误'
    }
  } catch (error: any) {
    errorMessage.value = error.response?.data?.message || '登录失败，请稍后重试'
    console.error('登录错误:', error)
  } finally {
    loading.value = false
  }
}
</script>

<style lang="scss">
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 100vh;
  background-color: #f5f5f5;
  padding: 20px;
}

.login-form {
  width: 100%;
  max-width: 400px;
  background-color: #fff;
  border-radius: 8px;
  padding: 30px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.login-title {
  text-align: center;
  margin-bottom: 30px;
  color: #323233;
  font-size: 24px;
  font-weight: 600;
}

.login-button {
  margin-top: 20px;
}

.error-message {
  color: #ee0a24;
  font-size: 14px;
  padding: 10px 0;
  
  .van-icon {
    margin-right: 5px;
  }
}
</style>
