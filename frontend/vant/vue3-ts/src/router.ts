// src/router.ts
import { createRouter, createWebHashHistory } from 'vue-router'

const MOBILE_NAV_TITLE = '利亚德光电股份有限公司素材中心'

const routes = [
  {
    name: 'login',
    path: '/login',
    component: () => import('@/view/user/login.vue'),
    meta: {
      title: '登录'
    }
  },
  {
    name: 'home',
    path: '/home',
    component: () => import('@/view/home/index.vue'),  // 需要创建这个组件
    meta: {
      title: '首页'
    }
  },
  // {
  //   name: 'user',
  //   path: '/user',
  //   component: () => import('@/view/user/index.vue'),
  //   meta: {
  //     title: '会员中心'
  //   }
  // },
  {
    name: 'cart',
    path: '/cart',
    component: () => import('@/view/cart/index.vue'),
    meta: {
      title: '购物车'
    }
  },
  {
    name: 'caseDetail',
    path: '/case/:id',
    component: () => import('@/view/case/CaseDetail.vue'),
    meta: {
      title: '案例详情'
    }
  },
  // {
  //   name: 'goods',
  //   path: '/goods',
  //   component: () => import('@/view/goods/index.vue'),
  //   meta: {
  //     title: '商品详情'
  //   }
  // },
  {
    path: '/',
    redirect: '/login'  // 默认重定向到登录页
  },
  {
    name: 'notFound',
    path: '/:path(.*)+',
    redirect: {
      name: 'home'  // 将 404 重定向到首页而不是商品页
    }
  }
]

const router = createRouter({
  routes,
  history: createWebHashHistory()
})

// 路由前置守卫
router.beforeEach((to, from, next) => {
  document.title = MOBILE_NAV_TITLE

  // if (to.name === 'caseDetail') {
  //   next({ name: 'login', query: { redirect: '/cart' } })
  //   return
  // }

  // 需要登录的页面白名单
  const requiresAuth = ['home', 'user', 'cart', 'caseDetail']

  // 如果页面需要登录且用户未登录
  // 检查localStorage中的用户信息而不是token，因为后端使用Session认证
  if (requiresAuth.includes(to.name as string) && !localStorage.getItem('user')) {
    // 重定向到登录页
    next({ name: 'login' })
  } else {
    // 否则放行
    next()
  }
})

export default router
