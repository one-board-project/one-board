import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'

import { features } from '@/config/features'
import { useAuthStore } from '@/stores/auth'
import HomeView from '@/views/HomeView.vue'
import JoinView from '@/views/JoinView.vue'
import PastBoardView from '@/views/PastBoardView.vue'
import SignInView from '@/views/SignInView.vue'
import SignUpView from '@/views/SignUpView.vue'
import WelcomeView from '@/views/WelcomeView.vue'

import { safeRedirect } from './redirect'

declare module 'vue-router' {
  interface RouteMeta {
    requiresAuth?: boolean
    guestOnly?: boolean
  }
}

const routes: RouteRecordRaw[] = [
  { path: '/', name: 'home', component: HomeView, meta: { requiresAuth: true } },
  {
    path: '/past-boards/:id',
    name: 'past-board',
    component: PastBoardView,
    props: true,
    meta: { requiresAuth: true },
  },
  {
    path: '/j/:token',
    name: 'join',
    component: JoinView,
    props: true,
    meta: { requiresAuth: true },
  },
  { path: '/sign-in', name: 'sign-in', component: SignInView, meta: { guestOnly: true } },
  { path: '/sign-up', name: 'sign-up', component: SignUpView, meta: { guestOnly: true } },
  {
    path: '/welcome',
    name: 'welcome',
    component: WelcomeView,
    meta: { requiresAuth: true },
  },
]

if (features.interests) {
  routes.push({
    path: '/interests',
    name: 'interests',
    component: () => import('@/views/InterestsView.vue'),
    meta: { requiresAuth: true },
  })
}

if (features.passwordReset) {
  routes.push(
    {
      path: '/forgot-password',
      name: 'forgot-password',
      component: () => import('@/views/ForgotPasswordView.vue'),
      meta: { guestOnly: true },
    },
    {
      path: '/reset-password/:token',
      name: 'reset-password',
      component: () => import('@/views/ResetPasswordView.vue'),
      meta: { guestOnly: true },
    },
  )
}

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  await auth.load()

  if (to.meta.requiresAuth && !auth.user) {
    return { name: 'sign-in', query: { redirect: to.fullPath } }
  }
  if (to.meta.guestOnly && auth.user) return safeRedirect(to.query.redirect)
})

export default router
