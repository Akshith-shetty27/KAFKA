<script setup>
/**
 * Answer a concept question the way the interview will ask: type it, or press
 * the mic and say it (Whisper turns the recording into text in the box, where
 * it can be corrected). "Check my answer" asks KAFKA's AI to compare it with
 * the model answer and returns feedback for this attempt only — nothing is
 * saved, and marking the question as understood stays the student's call.
 */
import { computed, nextTick, onMounted, ref, useId } from 'vue'

import KButton from '@/components/ui/KButton.vue'
import KIcon from '@/components/ui/KIcon.vue'
import { useRecorder } from '@/composables/useRecorder'
import { useToast } from '@/composables/useToast'
import { assistantApi } from '@/services/assistant.api'
import { catalogApi } from '@/services/catalog.api'
import { toApiError } from '@/services/http'
import { useAssistantStore } from '@/stores/assistant'

const props = defineProps({
  /** The bank question being answered (empty for a Practise-with-AI question, which passes `checker`). */
  slug: { type: String, default: '' },
  /** (answer) => feedback — replaces the bank's check-answer call (used by Practise with AI). */
  checker: { type: Function, default: null },
  /** 'sql': the answer is a query — a code-style box, typed rather than spoken. */
  format: { type: String, default: 'text' },
})
const emit = defineEmits(['compare'])

const MIN_CHARS = 20 // mirrors ANSWER_MIN_CHARS / ANSWER_MAX_CHARS on the server
const MAX_CHARS = 4000
const MAX_SECONDS = 180

const id = useId()
const toast = useToast()
const assistant = useAssistantStore()

const answer = ref('')
const box = ref(null)
const checking = ref(false)
const feedback = ref(null)
const error = ref('')

const length = computed(() => answer.value.trim().length)
const tooShort = computed(() => length.value < MIN_CHARS)

// --- voice -----------------------------------------------------------------------------
const voiceAvailable = ref(false)
const transcribing = ref(false)
const recorder = useRecorder({ maxSeconds: MAX_SECONDS, onAutoStop: transcribe })

const isSql = computed(() => props.format === 'sql')
onMounted(async () => {
  const status = await assistant.loadStatus()
  voiceAvailable.value = recorder.supported && Boolean(status?.voice) && !isSql.value
})

const clock = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`

async function toggleMic() {
  error.value = ''
  if (recorder.recording.value) {
    transcribe(await recorder.stop())
    return
  }
  if (!(await recorder.start())) error.value = recorder.error.value
}

async function transcribe(result) {
  if (!result?.blob?.size) return
  if (result.seconds < 1) {
    error.value = 'That was too short to hear anything. Hold the mic a little longer.'
    return
  }
  transcribing.value = true
  try {
    const { text } = await assistantApi.transcribe(result.blob, { questionSlug: props.slug || undefined, extension: result.extension })
    if (!text) {
      error.value = "KAFKA didn't catch anything. Try again a little closer to the mic."
      return
    }
    const sep = answer.value && !/\s$/.test(answer.value) ? ' ' : ''
    answer.value = (answer.value + sep + text).slice(0, MAX_CHARS)
    feedback.value = null
    await nextTick()
    box.value?.focus()
  } catch (err) {
    error.value = (err.apiError ?? toApiError(err)).message
  } finally {
    transcribing.value = false
  }
}

// --- feedback --------------------------------------------------------------------------
async function check() {
  if (tooShort.value || checking.value) return
  checking.value = true
  error.value = ''
  try {
    const text = answer.value.trim()
    feedback.value = props.checker ? await props.checker(text) : await catalogApi.checkAnswer(props.slug, text)
  } catch (err) {
    const apiError = err.apiError ?? toApiError(err)
    error.value = apiError.fields?.answer?.[0] ?? apiError.message
    toast.error(`Couldn't check your answer: ${error.value}`)
  } finally {
    checking.value = false
  }
}

async function tryAgain() {
  feedback.value = null
  await nextTick()
  box.value?.focus()
}

const VERDICT = {
  correct: { label: 'Correct.', tone: 'text-accent-text' },
  partial: { label: 'Partly right.', tone: 'text-warning' },
  incorrect: { label: 'Not quite.', tone: 'text-danger' },
}
const lists = computed(() =>
  feedback.value
    ? [
        { key: 'strengths', title: 'What you got right', items: feedback.value.strengths, mark: '✓', tone: 'text-accent-text' },
        { key: 'missing', title: "What's missing", items: feedback.value.missing, mark: '+', tone: 'text-warning' },
        { key: 'mistakes', title: 'What to fix', items: feedback.value.mistakes, mark: '×', tone: 'text-danger' },
      ].filter((l) => l.items.length)
    : [],
)
</script>

<template>
  <section class="border-t border-rule pt-6" :aria-labelledby="`${id}-title`">
    <h2 :id="`${id}-title`" class="k-eyebrow">Your answer</h2>
    <p v-if="isSql" class="mt-3 text-sm text-muted">
      Write the query against the tables above. KAFKA checks it against the model answer — any query that returns the same rows is right.
    </p>
    <p v-else class="mt-3 text-sm text-muted">
      Type it<template v-if="voiceAvailable">, or press the mic and say it</template> the way you would in the interview.
      KAFKA checks it against the model answer.
    </p>

    <div
      class="mt-5 border bg-surface transition-colors"
      :class="recorder.recording.value ? 'border-danger' : 'border-rule-soft focus-within:border-accent'"
    >
      <label :for="`${id}-box`" class="sr-only">Your answer</label>
      <textarea
        :id="`${id}-box`"
        ref="box"
        v-model="answer"
        rows="7"
        :maxlength="MAX_CHARS"
        :readonly="transcribing || checking"
        :placeholder="isSql ? 'SELECT …  — write your query here' : 'Start with a one-line definition, then explain with an example…'"
        :spellcheck="!isSql"
        class="block min-h-40 w-full resize-y bg-transparent p-4 text-base leading-relaxed placeholder:text-muted focus:outline-none"
        :class="isSql ? 'font-mono text-sm' : ''"
        @keydown.meta.enter.prevent="check"
        @keydown.ctrl.enter.prevent="check"
      />

      <div class="flex flex-wrap items-center gap-x-4 gap-y-3 border-t border-rule-soft px-3 py-3 sm:px-4">
        <button
          v-if="voiceAvailable"
          type="button"
          class="k-label inline-flex min-h-10 items-center gap-2 border px-3 text-[11px] transition-colors disabled:opacity-50"
          :class="recorder.recording.value ? 'border-danger text-danger' : 'border-rule-soft hover:border-accent hover:text-accent-text'"
          :aria-pressed="recorder.recording.value"
          :disabled="transcribing || checking"
          @click="toggleMic"
        >
          <template v-if="recorder.recording.value">
            <span class="size-2 animate-pulse rounded-full bg-danger" aria-hidden="true" />
            Stop
            <KIcon name="stop" :size="12" />
          </template>
          <template v-else-if="transcribing">
            <span class="size-3 animate-spin rounded-full border-2 border-current border-r-transparent" aria-hidden="true" />
            Transcribing…
          </template>
          <template v-else>
            <KIcon name="mic" :size="14" />
            {{ answer ? 'Add by voice' : 'Answer by voice' }}
          </template>
        </button>
        <span v-if="recorder.recording.value" class="font-mono text-xs text-danger" aria-live="off">
          {{ clock(recorder.seconds.value) }} <span class="text-muted">/ {{ clock(MAX_SECONDS) }}</span>
        </span>
        <span class="sr-only" aria-live="polite">{{ recorder.recording.value ? 'Recording. Press stop when you finish.' : transcribing ? 'Transcribing your answer.' : '' }}</span>

        <span class="ml-auto font-mono text-[11px] text-muted" :class="length > MAX_CHARS - 200 ? 'text-warning' : ''">
          {{ length }} / {{ MAX_CHARS }}
        </span>
        <KButton
          class="min-h-10! px-4! text-[11px]"
          :loading="checking"
          :disabled="tooShort || transcribing || recorder.recording.value"
          @click="check"
        >
          Check my answer
        </KButton>
      </div>
    </div>
    <p v-if="error" class="mt-3 text-sm text-danger" role="alert">{{ error }}</p>
    <p v-else-if="answer && tooShort" class="mt-3 text-xs text-muted">Write a sentence or two at least, then check it.</p>

    <Transition
      enter-active-class="transition duration-500 ease-[var(--ease-out-soft)]"
      enter-from-class="translate-y-3 opacity-0"
    >
      <div v-if="feedback" class="mt-8 border border-rule-soft bg-surface p-5 sm:p-6" aria-live="polite">
        <div class="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-2">
          <p class="k-display text-4xl normal-case tracking-[-0.03em]" :class="VERDICT[feedback.verdict].tone">
            {{ VERDICT[feedback.verdict].label }}
          </p>
          <p class="font-mono text-sm">
            <span class="text-2xl" :class="VERDICT[feedback.verdict].tone">{{ feedback.score }}</span><span class="text-muted"> / 10</span>
          </p>
        </div>
        <p class="mt-3 leading-relaxed">{{ feedback.summary }}</p>

        <div v-if="lists.length" class="mt-6 grid grid-cols-1 gap-6 md:grid-cols-2">
          <div v-for="list in lists" :key="list.key">
            <h3 class="k-eyebrow text-[11px] text-muted">{{ list.title }}</h3>
            <ul class="mt-3 flex flex-col gap-2 text-sm leading-relaxed">
              <li v-for="(item, i) in list.items" :key="i" class="flex gap-2.5">
                <span class="font-mono" :class="list.tone" aria-hidden="true">{{ list.mark }}</span>
                <span class="min-w-0">{{ item }}</span>
              </li>
            </ul>
          </div>
        </div>

        <div v-if="feedback.tip" class="mt-6 border-l-2 border-accent pl-4">
          <h3 class="k-eyebrow text-[11px]">Interview tip</h3>
          <p class="mt-2 text-sm leading-relaxed">{{ feedback.tip }}</p>
        </div>

        <p class="mt-6 text-xs text-muted">
          <template v-if="checker">Feedback by KAFKA's AI. Compare with the model answer to see what a full answer covers.</template>
          <template v-else>Feedback by KAFKA's AI. Compare with the model answer, then mark it understood when you're ready.</template>
        </p>
        <div class="mt-5 flex flex-wrap items-center gap-x-10 gap-y-4">
          <button type="button" class="k-label inline-flex items-center gap-3 border-b border-current pb-2 text-accent-text" @click="emit('compare')">
            Compare with the model answer →
          </button>
          <button type="button" class="k-label inline-flex items-center gap-3 border-b border-current pb-2 hover:text-accent-text" @click="tryAgain">
            Try again
          </button>
        </div>
      </div>
    </Transition>
  </section>
</template>
