<script setup>
/**
 * Under an "Accepted" result: what an interviewer would say about the code, on request.
 *   Review my code       — complexity, whether it's the expected approach, what to tidy, one tip
 *   Explain your approach — say it out loud (Whisper) or type it; KAFKA rates the explanation
 * Both are stored on the submission, so reopening costs nothing.
 */
import { computed, onMounted, ref } from 'vue'

import InterviewAnswer from '@/components/interview/InterviewAnswer.vue'
import KIcon from '@/components/ui/KIcon.vue'
import { toApiError } from '@/services/http'
import { progressApi } from '@/services/progress.api'

const props = defineProps({
  slug: { type: String, required: true },
  /** The accepted submission: { id, review?, explanation_review? } */
  submission: { type: Object, required: true },
  /** Start the review straight away (from the celebration's "Review my code"). */
  autoStart: { type: Boolean, default: false },
})

const review = ref(props.submission.review ?? null)
const reviewing = ref(false)
const reviewError = ref('')
const rating = ref(props.submission.explanation_review ?? null)
const explaining = ref(false)
const explainError = ref('')
const explainOpen = ref(false)

async function startReview() {
  if (review.value || reviewing.value) return
  reviewing.value = true
  reviewError.value = ''
  try {
    review.value = (await progressApi.reviewSubmission(props.slug, props.submission.id)).review
  } catch (err) {
    reviewError.value = (err.apiError ?? toApiError(err)).message
  } finally {
    reviewing.value = false
  }
}

async function rateExplanation(text) {
  explaining.value = true
  explainError.value = ''
  try {
    rating.value = (await progressApi.explainSubmission(props.slug, props.submission.id, text)).explanation_review
  } catch (err) {
    const apiError = err.apiError ?? toApiError(err)
    explainError.value = apiError.fields?.explanation?.[0] ?? apiError.message
  } finally {
    explaining.value = false
  }
}

onMounted(() => props.autoStart && startReview())
defineExpose({ startReview })

const VERDICT = {
  optimal: { label: 'Optimal approach', tone: 'text-accent-text', border: 'border-accent' },
  could_improve: { label: 'Could be faster', tone: 'text-warning', border: 'border-warning' },
  brute_force: { label: 'Brute force', tone: 'text-danger', border: 'border-danger' },
}
const CLARITY = {
  clear: { label: 'Interview-ready', tone: 'text-accent-text' },
  okay: { label: 'Good start — a few gaps', tone: 'text-warning' },
  unclear: { label: 'Needs more detail', tone: 'text-danger' },
}
const verdict = computed(() => (review.value ? VERDICT[review.value.verdict] : null))
</script>

<template>
  <section class="mt-6 border-t border-rule-soft pt-5" aria-label="Interviewer's review">
    <!-- the two actions -->
    <div v-if="!review" class="flex flex-wrap items-center gap-3">
      <button
        type="button"
        class="k-label inline-flex min-h-10 items-center gap-2 bg-accent px-4 text-[11px] text-on-accent hover:brightness-95 disabled:opacity-60"
        :disabled="reviewing"
        @click="startReview"
      >
        <span v-if="reviewing" class="size-3 animate-spin rounded-full border-2 border-current border-r-transparent" aria-hidden="true" />
        <KIcon v-else name="eye" :size="13" />
        {{ reviewing ? 'Reviewing your code…' : 'Review my code' }}
      </button>
      <p class="text-xs text-muted">An interviewer's take: complexity, the expected approach, and what to tidy.</p>
    </div>
    <p v-if="reviewError" class="mt-3 text-sm text-danger" role="alert">{{ reviewError }}</p>

    <!-- the review -->
    <div v-if="review" class="flex flex-col gap-4" aria-live="polite">
      <div class="flex flex-wrap items-center gap-2">
        <span class="k-label border px-2.5 py-1 text-[10px]" :class="[verdict.tone, verdict.border]">{{ verdict.label }}</span>
        <span class="border border-rule-soft px-2.5 py-1 font-mono text-[11px]">Time {{ review.time_complexity }}</span>
        <span v-if="review.space_complexity" class="border border-rule-soft px-2.5 py-1 font-mono text-[11px]">Space {{ review.space_complexity }}</span>
      </div>
      <p class="text-sm leading-relaxed">{{ review.summary }}</p>
      <div v-if="review.better_approach" class="border-l-2 border-warning pl-4">
        <p class="k-eyebrow text-[10px] text-muted">The approach interviewers expect</p>
        <p class="mt-1.5 text-sm leading-relaxed">{{ review.better_approach }}</p>
      </div>
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div v-if="review.strengths.length">
          <p class="k-eyebrow text-[10px] text-muted">Good</p>
          <ul class="mt-2 flex flex-col gap-1.5 text-sm">
            <li v-for="(s, i) in review.strengths" :key="i" class="flex gap-2"><span class="text-accent-text" aria-hidden="true">✓</span>{{ s }}</li>
          </ul>
        </div>
        <div v-if="review.suggestions.length">
          <p class="k-eyebrow text-[10px] text-muted">Tidy up</p>
          <ul class="mt-2 flex flex-col gap-1.5 text-sm">
            <li v-for="(s, i) in review.suggestions" :key="i" class="flex gap-2"><span class="text-warning" aria-hidden="true">→</span>{{ s }}</li>
          </ul>
        </div>
      </div>
      <p v-if="review.interview_tip" class="text-sm"><span class="k-label mr-2 text-[10px] text-accent-text">In the interview</span>{{ review.interview_tip }}</p>

      <!-- explain your approach -->
      <div class="mt-2 border-t border-rule-soft pt-4">
        <div v-if="!explainOpen && !rating" class="flex flex-wrap items-center gap-3">
          <button
            type="button"
            class="k-label inline-flex min-h-10 items-center gap-2 border border-accent px-4 text-[11px] text-accent-text hover:bg-accent/10"
            @click="explainOpen = true"
          >
            <KIcon name="mic" :size="13" /> Explain your approach
          </button>
          <p class="text-xs text-muted">Interviewers judge how you explain it, not just that it passes.</p>
        </div>

        <template v-if="explainOpen || rating">
          <p class="text-sm">Explain it like you would to an interviewer: the idea, why it works, its time and space complexity, and the edge cases.</p>
          <div v-if="rating" class="mt-4 border border-rule-soft bg-canvas p-4" aria-live="polite">
            <div class="flex flex-wrap items-baseline justify-between gap-2">
              <p class="font-medium" :class="CLARITY[rating.clarity].tone">{{ CLARITY[rating.clarity].label }}</p>
              <p class="font-mono text-sm">{{ rating.score }}<span class="text-muted">/10</span></p>
            </div>
            <p class="mt-2 text-sm leading-relaxed">{{ rating.summary }}</p>
            <ul v-if="rating.covered.length || rating.missing.length" class="mt-3 flex flex-col gap-1.5 text-sm">
              <li v-for="(c, i) in rating.covered" :key="`c${i}`" class="flex gap-2"><span class="text-accent-text" aria-hidden="true">✓</span>{{ c }}</li>
              <li v-for="(m, i) in rating.missing" :key="`m${i}`" class="flex gap-2"><span class="text-warning" aria-hidden="true">+</span>{{ m }}</li>
            </ul>
            <p v-if="rating.tip" class="mt-3 text-sm text-muted">{{ rating.tip }}</p>
            <p class="mt-3 text-xs text-muted">Want to try again? Explain it once more below.</p>
          </div>
          <InterviewAnswer
            :key="rating ? JSON.stringify(rating).length : 0"
            class="mt-4"
            :busy="explaining"
            :question-slug="slug"
            :skippable="false"
            submit-label="Rate my explanation"
            placeholder="Press the mic and explain your approach — or type it here."
            label="Your explanation"
            @submit="rateExplanation"
          />
          <p v-if="explainError" class="mt-3 text-sm text-danger" role="alert">{{ explainError }}</p>
        </template>
      </div>
    </div>
  </section>
</template>
