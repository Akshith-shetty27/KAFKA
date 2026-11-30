<script setup>
/**
 * A mock interview in progress, then its report card.
 *
 * One question at a time, in order: the interviewer speaks it (and shows it),
 * the candidate answers out loud or types (coding: solves it in the editor),
 * the interviewer may follow up, then the next question. The clock runs on
 * the server's deadline; at zero (or after the last question, or "End
 * interview") the interview finishes and the report card is written.
 *
 * While it runs the interview is the only thing on screen: full screen, no
 * app header or footer, and leaving the page is blocked until it's finished
 * or ended.
 */
import { computed, defineAsyncComponent, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'

import ExampleList from '@/components/question/ExampleList.vue'
import InterviewAnswer from '@/components/interview/InterviewAnswer.vue'
import InterviewReport from '@/components/interview/InterviewReport.vue'
import KErrorState from '@/components/ui/KErrorState.vue'
import KIcon from '@/components/ui/KIcon.vue'
import KMarkdown from '@/components/ui/KMarkdown.vue'
import KSkeleton from '@/components/ui/KSkeleton.vue'
import {
  enterFullscreen,
  exitFullscreen,
  focusMode,
  forgetActiveInterview,
  fullscreenBlocked,
  fullscreenSupported,
  isFullscreen,
  rememberActiveInterview,
} from '@/composables/useFocusMode'
import { DEVICE_VOICE, useSpeech } from '@/composables/useSpeech'
import { confirmDialog } from '@/composables/useConfirm'
import { useToast } from '@/composables/useToast'
import { useAuthStore } from '@/stores/auth'
import { toApiError } from '@/services/http'
import { interviewsApi } from '@/services/interviews.api'

const CodeWorkspace = defineAsyncComponent(() => import('@/components/code/CodeWorkspace.vue'))

const route = useRoute()
const router = useRouter()
const toast = useToast()
const speech = useSpeech()
const auth = useAuthStore()

const interview = ref(null)
const loadError = ref(null)
const busy = ref(false)
const finishing = ref(false)
const finishError = ref(null)

// --- loading + the clock ------------------------------------------------------------------
let clockOffset = 0 // server time − browser time, so the countdown matches the server's deadline
const now = ref(Date.now())
let ticker = null

function accept(data) {
  clockOffset = new Date(data.server_time).getTime() - Date.now()
  interview.value = data
}

async function load() {
  loadError.value = null
  try {
    accept(await interviewsApi.get(route.params.id))
  } catch (err) {
    loadError.value = err.apiError ?? toApiError(err)
    if (loadError.value.status === 404) forgetActiveInterview() // gone (deleted): don't keep sending people here
  }
}

onMounted(() => {
  load()
  ticker = setInterval(() => (now.value = Date.now()), 1000)
  document.addEventListener('fullscreenchange', onFullscreenChange)
  window.addEventListener('beforeunload', onBeforeUnload)
})
onBeforeUnmount(() => {
  clearInterval(ticker)
  document.removeEventListener('fullscreenchange', onFullscreenChange)
  window.removeEventListener('beforeunload', onBeforeUnload)
  focusMode.value = false
  exitFullscreen()
})

const inProgress = computed(() => interview.value?.status === 'in_progress')
const remaining = computed(() =>
  interview.value ? Math.max(0, Math.floor((new Date(interview.value.deadline).getTime() - (now.value + clockOffset)) / 1000)) : 0,
)
const clock = computed(() => `${Math.floor(remaining.value / 60)}:${String(remaining.value % 60).padStart(2, '0')}`)
const clockTone = computed(() => (remaining.value <= 60 ? 'text-danger' : remaining.value <= 300 ? 'text-warning' : ''))

// --- focus: full screen, no way out except finishing or ending -----------------------------
const fullscreen = ref(isFullscreen())
function onFullscreenChange() {
  fullscreen.value = isFullscreen()
}
const needsFullscreen = computed(() => inProgress.value && fullscreenSupported() && !fullscreenBlocked.value && !fullscreen.value)
watch(inProgress, (live) => {
  focusMode.value = Boolean(live)
  if (live) rememberActiveInterview(interview.value.id, interview.value.deadline, auth.user?.id)
  else if (interview.value) {
    forgetActiveInterview()
    exitFullscreen()
  }
}, { immediate: true })

onBeforeRouteLeave(() => {
  if (!inProgress.value) return true
  toast.error('Finish or end the interview first — the rest of KAFKA opens again afterwards.')
  return false
})
function onBeforeUnload(event) {
  if (inProgress.value) event.preventDefault() // the browser asks "Leave site?"
}

const steps = computed(() => interview.value?.steps ?? [])
const current = computed(() => steps.value.find((s) => s.stage !== 'done') ?? null)
const position = computed(() => (current.value ? steps.value.indexOf(current.value) + 1 : steps.value.length))
const title = computed(() => {
  const i = interview.value
  if (!i) return 'Mock interview'
  return i.company ? `${i.role || 'Interview'} at ${i.company}` : 'General campus interview'
})

// Time's up, or nothing left to ask: finish (once).
watch([remaining, current, inProgress], ([left, step, live]) => {
  if (live && !finishing.value && !finishError.value && (left === 0 || step === null)) finish()
})

// --- the interviewer speaks ------------------------------------------------------------------
function spokenText(step) {
  if (!step) return ''
  if (step.stage === 'followup') return step.followup
  if (step.question?.answer_format === 'sql') {
    return `Here's a SQL question: ${step.question.title}. The tables and an example are on your screen. Write the query, and tell me how it works.`
  }
  if (step.kind === 'coding') {
    return `Here's a coding problem: ${step.question?.title}. Read it, ask yourself about edge cases, and solve it in the editor. Talk through your approach when you're done.`
  }
  return step.prompt
}
const voices = computed(() => interview.value?.voices ?? [])
const voiceOptions = computed(() => [
  ...voices.value.map((v) => ({ value: v, label: v[0].toUpperCase() + v.slice(1) })),
  { value: DEVICE_VOICE, label: 'Device voice' },
])
const selectedVoice = computed(() => (voiceOptions.value.some((o) => o.value === speech.voice.value) ? speech.voice.value : voiceOptions.value[0].value))

function speakCurrent() {
  const step = current.value
  if (!step) return
  speech.speak({
    url: `/interviews/${interview.value.id}/steps/${step.id}/speech/?part=${step.stage === 'followup' ? 'followup' : 'prompt'}`,
    voices: voices.value,
    text: spokenText(step),
  })
}
function chooseVoice(value) {
  speech.setVoice(value)
  speakCurrent() // hear it straight away
}
// Each question (and each follow-up) is read out once, when it first appears. Leaving and
// returning to full screen, or any other re-render, doesn't read it again — "Repeat" does.
const alreadySpoken = new Set()
watch(
  () => (inProgress.value && current.value && !needsFullscreen.value ? `${current.value.id}:${current.value.stage}` : null),
  (key) => {
    if (!key) return speech.stop() // overlay up or interview over: go quiet
    if (alreadySpoken.has(key)) return
    alreadySpoken.add(key)
    speakCurrent()
  },
)

// --- actions -------------------------------------------------------------------------------------
async function act(fn) {
  busy.value = true
  speech.stop()
  try {
    accept(await fn())
  } catch (err) {
    const apiError = err.apiError ?? toApiError(err)
    toast.error(apiError.fields ? Object.values(apiError.fields).flat()[0] : apiError.message)
    if (apiError.status === 400) await load() // e.g. time ran out: show the real state
  } finally {
    busy.value = false
  }
}

const id = () => interview.value.id
const answer = (text) => act(() => interviewsApi.answer(id(), current.value.id, text))
const answerFollowup = (text) => act(() => interviewsApi.followup(id(), current.value.id, text))
const skip = () => act(() => interviewsApi.skip(id(), current.value.id))
const submitCode = (payload) => act(() => interviewsApi.code(id(), current.value.id, payload))

async function finish() {
  finishing.value = true
  finishError.value = null
  speech.stop()
  try {
    accept(await interviewsApi.finish(id()))
  } catch (err) {
    finishError.value = err.apiError ?? toApiError(err)
    await load()
  } finally {
    finishing.value = false
  }
}

async function endEarly() {
  const ok = await confirmDialog({
    title: 'End the interview?',
    message: 'Questions you haven’t answered count as skipped, and your report card is written straight away.',
    confirmLabel: 'End interview',
    cancelLabel: 'Keep going',
    tone: 'danger',
  })
  if (ok) finish()
}

const DOT = { done: 'bg-accent', current: 'bg-fg', skipped: 'bg-rule' }
function dotState(step) {
  if (step.status === 'skipped') return 'skipped'
  if (step.stage === 'done') return 'done'
  return step === current.value ? 'current' : 'todo'
}
</script>

<template>
  <div class="k-container py-8 lg:max-w-[100rem] lg:py-10">
    <KErrorState v-if="loadError" :message="loadError.message" @retry="load" />
    <div v-else-if="!interview" class="max-w-3xl"><KSkeleton :lines="8" height="1.25rem" /></div>

    <!-- ===================================== REPORT ===================================== -->
    <template v-else-if="!inProgress">
      <header class="mb-10 flex flex-wrap items-end justify-between gap-4">
        <div>
          <RouterLink :to="{ name: 'interview' }" class="k-label inline-flex items-center gap-2 text-[11px] text-muted hover:text-fg">
            <KIcon name="arrow-left" :size="12" /> Interviews
          </RouterLink>
          <h1 class="k-display mt-4 text-[clamp(2.2rem,5vw,3.75rem)] leading-[0.95] normal-case tracking-[-0.035em]">Your report card</h1>
          <p class="mt-3 text-sm text-muted">{{ title }} · {{ interview.length_label }}</p>
        </div>
      </header>
      <InterviewReport v-if="interview.report" :interview="interview" @again="router.push({ name: 'interview' })" />
      <div v-else class="flex max-w-xl flex-col items-start gap-4 border border-rule-soft bg-surface p-6">
        <template v-if="finishing">
          <p class="flex items-center gap-3"><span class="size-4 animate-spin rounded-full border-2 border-accent border-r-transparent" aria-hidden="true" />Writing your report card…</p>
          <p class="text-sm text-muted">The interviewer is reviewing every answer. This takes up to a minute.</p>
        </template>
        <template v-else>
          <p>Your report card couldn't be written yet.</p>
          <p class="text-sm text-muted">{{ finishError?.message || 'The AI was busy.' }} Your answers are saved.</p>
          <button type="button" class="k-label bg-accent px-5 py-3 text-[11px] text-on-accent" @click="finish">Try again</button>
        </template>
      </div>
    </template>

    <!-- ===================================== LIVE ===================================== -->
    <template v-else>
      <!-- top bar -->
      <div class="sticky top-0 z-20 -mx-4 mb-8 border-b border-rule-soft bg-canvas/90 px-4 py-3 backdrop-blur sm:mx-0 sm:border sm:px-5">
        <div class="flex flex-wrap items-center gap-x-6 gap-y-3">
          <div class="min-w-0">
            <p class="truncate text-sm font-medium">{{ title }}</p>
            <p class="font-mono text-[11px] text-muted">Question {{ position }} of {{ steps.length }} · {{ interview.length_label }}</p>
          </div>
          <p class="font-mono text-2xl tabular-nums sm:mx-auto" :class="clockTone" role="timer" :aria-label="`${clock} remaining`">{{ clock }}</p>
          <div class="ml-auto flex items-center gap-2">
            <label class="sr-only" for="interviewer-voice">Interviewer's voice</label>
            <select
              id="interviewer-voice"
              class="k-label min-h-10 border border-rule-soft bg-canvas px-2 text-[10px] focus:border-accent focus:outline-none disabled:opacity-50"
              :value="selectedVoice"
              :disabled="speech.muted.value"
              title="The interviewer's voice"
              @change="chooseVoice($event.target.value)"
            >
              <option v-for="o in voiceOptions" :key="o.value" :value="o.value">{{ o.label }}</option>
            </select>
            <button
              type="button"
              class="k-label inline-flex min-h-10 items-center gap-2 border border-rule-soft px-3 text-[10px] hover:border-fg"
              :aria-pressed="!speech.muted.value"
              @click="speech.toggleMute"
            >
              {{ speech.muted.value ? 'Voice off' : 'Voice on' }}
            </button>
            <button type="button" class="k-label inline-flex min-h-10 items-center border border-danger px-3 text-[10px] text-danger hover:bg-danger/10" @click="endEarly">
              End interview
            </button>
          </div>
        </div>
        <ol class="mt-3 flex gap-1" aria-label="Interview progress">
          <li
            v-for="s in steps"
            :key="s.id"
            class="h-1 flex-1 transition-colors"
            :class="DOT[dotState(s)] ?? 'bg-rule-soft'"
            :title="`${s.kind_label} — ${dotState(s)}`"
          >
            <span class="sr-only">{{ s.kind_label }}: {{ dotState(s) }}</span>
          </li>
        </ol>
      </div>

      <div v-if="finishing || !current" class="mx-auto flex max-w-xl flex-col items-center gap-4 py-24 text-center">
        <span class="size-6 animate-spin rounded-full border-2 border-accent border-r-transparent" aria-hidden="true" />
        <p class="k-display text-3xl normal-case">That's the interview.</p>
        <p class="text-sm text-muted">Writing your report card — up to a minute.</p>
      </div>

      <!-- coding: the problem beside the editor -->
      <div v-else-if="current.kind === 'coding' && current.stage === 'answer'" class="grid grid-cols-1 gap-8 lg:grid-cols-12">
        <article class="min-w-0 lg:col-span-5">
          <div class="flex items-start gap-3">
            <span class="flex size-9 shrink-0 items-center justify-center rounded-full bg-accent text-sm font-semibold text-on-accent" aria-hidden="true">K</span>
            <p class="pt-1.5 text-sm text-muted">{{ spokenText(current) }}</p>
          </div>
          <h2 class="k-display mt-6 text-3xl normal-case tracking-[-0.02em]">{{ current.question.title }}</h2>
          <KMarkdown :source="current.prompt" class="mt-5" />
          <div v-if="current.question.coding?.examples?.length" class="mt-8">
            <ExampleList :examples="current.question.coding.examples" />
          </div>
          <div v-if="current.question.coding?.constraints" class="mt-8">
            <p class="k-eyebrow mb-3 text-muted">Constraints</p>
            <KMarkdown :source="current.question.coding.constraints" />
          </div>
        </article>
        <div class="min-w-0 lg:col-span-7">
          <div class="flex flex-col lg:sticky lg:top-36 lg:h-[calc(100vh-10.5rem)]">
            <CodeWorkspace
              :key="current.id"
              :slug="current.question.slug"
              :judge="current.question.coding.judge"
              interview
              class="lg:flex-1"
              @submitted="submitCode"
              @skip="skip"
            />
          </div>
        </div>
      </div>

      <!-- spoken rounds (and every follow-up) -->
      <div v-else class="mx-auto max-w-3xl">
        <p class="k-label text-[11px] text-accent-text">{{ current.kind_label }}<template v-if="current.stage === 'followup'"> · follow-up</template></p>

        <div v-if="current.stage === 'followup'" class="mt-4 border-l-2 border-rule-soft pl-4 text-sm text-muted">
          <p class="line-clamp-2">{{ current.question?.title || current.prompt }}</p>
          <p v-if="current.kind === 'coding' && current.code_result" class="mt-1">
            Your solution: {{ current.code_result.passed }} / {{ current.code_result.total }} tests passed.
          </p>
          <p v-else-if="current.answer" class="mt-1 line-clamp-2">You said: {{ current.answer }}</p>
        </div>

        <div class="mt-6 flex items-start gap-4">
          <span
            class="flex size-11 shrink-0 items-center justify-center rounded-full bg-accent text-base font-semibold text-on-accent"
            :class="speech.speaking.value ? 'k-speaking' : ''"
            aria-hidden="true"
          >K</span>
          <div class="min-w-0 flex-1">
            <p class="text-xs text-muted">Interviewer</p>
            <p v-if="current.stage === 'followup'" class="mt-2 text-xl leading-relaxed">{{ current.followup }}</p>
            <KMarkdown v-else :source="current.prompt" size="lg" class="mt-2" />
            <button
              type="button"
              class="k-label mt-3 inline-flex items-center gap-1.5 text-[10px] text-muted hover:text-fg disabled:opacity-50"
              :disabled="speech.muted.value"
              @click="speakCurrent"
            >
              <KIcon name="refresh" :size="11" /> Repeat the question
            </button>
          </div>
        </div>

        <InterviewAnswer
          :key="`${current.id}:${current.stage}`"
          class="mt-8"
          :busy="busy"
          :question-slug="current.question?.slug"
          :label="current.stage === 'followup' ? 'Your answer to the follow-up' : 'Your answer'"
          :format="current.stage === 'answer' && current.question?.answer_format === 'sql' ? 'sql' : 'text'"
          @submit="current.stage === 'followup' ? answerFollowup($event) : answer($event)"
          @skip="skip"
        />
        <p v-if="busy && current.kind === 'concept' && current.stage === 'answer'" class="mt-4 text-sm text-muted" aria-live="polite">
          The interviewer is thinking about your answer…
        </p>
      </div>

      <!-- Out of full screen (Esc, or after a reload): the interview waits behind this until you return. -->
      <div
        v-if="needsFullscreen"
        class="fixed inset-0 z-50 flex items-center justify-center bg-canvas/95 p-6 backdrop-blur"
        role="dialog"
        aria-modal="true"
        aria-labelledby="fullscreen-title"
      >
        <div class="max-w-md text-center">
          <p id="fullscreen-title" class="k-display text-3xl normal-case tracking-[-0.02em]">The interview runs in full screen</p>
          <p class="mt-3 text-sm text-muted">The clock is still running — {{ clock }} left. Return to full screen to carry on.</p>
          <div class="mt-8 flex flex-col items-center gap-4">
            <button
              type="button"
              class="k-label inline-flex min-h-12 items-center gap-2 bg-accent px-6 text-[11px] text-on-accent hover:brightness-95"
              @click="enterFullscreen"
            >
              Return to full screen
            </button>
            <button type="button" class="k-label text-[10px] text-danger hover:underline" @click="endEarly">End the interview instead</button>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.k-speaking {
  animation: k-speak 1.2s ease-in-out infinite;
}
@keyframes k-speak {
  0%, 100% { box-shadow: 0 0 0 0 color-mix(in srgb, var(--k-accent) 55%, transparent); }
  50% { box-shadow: 0 0 0 10px color-mix(in srgb, var(--k-accent) 0%, transparent); }
}
</style>
