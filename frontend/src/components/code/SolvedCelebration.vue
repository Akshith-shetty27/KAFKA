<script setup>
/**
 * "Hooray, you solved it!" — shown after every accepted Submit. A short burst
 * drawn in the current theme's language (stars for Space, paper planes for
 * Newspaper, petals for Floral, fireflies for Forest, sakura for Anime), the
 * result, and a small chart of this problem's attempts.
 *
 * A dialog: focus moves to its first button, Esc or the backdrop closes it,
 * and focus returns to where it was. With reduced motion, nothing flies.
 */
import { computed, nextTick, ref, watch } from 'vue'

import KIcon from '@/components/ui/KIcon.vue'
import { useAuthStore } from '@/stores/auth'

const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({
  /** { passed, total, language, ms, firstSolve } */
  result: { type: Object, default: null },
  /** This problem's submissions, oldest → newest: [{ result, passed, total }] */
  attempts: { type: Array, default: () => [] },
  nextSlug: { type: String, default: null },
})
const emit = defineEmits(['next', 'review'])

const auth = useAuthStore()
const nextButton = ref(null)
const stayButton = ref(null)
let returnFocus = null

watch(open, async (isOpen) => {
  if (isOpen) {
    returnFocus = document.activeElement
    seed.value += 1
    await nextTick()
    ;(nextButton.value ?? stayButton.value)?.focus()
  } else {
    returnFocus?.focus?.()
  }
})

function close() {
  open.value = false
}
function goNext() {
  open.value = false
  emit('next')
}

// --- the burst ------------------------------------------------------------------------------
const seed = ref(0)
const KIND = { ink: 'star', news: 'plane', floral: 'petal', forest: 'firefly', anime: 'sakura' }
const kind = computed(() => KIND[auth.theme] ?? 'star')

/** Particle positions, new every time the dialog opens. */
const particles = computed(() => {
  void seed.value
  const count = kind.value === 'plane' ? 9 : 34
  return Array.from({ length: count }, (_, i) => {
    const angle = (i / count) * Math.PI * 2 + Math.random() * 0.4
    const reach = 160 + Math.random() * 320
    return {
      id: `${seed.value}-${i}`,
      style: {
        '--x': `${Math.random() * 100}%`,
        '--y': `${Math.random() * 100}%`,
        '--dx': `${Math.cos(angle) * reach}px`,
        '--dy': `${Math.sin(angle) * reach}px`,
        '--r': `${Math.round(Math.random() * 540 - 270)}deg`,
        '--s': (0.6 + Math.random() * 0.9).toFixed(2),
        '--d': `${Math.round(Math.random() * (kind.value === 'star' ? 180 : 900))}ms`,
        '--t': `${Math.round((kind.value === 'star' ? 1100 : 2600) + Math.random() * 900)}ms`,
      },
    }
  })
})

// --- the attempts chart -----------------------------------------------------------------------
const TONE = { accepted: 'bg-accent', wrong_answer: 'bg-danger', runtime_error: 'bg-danger', time_limit: 'bg-warning' }
const LABEL = { accepted: 'Accepted', wrong_answer: 'Wrong answer', runtime_error: 'Runtime error', time_limit: 'Time limit' }
const bars = computed(() =>
  props.attempts.slice(-10).map((a, i) => ({
    key: i,
    height: Math.max(6, Math.round((a.passed / Math.max(1, a.total)) * 100)),
    tone: TONE[a.result] ?? 'bg-muted',
    label: `${LABEL[a.result] ?? a.result}: ${a.passed} of ${a.total} tests`,
  })),
)
const attemptNumber = computed(() => props.attempts.length)
const languageName = computed(() => (props.result?.language === 'javascript' ? 'JavaScript' : 'Python'))
</script>

<template>
  <Teleport to="body">
    <Transition enter-active-class="transition duration-300" enter-from-class="opacity-0" leave-active-class="transition duration-200" leave-to-class="opacity-0">
      <div
        v-if="open && result"
        class="fixed inset-0 z-50 grid place-items-center bg-black/60 p-4 backdrop-blur-[2px]"
        @click.self="close"
        @keydown.esc="close"
      >
        <!-- the burst -->
        <div class="k-celebrate pointer-events-none absolute inset-0 overflow-hidden" aria-hidden="true">
          <span v-for="p in particles" :key="p.id" class="k-p" :class="`k-p-${kind}`" :style="p.style">
            <svg v-if="kind === 'plane'" viewBox="0 0 24 24" width="22" height="22">
              <path d="M2 11 22 3 15 21 11 13Z" fill="#f4f1e8" stroke="#1a1a1a" stroke-width="1" stroke-linejoin="round" />
              <path d="M11 13 22 3" stroke="#1a1a1a" stroke-width="0.8" />
            </svg>
            <template v-else-if="kind === 'star'">✦</template>
          </span>
        </div>

        <!-- the card -->
        <section
          role="dialog"
          aria-modal="true"
          aria-labelledby="solved-title"
          class="k-pop-card relative w-full max-w-md border border-rule bg-canvas p-7 text-center shadow-elevated sm:p-9"
        >
          <span class="mx-auto flex size-16 items-center justify-center rounded-full bg-accent text-on-accent" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">
              <path class="k-check" d="M5 12.5 9.5 17 19 7" pathLength="1" />
            </svg>
          </span>

          <h2 id="solved-title" class="k-display mt-6 text-[clamp(1.9rem,6vw,2.5rem)] leading-[1.05] normal-case tracking-[-0.03em]">
            Hooray, you solved it!
          </h2>
          <p class="mt-3 font-mono text-xs text-muted">
            {{ result.passed }} / {{ result.total }} tests passed · {{ languageName }}<template v-if="result.ms"> · {{ result.ms < 1 ? '<1' : Math.round(result.ms) }} ms</template>
          </p>
          <p v-if="result.firstSolve" class="mt-2 text-sm text-accent-text">Today’s square on your heatmap just lit up.</p>

          <div v-if="bars.length > 1" class="mt-7">
            <div class="flex h-16 items-end justify-center gap-1.5" role="img" :aria-label="`Your ${bars.length} attempts on this problem: ${bars.map((b) => b.label).join('; ')}`">
              <span
                v-for="(b, i) in bars"
                :key="b.key"
                class="k-bar w-4"
                :class="b.tone"
                :style="{ height: `${b.height}%`, animationDelay: `${120 + i * 60}ms` }"
                :title="b.label"
              />
            </div>
            <p class="mt-2 font-mono text-[10px] tracking-wide text-muted uppercase">Your attempts on this problem<template v-if="attemptNumber > bars.length"> · last {{ bars.length }} of {{ attemptNumber }}</template></p>
          </div>

          <button
            type="button"
            class="k-label mt-7 inline-flex items-center gap-2 text-[11px] text-accent-text hover:underline"
            @click="emit('review')"
          >
            <KIcon name="eye" :size="13" /> Review my code — how would an interviewer see it?
          </button>
          <div class="mt-6 flex flex-col-reverse gap-3 sm:flex-row sm:justify-center">
            <button
              ref="stayButton"
              type="button"
              class="k-label inline-flex min-h-11 items-center justify-center border border-rule px-5 text-[11px] hover:border-fg"
              @click="close"
            >
              Stay here
            </button>
            <button
              v-if="nextSlug"
              ref="nextButton"
              type="button"
              class="k-label inline-flex min-h-11 items-center justify-center gap-2 bg-accent px-5 text-[11px] text-on-accent hover:brightness-95"
              @click="goNext"
            >
              Next problem <KIcon name="arrow-right" :size="13" />
            </button>
          </div>
        </section>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.k-pop-card {
  animation: k-card-in 0.5s cubic-bezier(0.2, 0.9, 0.3, 1.25) both;
}
@keyframes k-card-in {
  from { opacity: 0; transform: translateY(14px) scale(0.94); }
}
.k-check {
  stroke-dasharray: 1;
  stroke-dashoffset: 1;
  animation: k-draw 0.45s 0.25s ease-out forwards;
}
@keyframes k-draw {
  to { stroke-dashoffset: 0; }
}
.k-bar {
  transform-origin: bottom;
  animation: k-grow 0.45s cubic-bezier(0.2, 0.8, 0.2, 1) both;
}
@keyframes k-grow {
  from { transform: scaleY(0); }
}

/* particles: positioned by CSS variables set per particle */
.k-p {
  position: absolute;
  animation-delay: var(--d);
  animation-duration: var(--t);
  animation-fill-mode: both;
  animation-timing-function: cubic-bezier(0.15, 0.7, 0.3, 1);
}

/* Space: stars burst from the centre */
.k-p-star {
  left: 50%;
  top: 46%;
  color: var(--k-accent);
  font-size: calc(18px * var(--s));
  text-shadow: 0 0 10px currentColor;
  animation-name: k-burst;
}
.k-p-star:nth-child(3n) { color: #fff; }
@keyframes k-burst {
  from { opacity: 1; transform: translate(-50%, -50%) scale(0.2); }
  70% { opacity: 1; }
  to { opacity: 0; transform: translate(calc(-50% + var(--dx)), calc(-50% + var(--dy))) scale(var(--s)) rotate(var(--r)); }
}

/* Newspaper: paper planes glide across */
.k-p-plane {
  left: -40px;
  top: var(--y);
  transform-origin: center;
  animation-name: k-glide;
  animation-timing-function: ease-in-out;
}
@keyframes k-glide {
  from { opacity: 0; transform: translate(0, 0) rotate(8deg) scale(var(--s)); }
  10% { opacity: 1; }
  90% { opacity: 1; }
  to { opacity: 0; transform: translate(calc(100vw + 80px), -22vh) rotate(-6deg) scale(var(--s)); }
}

/* Floral and Anime: petals fall and sway */
.k-p-petal,
.k-p-sakura {
  left: var(--x);
  top: -24px;
  width: calc(14px * var(--s));
  height: calc(9px * var(--s));
  border-radius: 80% 0 80% 0;
  animation-name: k-fall;
  animation-timing-function: linear;
}
.k-p-petal { background: linear-gradient(135deg, #f9a8d4, #ec4899); }
.k-p-sakura { background: linear-gradient(135deg, #ffe4ef, #f9a8c9); box-shadow: 0 0 6px rgb(255 255 255 / 0.4); }
@keyframes k-fall {
  from { opacity: 0; transform: translate(0, 0) rotate(0deg); }
  10% { opacity: 1; }
  to { opacity: 0.2; transform: translate(calc(var(--dx) * 0.25), 105vh) rotate(var(--r)); }
}

/* Forest: fireflies drift up and glow */
.k-p-firefly {
  left: var(--x);
  bottom: -10px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #fde68a;
  box-shadow: 0 0 10px 3px rgb(253 230 138 / 0.7);
  animation-name: k-float;
  animation-timing-function: ease-out;
}
@keyframes k-float {
  from { opacity: 0; transform: translate(0, 0); }
  20% { opacity: 1; }
  50% { opacity: 0.4; }
  70% { opacity: 1; }
  to { opacity: 0; transform: translate(calc(var(--dx) * 0.3), -70vh); }
}

@media (prefers-reduced-motion: reduce) {
  .k-celebrate { display: none; }
}
</style>
