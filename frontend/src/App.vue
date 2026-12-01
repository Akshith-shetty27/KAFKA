<script setup>
import { computed, onMounted, watchEffect } from 'vue'
import { useRoute } from 'vue-router'

import KConfirmDialog from '@/components/ui/KConfirmDialog.vue'
import KToaster from '@/components/ui/KToaster.vue'
import { serverWaking } from '@/services/http'
import { systemApi } from '@/services/system.api'
import { useAuthStore } from '@/stores/auth'

// On free hosting the backend sleeps when idle: nudge it awake the moment anyone opens the
// site, so it's usually ready by the time they sign in. (Retries are handled in http.js.)
onMounted(() => systemApi.health().catch(() => {}))

const route = useRoute()
const auth = useAuthStore()

// Browser/OS chrome colour for each theme (kept in sync with index.html).
const THEME_COLORS = { ink: '#050505', paper: '#fffcf2', news: '#f7f6f2', floral: '#1b1418', forest: '#0b0e0b', anime: '#121931' }

// Which surface the whole page uses: fixed per route, or the user's theme
// inside the app. Sections can still flip locally with data-surface.
const surface = computed(() => {
  // Until the first navigation resolves (it waits for the session), keep the
  // surface index.html painted rather than flashing a default.
  if (!route.matched.length) return null
  const wanted = route.meta.surface ?? 'paper'
  return wanted === 'user' ? auth.theme : wanted
})

// Remember the signed-in user's theme so the next full page load starts on it,
// and forget it when nobody is signed in (so the next person doesn't inherit it).
watchEffect(() => {
  try {
    if (auth.user) localStorage.setItem('kafka:theme', auth.theme)
    else localStorage.removeItem('kafka:theme')
  } catch {
    /* storage unavailable: index.html falls back to Ink */
  }
})

watchEffect(() => {
  if (!surface.value) return
  document.documentElement.dataset.surface = surface.value
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', THEME_COLORS[surface.value] ?? '#050505')
})
</script>

<template>
  <RouterView />
  <Transition enter-active-class="transition duration-300" enter-from-class="translate-y-3 opacity-0" leave-active-class="transition duration-200" leave-to-class="opacity-0">
    <p
      v-if="serverWaking"
      class="fixed bottom-5 left-1/2 z-50 flex w-max max-w-[calc(100vw-2rem)] -translate-x-1/2 items-center gap-3 border border-rule bg-surface px-4 py-3 text-sm shadow-elevated"
      role="status"
    >
      <span class="size-3 shrink-0 animate-spin rounded-full border-2 border-accent border-r-transparent" aria-hidden="true" />
      Waking up KAFKA's server — this can take up to a minute after a quiet spell.
    </p>
  </Transition>
  <KToaster />
  <KConfirmDialog />
</template>
