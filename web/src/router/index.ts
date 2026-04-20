import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'Home',
      component: () => import('../views/Home.vue'),
    },
    {
      path: '/login',
      name: 'Login',
      component: () => import('../views/Login.vue'),
      meta: { allowWithoutAuth: true },
    },
    {
      path: '/register',
      name: 'Register',
      component: () => import('../views/Register.vue'),
      meta: { allowWithoutAuth: true },
    },
    {
      path: '/quiz',
      name: 'QuizList',
      component: () => import('../views/QuizList.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/quiz/:id',
      name: 'QuizDetail',
      component: () => import('../views/QuizDetail.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/ai-chat',
      name: 'AIChat',
      component: () => import('../views/AIChat.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/dashboard',
      name: 'Dashboard',
      component: () => import('../views/Dashboard.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/knowledge-tree',
      name: 'KnowledgeTree',
      component: () => import('../views/KnowledgeTree.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/wrong-answers',
      name: 'WrongAnswers',
      component: () => import('../views/WrongAnswers.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/exam',
      name: 'ExamSimulation',
      component: () => import('../views/ExamSimulation.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/real-exam',
      name: 'RealExamHome',
      component: () => import('../views/RealExamHome.vue'),
      meta: { allowWithoutAuth: true },
    },
    {
      path: '/real-exam/:year',
      name: 'RealExamYear',
      component: () => import('../views/RealExamYear.vue'),
      meta: { allowWithoutAuth: true },
    },
    {
      path: '/real-exam/:year/:number',
      name: 'RealExamPlay',
      component: () => import('../views/RealExamPlay.vue'),
      meta: { allowWithoutAuth: true },
    },
  ],
})

// 记录每次跳转前的来源页（仅限需要认证的页面）
let redirectAfterLogin: string | null = null

router.beforeEach((to) => {
  // 跳过登录/注册页面的认证检查
  if (to.meta.allowWithoutAuth) {
    return true
  }

  if (to.meta.requiresAuth && !localStorage.getItem('token')) {
    // 记录来源页面，登录后跳转
    redirectAfterLogin = to.fullPath
    return { name: 'Login', query: { redirect: to.fullPath } }
  }

  return true
})

// 登录成功后调用此方法（由 Login.vue 在登录成功后调用）
export function getLoginRedirect(): string {
  return redirectAfterLogin || '/dashboard'
}

export function clearLoginRedirect() {
  redirectAfterLogin = null
}

export default router
