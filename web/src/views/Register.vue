<template>
  <div class="flex justify-center items-center min-h-[80vh] px-4">
    <div class="w-full max-w-sm border border-gray-200 rounded-xl p-8 bg-white shadow-sm">
      <h2 class="text-center text-2xl font-bold mb-6">注册</h2>
      <form @submit.prevent="handleRegister" class="space-y-4">
        <div>
          <label class="block mb-1 font-semibold text-sm">用户名</label>
          <input v-model="form.username" type="text" required placeholder="请输入用户名"
                 class="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition" />
        </div>
        <div>
          <label class="block mb-1 font-semibold text-sm">邮箱</label>
          <input v-model="form.email" type="email" required placeholder="请输入邮箱"
                 class="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition" />
        </div>
        <div>
          <label class="block mb-1 font-semibold text-sm">昵称</label>
          <input v-model="form.nickname" type="text" placeholder="可选"
                 class="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition" />
        </div>
        <div>
          <label class="block mb-1 font-semibold text-sm">密码</label>
          <input v-model="form.password" type="password" required placeholder="请输入密码"
                 class="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent transition" />
        </div>
        <p v-if="error" class="text-red-500 text-sm">{{ error }}</p>
        <p v-if="success" class="text-green-500 text-sm">注册成功！正在跳转登录...</p>
        <button type="submit" :disabled="loading"
                class="w-full py-2.5 rounded-lg bg-indigo-600 text-white font-semibold text-sm transition hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed">
          {{ loading ? '注册中...' : '注册' }}
        </button>
      </form>
      <p class="text-center mt-4 text-sm text-gray-500">已有账号？<router-link to="/login" class="text-indigo-600 font-medium hover:underline">去登录</router-link></p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const form = reactive({ username: '', email: '', password: '', nickname: '' })
const loading = ref(false)
const error = ref('')
const success = ref(false)

async function handleRegister() {
  loading.value = true
  error.value = ''
  try {
    await authStore.register(form.username, form.email, form.password, form.nickname || undefined)
    success.value = true
    setTimeout(() => router.push('/login'), 1500)
  } catch (e: any) {
    error.value = e.response?.data?.detail || '注册失败'
  } finally {
    loading.value = false
  }
}
</script>
