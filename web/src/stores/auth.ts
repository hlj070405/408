import { defineStore } from 'pinia'
import { ref } from 'vue'
import { authApi, type UserRes } from '../api/auth'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<UserRes | null>(null)
  const token = ref<string | null>(localStorage.getItem('token'))

  const isLoggedIn = () => !!token.value

  async function login(username: string, password: string) {
    const res = await authApi.login({ username, password })
    token.value = res.data.access_token
    localStorage.setItem('token', res.data.access_token)
    await fetchUser()
  }

  async function register(username: string, email: string, password: string, nickname?: string) {
    await authApi.register({ username, email, password, nickname })
  }

  async function fetchUser() {
    if (!token.value) return
    try {
      const res = await authApi.getMe()
      user.value = res.data
    } catch {
      logout()
    }
  }

  function logout() {
    token.value = null
    user.value = null
    localStorage.removeItem('token')
  }

  return { user, token, isLoggedIn, login, register, fetchUser, logout }
})
