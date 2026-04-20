<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useAuthStore } from './stores/auth'
import {
  Menu, X, BookOpen, Network, RotateCcw, FileText,
  Bot, BarChart3, ClipboardList, LogOut, User
} from 'lucide-vue-next'

const authStore = useAuthStore()
const drawerOpen = ref(false)

onMounted(() => {
  if (authStore.isLoggedIn()) {
    authStore.fetchUser()
  }
})

function closeDrawer() {
  drawerOpen.value = false
}

const navLinks = [
  { to: '/real-exam', label: '真题', icon: ClipboardList },
  { to: '/quiz', label: '题库', icon: BookOpen },
  { to: '/knowledge-tree', label: '知识点', icon: Network },
  { to: '/wrong-answers', label: '错题本', icon: RotateCcw },
  { to: '/exam', label: '套卷', icon: FileText },
  { to: '/ai-chat', label: 'AI 答疑', icon: Bot },
  { to: '/dashboard', label: '仪表盘', icon: BarChart3 },
]
</script>

<template>
  <div class="min-h-screen flex flex-col">
    <!-- 导航栏 -->
    <nav class="sticky top-0 z-50 bg-white/95 backdrop-blur-sm border-b border-gray-200">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 h-14 flex items-center justify-between gap-6">
        <div class="flex items-center gap-6">
          <!-- 汉堡菜单按钮（移动端） -->
          <button class="md:hidden p-1.5 rounded-md hover:bg-gray-100 transition" @click="drawerOpen = true" aria-label="打开菜单">
            <Menu :size="22" class="text-gray-700" />
          </button>
          <router-link to="/" class="flex items-center gap-2 text-indigo-600 font-bold text-lg no-underline hover:no-underline shrink-0">
            <span class="text-xl">⭐</span>
            <span>星星作废</span>
          </router-link>
          <div class="hidden md:flex items-center gap-1">
            <router-link
              v-for="link in navLinks" :key="link.to"
              :to="link.to"
              class="px-3 py-1.5 rounded-md text-sm font-medium text-gray-600 no-underline transition-all
                     hover:text-indigo-600 hover:bg-indigo-50 hover:no-underline
                     [&.router-link-active]:text-indigo-600 [&.router-link-active]:bg-indigo-50"
            >{{ link.label }}</router-link>
          </div>
        </div>
        <div class="flex items-center gap-3">
          <template v-if="authStore.isLoggedIn()">
            <span class="hidden sm:inline text-sm text-gray-700 font-medium">{{ authStore.user?.nickname || authStore.user?.username }}</span>
            <button
              @click="authStore.logout()"
              class="px-3 py-1 border border-gray-200 rounded-md bg-white text-sm font-medium text-gray-500 cursor-pointer transition hover:border-red-400 hover:text-red-500"
            >退出</button>
          </template>
          <template v-else>
            <router-link to="/login" class="hidden sm:inline-block px-3.5 py-1.5 border border-gray-200 rounded-md text-sm font-medium text-gray-600 no-underline transition hover:border-indigo-400 hover:text-indigo-600 hover:no-underline">登录</router-link>
            <router-link to="/register" class="hidden sm:inline-block px-3.5 py-1.5 rounded-md bg-indigo-600 text-white text-sm font-semibold no-underline transition hover:bg-indigo-700 hover:no-underline">注册</router-link>
          </template>
        </div>
      </div>
    </nav>

    <!-- 移动端侧边抽屉 -->
    <Teleport to="body">
      <Transition name="drawer-fade">
        <div v-if="drawerOpen" class="fixed inset-0 bg-black/50 z-[200]" @click="closeDrawer">
          <Transition name="drawer-slide">
            <div v-if="drawerOpen" class="fixed top-0 left-0 w-72 h-screen bg-white flex flex-col shadow-2xl overflow-y-auto" @click.stop>
              <div class="flex items-center justify-between px-5 py-4 border-b border-gray-200">
                <router-link to="/" class="flex items-center gap-2 text-indigo-600 font-bold text-lg no-underline" @click="closeDrawer">
                  <span class="text-xl">⭐</span>
                  <span>星星作废</span>
                </router-link>
                <button class="p-1 rounded-md hover:bg-gray-100 text-gray-400 hover:text-gray-700 transition" @click="closeDrawer" aria-label="关闭菜单">
                  <X :size="20" />
                </button>
              </div>
              <div class="flex-1 py-3">
                <router-link
                  v-for="link in navLinks" :key="link.to"
                  :to="link.to"
                  class="flex items-center gap-3 px-5 py-3 text-gray-700 text-[0.95rem] font-medium no-underline transition-all
                         hover:bg-indigo-50 hover:text-indigo-600 hover:no-underline
                         [&.router-link-active]:bg-indigo-50 [&.router-link-active]:text-indigo-600 [&.router-link-active]:border-r-[3px] [&.router-link-active]:border-indigo-600"
                  @click="closeDrawer"
                >
                  <component :is="link.icon" :size="18" />
                  {{ link.label }}
                </router-link>
              </div>
              <div class="px-5 py-4 border-t border-gray-200 flex flex-col gap-2">
                <template v-if="authStore.isLoggedIn()">
                  <p class="text-sm text-gray-500 m-0 flex items-center gap-1.5">
                    <User :size="14" />
                    {{ authStore.user?.nickname || authStore.user?.username }}
                  </p>
                  <button
                    class="w-full py-2 px-4 border border-gray-200 rounded-md bg-white text-sm font-medium text-red-500 cursor-pointer transition hover:bg-red-50 flex items-center justify-center gap-1.5"
                    @click="authStore.logout(); closeDrawer()"
                  >
                    <LogOut :size="14" />
                    退出登录
                  </button>
                </template>
                <template v-else>
                  <router-link to="/login" class="block text-center py-2 px-4 border border-gray-200 rounded-md text-sm font-medium text-gray-600 no-underline hover:no-underline" @click="closeDrawer">登录</router-link>
                  <router-link to="/register" class="block text-center py-2 px-4 rounded-md bg-indigo-600 text-white text-sm font-semibold no-underline hover:no-underline" @click="closeDrawer">注册</router-link>
                </template>
              </div>
            </div>
          </Transition>
        </div>
      </Transition>
    </Teleport>

    <main class="flex-1">
      <router-view />
    </main>
  </div>
</template>

<style scoped>
.drawer-fade-enter-active { animation: fadeIn 0.2s ease; }
.drawer-fade-leave-active { animation: fadeIn 0.2s ease reverse; }
.drawer-slide-enter-active { animation: slideIn 0.25s ease; }
.drawer-slide-leave-active { animation: slideIn 0.2s ease reverse; }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
@keyframes slideIn { from { transform: translateX(-100%); } to { transform: translateX(0); } }
</style>
