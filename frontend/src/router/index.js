import { createRouter, createWebHistory } from 'vue-router'

import { activeInterviewId } from '@/composables/useFocusMode'
import { useAuthStore } from '@/stores/auth'

/*
 * Route meta:
 *   requiresAuth  – signed-in users only (redirects to /login?redirect=…)
 *   guestOnly     – signed-out users only (login/register)
 *   surface       – 'paper' | 'ink' | 'user' (user = the profile's theme:
 *                   ink | news | floral | forest | anime)
 *   title         – document title
 * Child routes inherit their parent's meta.
 */
const routes = [
  {
    path: '/',
    component: () => import('@/components/layout/PublicLayout.vue'),
    meta: { surface: 'ink' }, // the landing page is a night sky
    children: [{ path: '', name: 'landing', component: () => import('@/views/LandingView.vue') }],
  },
  {
    path: '/',
    component: () => import('@/components/layout/AuthLayout.vue'),
    meta: { guestOnly: true, surface: 'paper' },
    children: [
      { path: 'login', name: 'login', component: () => import('@/views/auth/LoginView.vue'), meta: { title: 'Sign in' } },
      {
        path: 'register',
        name: 'register',
        component: () => import('@/views/auth/RegisterView.vue'),
        meta: { title: 'Create account' },
      },
    ],
  },
  {
    path: '/',
    component: () => import('@/components/layout/AppLayout.vue'),
    meta: { requiresAuth: true, surface: 'user' },
    children: [
      {
        path: 'dashboard',
        name: 'dashboard',
        component: () => import('@/views/DashboardView.vue'),
        meta: { title: 'Dashboard' },
      },
      {
        path: 'prepare',
        name: 'prepare',
        component: () => import('@/views/PrepareView.vue'),
        meta: { title: 'Prepare' },
      },
      // A track's question list lives under Prepare (route name kept as 'practice' for every link).
      {
        path: 'prepare/:category',
        name: 'practice',
        component: () => import('@/views/PracticeView.vue'),
        meta: { title: 'Prepare' },
      },
      // Practise with AI: fresh questions for a topic (?topic=) or coding pattern (?pattern=); ?q= keeps the current one.
      {
        path: 'prepare/:category/ai',
        name: 'ai-practice',
        component: () => import('@/views/AiPracticeView.vue'),
        meta: { title: 'Practise with AI' },
      },
      // Old addresses keep working.
      { path: 'practice', redirect: { name: 'prepare' } },
      { path: 'practice/:category', redirect: (to) => ({ name: 'practice', params: to.params, query: to.query }) },
      {
        path: 'questions/:slug',
        name: 'question',
        component: () => import('@/views/QuestionView.vue'),
        meta: { title: 'Question' },
      },
      {
        path: 'progress',
        name: 'progress',
        component: () => import('@/views/ProgressView.vue'),
        meta: { title: 'Progress' },
      },
      {
        path: 'ask/plans/new',
        name: 'plan-new',
        component: () => import('@/views/StudyPlanNewView.vue'),
        meta: { title: 'New study plan' },
      },
      {
        path: 'ask/plans/:id(\\d+)',
        name: 'plan',
        component: () => import('@/views/StudyPlanView.vue'),
        meta: { title: 'Study plan' },
      },
      {
        path: 'ask/:id(\\d+)?',
        name: 'ask',
        component: () => import('@/views/AskKafkaView.vue'),
        meta: { title: 'Ask KAFKA' },
      },
      {
        path: 'interview',
        name: 'interview',
        component: () => import('@/views/InterviewHomeView.vue'),
        meta: { title: 'Mock interview' },
      },
      {
        path: 'interview/:id(\\d+)',
        name: 'interview-session',
        component: () => import('@/views/InterviewSessionView.vue'),
        meta: { title: 'Mock interview' },
      },
      {
        path: 'settings',
        name: 'settings',
        component: () => import('@/views/SettingsView.vue'),
        meta: { title: 'Settings' },
      },
    ],
  },
  {
    path: '/status',
    name: 'status',
    component: () => import('@/views/SystemStatusView.vue'),
    meta: { title: 'System status', surface: 'ink' },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/NotFoundView.vue'),
    meta: { title: 'Not found', surface: 'paper' },
  },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) return savedPosition
    // Same page (e.g. the landing navbar's About): glide there; from another page: jump.
    if (to.hash) return { el: to.hash, top: 88, behavior: to.path === from.path ? 'smooth' : 'auto' }
    return { top: 0 }
  },
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  await auth.init() // restores the session once per page load

  if (to.meta.requiresAuth && !auth.isAuthenticated) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.meta.guestOnly && auth.isAuthenticated) {
    return { name: 'dashboard' }
  }
  // A mock interview in progress keeps the student in it: every other page leads back to it.
  const active = auth.isAuthenticated ? activeInterviewId(auth.user?.id) : null
  if (active && to.meta.requiresAuth && !(to.name === 'interview-session' && String(to.params.id) === String(active))) {
    return { name: 'interview-session', params: { id: active } }
  }
  return true
})

/*
 * After a new deploy, an open tab may ask for an old page chunk that no longer
 * exists ("Failed to fetch dynamically imported module"). Reload once onto the
 * target URL to pick up the new build; the session flag prevents reload loops.
 */
router.onError((error, to) => {
  const chunkFailed = /dynamically imported module|Importing a module script failed|Loading chunk/i.test(error?.message ?? '')
  if (!chunkFailed) return
  try {
    if (sessionStorage.getItem('kafka:chunk-reload') === to.fullPath) return
    sessionStorage.setItem('kafka:chunk-reload', to.fullPath)
  } catch {
    /* storage unavailable: still try once */
  }
  window.location.assign(to.fullPath)
})

router.afterEach((to) => {
  try {
    sessionStorage.removeItem('kafka:chunk-reload')
  } catch {
    /* ignore */
  }
  document.title = to.meta.title ? `${to.meta.title} · KAFKA` : 'KAFKA — Interview Preparation'
})

export default router
