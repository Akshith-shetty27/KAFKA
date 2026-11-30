<script setup>
/**
 * Mock interview: choose a length (30 or 45 minutes) and start. Below: past
 * interviews with their scores (and any unfinished one to resume); the × on a
 * row deletes that interview, so the list doesn't pile up.
 */
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import KButton from '@/components/ui/KButton.vue'
import KErrorState from '@/components/ui/KErrorState.vue'
import KIcon from '@/components/ui/KIcon.vue'
import { confirmDialog } from '@/composables/useConfirm'
import { activeInterviewId, enterFullscreen, exitFullscreen, forgetActiveInterview } from '@/composables/useFocusMode'
import { useToast } from '@/composables/useToast'
import { toApiError } from '@/services/http'
import { interviewsApi } from '@/services/interviews.api'
import { useAuthStore } from '@/stores/auth'
import { longDate } from '@/utils/format'

const router = useRouter()
const toast = useToast()
const auth = useAuthStore()

const LENGTHS = [
  { value: 'short', minutes: 30, rounds: ['Warm-up', '1 coding problem', '3 Core CS questions', '1 HR question'] },
  { value: 'full', minutes: 45, rounds: ['Warm-up', '2 coding problems', '4 Core CS questions', '2 HR questions'] },
]
const length = ref('short')

const history = ref(null)
const historyError = ref(null)
const starting = ref(false)

onMounted(async () => {
  try {
    history.value = await interviewsApi.list()
  } catch (err) {
    historyError.value = err.apiError ?? toApiError(err)
  }
})

const resumable = computed(() => (history.value ?? []).find((i) => i.status === 'in_progress' && new Date(i.deadline) > new Date()))

async function start() {
  enterFullscreen() // first, while this click still counts as the user's action
  starting.value = true
  try {
    const interview = await interviewsApi.start({ length: length.value })
    router.push({ name: 'interview-session', params: { id: interview.id } })
  } catch (err) {
    exitFullscreen()
    toast.error(`Couldn't start the interview: ${(err.apiError ?? toApiError(err)).message}`)
  } finally {
    starting.value = false
  }
}

const deleting = ref(null)
async function remove(i) {
  const ok = await confirmDialog({
    title: 'Delete this interview?',
    message: `The ${i.length === 'full' ? '45' : '30'}-minute interview from ${longDate(i.created_at.slice(0, 10))}, with its answers and report card, will be deleted. This can’t be undone.`,
    confirmLabel: 'Delete',
    tone: 'danger',
  })
  if (!ok) return
  deleting.value = i.id
  try {
    await interviewsApi.remove(i.id)
    history.value = history.value.filter((x) => x.id !== i.id)
    if (String(activeInterviewId(auth.user?.id)) === String(i.id)) forgetActiveInterview()
    toast.success('Interview deleted.')
  } catch (err) {
    toast.error(`Couldn't delete the interview: ${(err.apiError ?? toApiError(err)).message}`)
  } finally {
    deleting.value = null
  }
}

const READINESS = {
  ready: { label: 'Ready', tone: 'text-accent-text' },
  almost: { label: 'Almost there', tone: 'text-warning' },
  not_yet: { label: 'Keep practising', tone: 'text-danger' },
}
</script>

<template>
  <div class="k-container py-12 lg:py-16">
    <header class="max-w-3xl">
      <h1 class="k-display text-[clamp(2.5rem,6vw,4.5rem)] leading-[0.95] normal-case tracking-[-0.035em]">Mock interview</h1>
      <p class="mt-5 max-w-2xl text-lg leading-relaxed text-muted">
        One sitting with an AI interviewer, against the clock: a warm-up, coding in the editor, Core CS questions you answer
        out loud, and an HR round. You get a report card at the end.
      </p>
    </header>

    <div v-if="resumable" class="mt-10 flex flex-wrap items-center justify-between gap-4 border border-accent bg-surface p-5">
      <p class="text-sm">You have an interview in progress — the clock is still running.</p>
      <KButton :to="{ name: 'interview-session', params: { id: resumable.id } }" icon="arrow-right" @click="enterFullscreen">Resume</KButton>
    </div>

    <section class="mt-12 grid grid-cols-1 gap-10 lg:grid-cols-12" aria-labelledby="setup-title">
      <div class="lg:col-span-7">
        <h2 id="setup-title" class="k-eyebrow">Choose your interview</h2>
        <div class="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2" role="radiogroup" aria-label="Interview length">
          <button
            v-for="l in LENGTHS"
            :key="l.value"
            type="button"
            role="radio"
            :aria-checked="length === l.value"
            class="flex flex-col gap-4 border p-6 text-left transition-colors"
            :class="length === l.value ? 'border-accent bg-surface' : 'border-rule-soft hover:border-muted'"
            @click="length = l.value"
          >
            <span class="flex items-baseline justify-between gap-3">
              <span class="k-display text-5xl normal-case tracking-[-0.03em]">{{ l.minutes }}<span class="ml-1 text-lg text-muted">min</span></span>
              <span class="flex size-5 items-center justify-center rounded-full border" :class="length === l.value ? 'border-accent bg-accent text-on-accent' : 'border-rule'" aria-hidden="true">
                <KIcon v-if="length === l.value" name="check" :size="12" />
              </span>
            </span>
            <ul class="flex flex-col gap-1.5 text-sm text-muted">
              <li v-for="r in l.rounds" :key="r" class="flex gap-2"><span class="text-accent-text" aria-hidden="true">·</span>{{ r }}</li>
            </ul>
          </button>
        </div>

        <KButton class="mt-10" :loading="starting" icon="arrow-right" @click="start">Start the interview</KButton>
      </div>

      <aside class="lg:col-span-5">
        <div class="border border-rule-soft bg-surface p-6">
          <h2 class="k-eyebrow">Before you start</h2>
          <ul class="mt-4 flex flex-col gap-3 text-sm leading-relaxed">
            <li class="flex gap-3"><KIcon name="mic" :size="16" class="mt-0.5 shrink-0 text-accent-text" />Find a quiet room and allow the microphone — you'll answer most questions out loud.</li>
            <li class="flex gap-3"><KIcon name="alert" :size="16" class="mt-0.5 shrink-0 text-accent-text" />The clock can't be paused. Keep {{ length === 'full' ? 45 : 30 }} minutes free.</li>
            <li class="flex gap-3"><KIcon name="check" :size="16" class="mt-0.5 shrink-0 text-accent-text" />Think out loud, give examples, and say your complexity — that's what's scored.</li>
            <li class="flex gap-3"><KIcon name="arrow-right" :size="16" class="mt-0.5 shrink-0 text-accent-text" />Stuck? You can skip a question; it counts as unanswered.</li>
            <li class="flex gap-3"><KIcon name="eye-off" :size="16" class="mt-0.5 shrink-0 text-accent-text" />The interview opens in full screen, and the rest of KAFKA is closed until you finish or end it.</li>
          </ul>
        </div>
      </aside>
    </section>

    <section class="mt-20" aria-labelledby="history-title">
      <h2 id="history-title" class="k-eyebrow">Your interviews</h2>
      <KErrorState v-if="historyError" class="mt-5" :message="historyError.message" :retryable="false" />
      <p v-else-if="history && !history.length" class="mt-5 text-sm text-muted">No interviews yet. Your first report card will appear here.</p>
      <ul v-else-if="history" class="mt-5 divide-y divide-rule-soft border-y border-rule-soft">
        <li v-for="i in history" :key="i.id" class="flex items-center gap-2 transition-opacity" :class="deleting === i.id ? 'opacity-40' : ''">
          <RouterLink
            :to="{ name: 'interview-session', params: { id: i.id } }"
            class="flex min-w-0 flex-1 flex-wrap items-center gap-x-6 gap-y-1 py-4 transition-colors hover:bg-surface sm:px-2"
          >
            <span class="w-28 font-mono text-xs text-muted">{{ longDate(i.created_at.slice(0, 10)) }}</span>
            <span class="min-w-0 flex-1 text-sm">
              {{ i.company ? `${i.role} at ${i.company}` : 'General campus interview' }}
              <span class="text-muted"> · {{ i.length_label }}</span>
            </span>
            <span v-if="i.status === 'in_progress'" class="k-label text-[10px] text-warning">In progress</span>
            <span v-else-if="i.score !== null" class="flex items-baseline gap-3">
              <span class="text-xs" :class="READINESS[i.readiness]?.tone">{{ READINESS[i.readiness]?.label }}</span>
              <span class="k-display text-2xl normal-case">{{ i.score }}</span>
            </span>
            <span v-else class="text-xs text-muted">Report pending</span>
            <KIcon name="arrow-right" :size="14" class="text-muted" />
          </RouterLink>
          <button
            type="button"
            class="flex size-9 shrink-0 items-center justify-center text-muted transition-colors hover:bg-danger/10 hover:text-danger disabled:opacity-50"
            :aria-label="`Delete the interview from ${longDate(i.created_at.slice(0, 10))}`"
            :title="'Delete this interview'"
            :disabled="deleting === i.id"
            @click="remove(i)"
          >
            <KIcon name="close" :size="15" />
          </button>
        </li>
      </ul>
    </section>
  </div>
</template>
