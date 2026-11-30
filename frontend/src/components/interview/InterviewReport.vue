<script setup>
/**
 * The report card after a mock interview: overall score and readiness, a
 * score per round, feedback on every question (with your answer, the
 * follow-up, and the model answer for Core CS), strengths and what to work on.
 */
import { computed, ref } from 'vue'

import KIcon from '@/components/ui/KIcon.vue'
import KMarkdown from '@/components/ui/KMarkdown.vue'
import KProgressRing from '@/components/ui/KProgressRing.vue'

const props = defineProps({
  interview: { type: Object, required: true },
})
const emit = defineEmits(['again'])

const report = computed(() => props.interview.report)
const READINESS = {
  ready: { label: 'Ready', note: 'You would likely clear this round.', tone: 'text-accent-text' },
  almost: { label: 'Almost there', note: 'A few gaps to close before the real thing.', tone: 'text-warning' },
  not_yet: { label: 'Keep practising', note: 'Work through the points below, then try again.', tone: 'text-danger' },
}
const readiness = computed(() => READINESS[report.value.readiness] ?? READINESS.not_yet)
const ROUND = { warmup: 'Warm-up', coding: 'Coding', concept: 'Core CS', hr: 'HR' }

const feedbackByOrder = computed(() => Object.fromEntries((report.value.steps ?? []).map((s) => [s.order, s])))
const open = ref(new Set())
function toggle(order) {
  const next = new Set(open.value)
  next.has(order) ? next.delete(order) : next.add(order)
  open.value = next
}

function titleOf(step) {
  if (step.question) return step.question.title
  return step.prompt.length > 90 ? `${step.prompt.slice(0, 90)}…` : step.prompt
}
const scoreTone = (n) => (n >= 7 ? 'bg-accent' : n >= 4 ? 'bg-warning' : 'bg-danger')
</script>

<template>
  <div class="flex flex-col gap-12">
    <!-- headline -->
    <section class="grid grid-cols-1 items-center gap-8 border border-rule-soft bg-surface p-6 sm:grid-cols-[auto_1fr] sm:p-8">
      <KProgressRing :value="report.score" :max="100" :size="128" :stroke="6" label="Overall score">
        <span class="k-display text-4xl normal-case">{{ report.score }}</span>
      </KProgressRing>
      <div>
        <p class="k-display text-[clamp(2rem,4vw,3rem)] leading-none normal-case tracking-[-0.03em]" :class="readiness.tone">{{ readiness.label }}</p>
        <p class="mt-2 text-sm text-muted">{{ readiness.note }}</p>
        <p class="mt-4 max-w-2xl leading-relaxed">{{ report.summary }}</p>
      </div>
    </section>

    <!-- rounds -->
    <section v-if="report.rounds.length" aria-labelledby="rounds-title">
      <h2 id="rounds-title" class="k-eyebrow">By round</h2>
      <ul class="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <li v-for="r in report.rounds" :key="r.kind" class="border border-rule-soft p-5">
          <div class="flex items-baseline justify-between">
            <span class="k-label text-[11px]">{{ ROUND[r.kind] }}</span>
            <span class="font-mono text-sm">{{ r.score }}<span class="text-muted">/10</span></span>
          </div>
          <span class="mt-3 block h-1.5 bg-rule-soft" aria-hidden="true">
            <span class="block h-full" :class="scoreTone(r.score)" :style="{ width: `${r.score * 10}%` }" />
          </span>
          <p class="mt-3 text-sm leading-relaxed text-muted">{{ r.comment }}</p>
        </li>
      </ul>
    </section>

    <!-- strengths / improvements -->
    <section class="grid grid-cols-1 gap-6 md:grid-cols-2">
      <div v-if="report.strengths.length" class="border-l-2 border-accent pl-5">
        <h2 class="k-eyebrow">What went well</h2>
        <ul class="mt-4 flex flex-col gap-2.5 text-sm leading-relaxed">
          <li v-for="(s, i) in report.strengths" :key="i" class="flex gap-2.5"><span class="text-accent-text" aria-hidden="true">✓</span>{{ s }}</li>
        </ul>
      </div>
      <div v-if="report.improvements.length" class="border-l-2 border-warning pl-5">
        <h2 class="k-eyebrow">Work on next</h2>
        <ul class="mt-4 flex flex-col gap-2.5 text-sm leading-relaxed">
          <li v-for="(s, i) in report.improvements" :key="i" class="flex gap-2.5"><span class="text-warning" aria-hidden="true">→</span>{{ s }}</li>
        </ul>
      </div>
    </section>

    <!-- every question -->
    <section aria-labelledby="questions-title">
      <h2 id="questions-title" class="k-eyebrow">Question by question</h2>
      <ol class="mt-5 divide-y divide-rule-soft border-y border-rule-soft">
        <li v-for="step in interview.steps" :key="step.id">
          <button
            type="button"
            class="flex w-full items-center gap-4 py-4 text-left hover:bg-surface sm:px-2"
            :aria-expanded="open.has(step.order)"
            @click="toggle(step.order)"
          >
            <span class="w-20 shrink-0 font-mono text-[11px] text-muted uppercase">{{ step.kind_label }}</span>
            <span class="min-w-0 flex-1 truncate text-sm">{{ titleOf(step) }}</span>
            <span v-if="step.status === 'skipped'" class="text-xs text-muted">Skipped</span>
            <span v-else class="font-mono text-sm">{{ feedbackByOrder[step.order]?.score ?? '—' }}<span class="text-muted">/10</span></span>
            <KIcon name="chevron-right" :size="14" class="text-muted transition-transform" :class="open.has(step.order) ? 'rotate-90' : ''" />
          </button>
          <div v-if="open.has(step.order)" class="flex flex-col gap-4 pb-6 sm:px-2">
            <p v-if="feedbackByOrder[step.order]?.feedback" class="border-l-2 border-accent pl-4 text-sm leading-relaxed">
              {{ feedbackByOrder[step.order].feedback }}
            </p>
            <div v-if="step.kind === 'coding'" class="text-sm">
              <p class="text-muted">
                <template v-if="step.code_result">{{ step.code_result.passed }} / {{ step.code_result.total }} tests passed · {{ step.language === 'javascript' ? 'JavaScript' : 'Python' }}</template>
                <template v-else>No solution submitted.</template>
              </p>
              <pre v-if="step.code" class="mt-2 max-h-72 overflow-auto bg-canvas p-3 font-mono text-xs">{{ step.code }}</pre>
            </div>
            <div v-else-if="step.answer">
              <p class="k-eyebrow text-[10px] text-muted">You said</p>
              <p class="mt-1.5 text-sm leading-relaxed whitespace-pre-line">{{ step.answer }}</p>
            </div>
            <div v-if="step.followup">
              <p class="k-eyebrow text-[10px] text-muted">Follow-up · {{ step.followup }}</p>
              <p class="mt-1.5 text-sm leading-relaxed whitespace-pre-line">{{ step.followup_answer || '(not answered)' }}</p>
            </div>
            <details v-if="step.question?.model_answer" class="text-sm">
              <summary class="k-label cursor-pointer text-[11px] text-accent-text">Model answer</summary>
              <KMarkdown :source="step.question.model_answer" class="mt-3" />
            </details>
            <RouterLink
              v-if="step.question"
              :to="{ name: 'question', params: { slug: step.question.slug } }"
              class="k-label self-start text-[11px] text-muted hover:text-accent-text"
            >
              Practise this question →
            </RouterLink>
          </div>
        </li>
      </ol>
    </section>

    <div class="flex flex-wrap gap-4">
      <button
        type="button"
        class="k-label inline-flex min-h-12 items-center gap-2 bg-accent px-6 text-[11px] text-on-accent hover:brightness-95"
        @click="emit('again')"
      >
        Take another interview <KIcon name="arrow-right" :size="14" />
      </button>
      <RouterLink :to="{ name: 'interview' }" class="k-label inline-flex min-h-12 items-center border border-rule px-6 text-[11px] hover:border-fg">
        All interviews
      </RouterLink>
    </div>
  </div>
</template>
