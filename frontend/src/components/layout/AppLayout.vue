<script setup>
import { defineAsyncComponent, watch } from 'vue'
import { useRoute } from 'vue-router'

import { focusMode } from '@/composables/useFocusMode'
import { startTour, tourActive } from '@/composables/useTour'
import { useAuthStore } from '@/stores/auth'

import AppFooter from './AppFooter.vue'
import AppHeader from './AppHeader.vue'

// Each theme's animated backdrop is downloaded only by users on that theme.
const SpaceBackdrop = defineAsyncComponent(() => import('./SpaceBackdrop.vue'))
const FloralBackdrop = defineAsyncComponent(() => import('./FloralBackdrop.vue'))
const NewsBackdrop = defineAsyncComponent(() => import('./NewsBackdrop.vue'))
const ForestBackdrop = defineAsyncComponent(() => import('./ForestBackdrop.vue'))
const AnimeBackdrop = defineAsyncComponent(() => import('./AnimeBackdrop.vue'))
const ProductTour = defineAsyncComponent(() => import('@/components/tour/ProductTour.vue'))
const auth = useAuthStore()
const route = useRoute()

// The guided tour starts by itself once per account, on the dashboard (never during a mock
// interview). Skipping or finishing records it on the server; Settings can replay it.
let autoStarted = false
watch(
  () => [auth.user?.profile?.tour_completed, route.name, focusMode.value],
  ([done, name, focus]) => {
    if (done !== false || name !== 'dashboard' || focus || tourActive.value || autoStarted) return
    autoStarted = true
    setTimeout(() => {
      if (route.name === 'dashboard' && !focusMode.value) startTour()
    }, 900)
  },
  { immediate: true },
)
</script>

<template>
  <div class="relative isolate flex min-h-screen flex-col">
    <!-- Theme backdrops behind the whole app: a live starfield with shooting stars on Space (ink),
         paper grain and flying newspaper planes on Newspaper, drawn flowers on Floral,
         a mountain meadow on Forest, a twilight sakura scene on Anime. -->
    <SpaceBackdrop v-if="auth.theme === 'ink'" />
    <div class="k-app-news" aria-hidden="true" />
    <FloralBackdrop v-if="auth.theme === 'floral'" />
    <NewsBackdrop v-if="auth.theme === 'news'" />
    <ForestBackdrop v-if="auth.theme === 'forest'" />
    <AnimeBackdrop v-if="auth.theme === 'anime'" />
    <a href="#main" class="k-label sr-only z-50 bg-accent px-4 py-2 text-on-accent focus:not-sr-only focus:fixed focus:top-2 focus:left-2">
      Skip to content
    </a>
    <!-- During a mock interview nothing else in KAFKA is reachable: no header, no footer. -->
    <AppHeader v-if="!focusMode" />
    <main id="main" class="flex-1">
      <!-- Pages rise in on navigation; the same page re-used with new params
           (another question, another conversation) doesn't re-animate. -->
      <RouterView v-slot="{ Component }">
        <Transition name="k-page">
          <component :is="Component" />
        </Transition>
      </RouterView>
    </main>
    <AppFooter v-if="!focusMode" />
    <ProductTour v-if="tourActive && !focusMode" />
  </div>
</template>
