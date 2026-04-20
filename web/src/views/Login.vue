<template>
  <div class="flex justify-center items-center min-h-[80vh] px-4">
    <div class="w-full max-w-sm border border-gray-200 rounded-xl p-8 bg-white shadow-sm">
      <h2 class="text-center text-2xl font-bold mb-6">登录</h2>
      <form @submit.prevent="handleLogin" class="space-y-4">
        <div>
          <label class="block mb-1 font-semibold text-sm">用户名</label>
          <input v-model="form.username" type="text" required placeholder="请输入用户名"
                 class="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition" />
        </div>
        <div>
          <label class="block mb-1 font-semibold text-sm">密码</label>
          <input v-model="form.password" type="password" required placeholder="请输入密码"
                 class="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition" />
        </div>
        <p v-if="error" class="text-red-500 text-sm">{{ error }}</p>
        <button type="submit" :disabled="loading"
                class="w-full py-2.5 rounded-lg bg-indigo-600 text-white font-semibold text-sm transition hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed">
          {{ loading ? '登录中...' : '登录' }}
        </button>
      </form>
      <p class="text-center mt-4 text-sm text-gray-500">还没有账号？<router-link to="/register" class="text-indigo-600 font-medium hover:underline">立即注册</router-link></p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { getLoginRedirect } from '../router'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const form = reactive({ username: '', password: '' })
const loading = ref(false)
const error = ref('')

async function handleLogin() {
  loading.value = true
  error.value = ''
  try {
    await authStore.login(form.username, form.password)
    // 优先从 URL query 读取 redirect，否则从路由守卫记录
    const redirect = (route.query.redirect as string) || getLoginRedirect()
    router.push(redirect)
  } catch (e: any) {
    error.value = e.response?.data?.detail || '登录失败，请检查用户名和密码'
  } finally {
    loading.value = false
  }
}
</script>
