import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import Components from 'unplugin-vue-components/vite'
import { VantResolver } from '@vant/auto-import-resolver'
import { resolve } from 'path'
// export const API_BASE_URL = 'http://127.0.0.1:8000';
//export const API_BASE_URL = 'http://172.17.100.47:8000';
export const API_BASE_URL = 'http://localhost:8000';
export default defineConfig({
  plugins: [
    vue(),
    Components({
      resolvers: [VantResolver()],
    }),
  ],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
    },
  },
  server: {
    port: 5173,
    proxy: {
      // 代理API请求到Django后端
      '/api': {
        target: `${API_BASE_URL}`,
        changeOrigin: true,
        secure: false,
      },
      // 代理静态资源请求到Django后端
      '/media': {
        target: `${API_BASE_URL}/media/`,
        changeOrigin: true,
        secure: false,
      },
      // 代理上传文件请求（处理大小写）
      '/upload': {
        target: `${API_BASE_URL}`,
        changeOrigin: true,
        secure: false,
      },
      '/Upload': {
        target: `${API_BASE_URL}`,
        changeOrigin: true,
        secure: false,
      },
      // 代理admin请求到Django后端
      '/admin': {
        target: `${API_BASE_URL}`,
        changeOrigin: true,
        secure: false,
      }
    }
  },
})