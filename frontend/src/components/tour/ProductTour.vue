<script setup>
/**
 * The guided tour for new students: a spotlight on one part of KAFKA at a time,
 * with a bubble and an arrow explaining it in a line or two. It walks the main
 * navigation (Home → Prepare → Interview → Progress → Ask KAFKA → Settings) and
 * ends on the Settings page with the theme picker lit up, since themes are easy
 * to miss.
 *
 * Shown automatically once per account (profile.tour_completed, saved on the
 * server so it follows the student to any device); Settings can replay it.
 * On narrow screens the nav lives in the ☰ menu, so bubbles sit in the middle
 * and say where to find each section. Esc skips; ← → move between steps.
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import KIcon from '@/components/ui/KIcon.vue'
import { stopTour, tourActive } from '@/composables/useTour'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const firstName = computed(() => auth.user?.first_name?.trim() || '')

const steps = computed(() => [
  {
    id: 'welcome',
    title: firstName.value ? `Welcome to KAFKA, ${firstName.value}` : 'Welcome to KAFKA',
    body: 'Everything you need for placement prep, in one place. Here’s a one-minute tour of where things are.',
  },
  {
    id: 'home',
    target: 'home',
    route: { name: 'dashboard' },
    title: 'Home',
    body: 'Your daily starting point: today’s plan, your streak, and questions that are due for a revisit.',
  },
  {
    id: 'prepare',
    target: 'prepare',
    title: 'Prepare',
    body: 'All the practice lives here: coding problems grouped by pattern, aptitude and Core CS. Finished a topic? Practise with AI makes fresh questions.',
  },
  {
    id: 'interview',
    target: 'interview',
    title: 'Interview',
    body: 'A timed mock interview with an AI interviewer. Answer out loud, code in the editor, and get a report card at the end.',
  },
  {
    id: 'progress',
    target: 'progress',
    title: 'Progress',
    body: 'Your solving heatmap, accuracy by topic, and what to work on next.',
  },
  {
    id: 'ask',
    target: 'ask',
    title: 'Ask KAFKA',
    body: 'Stuck on anything? Ask here. Paste a job description and KAFKA builds a study plan for that role. On any question, the Ask KAFKA button gives hints.',
  },
  {
    id: 'settings',
    target: 'settings',
    title: 'Settings',
    body: 'Your profile, daily goal and preferred language — and the look of KAFKA. Let’s take a look.',
  },
  {
    id: 'themes',
    target: 'themes',
    route: { name: 'settings' },
    title: 'Pick your theme',
    body: 'Space, Newspaper, Floral, Forest or Anime. Click one to try it; it’s saved to your account.',
  },
  {
    id: 'done',
    title: 'You’re all set',
    body: 'A good first step: Prepare → Coding → pick a pattern and solve one problem. You can replay this tour from Settings any time.',
  },
])

const index = ref(0)
const step = computed(() => steps.value[index.value])
const isLast = computed(() => index.value === steps.value.length - 1)

// --- where the spotlight and the bubble go ----------------------------------------------------
const rect = ref(null) // the target's box, or null for a centred step
const bubble = ref(null)
const vw = ref(window.innerWidth)
const vh = ref(window.innerHeight)
const PAD = 8
const BUBBLE_W = 340

function targetEl(id) {
  if (!id) return null
  const el = document.querySelector(`[data-tour="${id}"]`)
  // Hidden (e.g. the desktop nav on a phone): fall back to a centred bubble.
  if (!el || !el.offsetParent || el.getBoundingClientRect().width === 0) return null
  return el
}

const GAP = PAD + 14 // between the target and the bubble (room for the arrow)
const bubbleH = ref(240) // measured after each render

function measure() {
  vw.value = window.innerWidth
  vh.value = window.innerHeight
  const el = targetEl(step.value?.target)
  rect.value = el ? el.getBoundingClientRect() : null
  if (bubble.value) bubbleH.value = bubble.value.offsetHeight || bubbleH.value
}

// On a phone the nav links live in the ☰ menu, so say where to find the section.
const hint = computed(() => (!rect.value && step.value?.target && step.value.target !== 'themes' ? 'Find it in the ☰ menu at the top right.' : ''))

const spot = computed(() =>
  rect.value
    ? {
        top: `${rect.value.top - PAD}px`,
        left: `${rect.value.left - PAD}px`,
        width: `${rect.value.width + PAD * 2}px`,
        height: `${rect.value.height + PAD * 2}px`,
      }
    : null,
)

// Below the target when the bubble fits there (the nav is at the top), otherwise above it.
// (show() scrolls a tall target so that one of the two fits.)
const placement = computed(() => {
  if (!rect.value) return 'center'
  return rect.value.bottom + GAP + bubbleH.value <= vh.value - 8 ? 'below' : 'above'
})
const bubbleWidth = computed(() => Math.min(BUBBLE_W, vw.value - 32))
const bubbleStyle = computed(() => {
  if (!rect.value) return { width: `${bubbleWidth.value}px` }
  const centre = rect.value.left + rect.value.width / 2
  const left = Math.min(Math.max(16, centre - bubbleWidth.value / 2), vw.value - bubbleWidth.value - 16)
  return placement.value === 'below'
    ? { width: `${bubbleWidth.value}px`, left: `${left}px`, top: `${rect.value.bottom + GAP}px` }
    : { width: `${bubbleWidth.value}px`, left: `${left}px`, bottom: `${vh.value - rect.value.top + GAP}px` }
})
// The arrow points at the middle of the target, wherever the bubble ended up.
const arrowLeft = computed(() => {
  if (!rect.value) return 0
  const left = parseFloat(bubbleStyle.value.left)
  const centre = rect.value.left + rect.value.width / 2
  return Math.min(Math.max(18, centre - left), bubbleWidth.value - 18)
})

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

/** After a navigation: wait until the old page has finished leaving (both are on screen during
 *  the page transition, so anything measured earlier would shift once the old one is removed). */
async function pageSettled() {
  await nextTick()
  for (let i = 0; i < 40 && document.querySelector('.k-page-leave-active, .k-page-enter-active'); i++) await sleep(50)
  await sleep(60)
}

// --- moving through the steps -------------------------------------------------------------------
const nextButton = ref(null)
const busy = ref(false)

async function show(i) {
  busy.value = true
  index.value = i
  const s = steps.value[i]
  if (s.route && router.resolve(s.route).path !== route.path) {
    await router.push(s.route)
    await pageSettled()
  }
  await nextTick()
  const el = targetEl(s.target)
  if (el) {
    // Scroll so the target is on screen with room for the bubble above or below it.
    const box = el.getBoundingClientRect()
    const need = bubbleH.value + GAP + 16
    const fitsBelow = box.top >= 90 && box.bottom + need <= window.innerHeight
    const fitsAbove = box.top - need >= 80 && box.bottom <= window.innerHeight - 16
    if (!fitsBelow && !fitsAbove) {
      window.scrollBy({ top: box.top - (need + 80), behavior: 'smooth' })
      await sleep(550)
    }
  }
  measure()
  busy.value = false
  await nextTick()
  nextButton.value?.focus({ preventScroll: true })
}

function next() {
  if (busy.value) return
  if (isLast.value) finish()
  else show(index.value + 1)
}
function back() {
  if (busy.value || index.value === 0) return
  show(index.value - 1)
}

/** Finished or skipped: don't show it again on any device. */
function finish(goTo = null) {
  stopTour()
  if (auth.user && !auth.user.profile?.tour_completed) {
    auth.updateMe({ profile: { tour_completed: true } }).catch(() => {})
  }
  if (goTo) router.push(goTo)
}

function onKey(event) {
  if (!tourActive.value) return
  if (event.key === 'Escape') finish()
  else if (event.key === 'ArrowRight') next()
  else if (event.key === 'ArrowLeft') back()
}

let frame = 0
function onViewportChange() {
  cancelAnimationFrame(frame)
  frame = requestAnimationFrame(measure)
}

watch(
  tourActive,
  (on) => {
    if (on) show(0)
  },
  { immediate: true },
)

// Follow layout shifts that fire no scroll/resize event (content revealing, images loading).
let ticker = 0
onMounted(() => {
  ticker = window.setInterval(() => tourActive.value && !busy.value && measure(), 300)
  window.addEventListener('keydown', onKey)
  window.addEventListener('resize', onViewportChange)
  window.addEventListener('scroll', onViewportChange, true)
})
onBeforeUnmount(() => {
  window.clearInterval(ticker)
  window.removeEventListener('keydown', onKey)
  window.removeEventListener('resize', onViewportChange)
  window.removeEventListener('scroll', onViewportChange, true)
  cancelAnimationFrame(frame)
})
</script>

<template>
  <Teleport to="body">
    <div v-if="tourActive" class="fixed inset-0 z-[70]" aria-live="polite">
      <!-- Dim everything; the spotlight's huge shadow does the dimming when there's a target. -->
      <div v-if="!spot" class="absolute inset-0 bg-black/60 transition-opacity" />
      <div
        v-else
        class="pointer-events-none absolute rounded-md transition-all duration-300 ease-[var(--ease-out-soft)]"
        :style="{ ...spot, boxShadow: '0 0 0 2px var(--k-accent), 0 0 18px 2px color-mix(in srgb, var(--k-accent) 45%, transparent), 0 0 0 9999px rgb(0 0 0 / 0.6)' }"
      />

      <!-- The bubble -->
      <div
        ref="bubble"
        role="dialog"
        aria-modal="true"
        :aria-labelledby="`tour-title-${step.id}`"
        class="absolute border border-rule bg-surface p-5 text-fg shadow-elevated transition-[top,left,bottom] duration-300 ease-[var(--ease-out-soft)]"
        :class="placement === 'center' ? 'top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2' : ''"
        :style="bubbleStyle"
      >
        <!-- the arrow -->
        <span
          v-if="placement !== 'center'"
          class="absolute size-3.5 rotate-45 border-rule bg-surface"
          :class="placement === 'below' ? '-top-[8px] border-t border-l' : '-bottom-[8px] border-r border-b'"
          :style="{ left: `${arrowLeft - 7}px` }"
          aria-hidden="true"
        />

        <div class="flex items-center justify-between gap-4">
          <p class="font-mono text-[11px] text-muted">{{ index + 1 }} / {{ steps.length }}</p>
          <button
            v-if="!isLast"
            type="button"
            class="k-label inline-flex items-center gap-1.5 text-[10px] text-muted hover:text-fg"
            @click="finish()"
          >
            Skip tour <KIcon name="x" :size="11" />
          </button>
        </div>
        <h2 :id="`tour-title-${step.id}`" class="mt-3 text-lg font-medium tracking-tight">{{ step.title }}</h2>
        <p class="mt-2 text-sm leading-relaxed text-muted">{{ step.body }}</p>
        <p v-if="hint" class="mt-3 text-xs text-accent-text">{{ hint }}</p>

        <!-- progress dots -->
        <div class="mt-5 flex gap-1.5" aria-hidden="true">
          <span
            v-for="(s, i) in steps"
            :key="s.id"
            class="h-1 rounded-full transition-all"
            :class="i === index ? 'w-5 bg-accent' : i < index ? 'w-2 bg-accent/50' : 'w-2 bg-rule'"
          />
        </div>

        <div class="mt-5 flex items-center justify-end gap-2">
          <button
            v-if="index > 0 && !isLast"
            type="button"
            class="k-label inline-flex min-h-9 items-center gap-1.5 border border-rule-soft px-3 text-[11px] hover:border-fg disabled:opacity-50"
            :disabled="busy"
            @click="back"
          >
            <KIcon name="arrow-left" :size="12" /> Back
          </button>
          <button
            v-if="isLast"
            type="button"
            class="k-label inline-flex min-h-9 items-center border border-rule-soft px-3 text-[11px] hover:border-fg"
            @click="finish()"
          >
            Finish
          </button>
          <button
            ref="nextButton"
            type="button"
            class="k-label inline-flex min-h-9 items-center gap-1.5 bg-accent px-4 text-[11px] text-on-accent hover:brightness-95 disabled:opacity-50"
            :disabled="busy"
            @click="isLast ? finish({ name: 'prepare' }) : next()"
          >
            {{ index === 0 ? 'Show me around' : isLast ? 'Start practising' : 'Next' }}
            <KIcon name="arrow-right" :size="12" />
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>
