<script setup>
/**
 * The candidate's answer in a spoken round: press the mic and talk (Whisper
 * turns it into text, which you can correct), or type. "Submit answer" sends
 * it; "Skip" moves on without one.
 */
import { computed, nextTick, onMounted, ref, useId } from 'vue'

import KIcon from '@/components/ui/KIcon.vue'
import { useRecorder } from '@/composables/useRecorder'
import { assistantApi } from '@/services/assistant.api'
import { toApiError } from '@/services/http'
import { useAssistantStore } from '@/stores/assistant'

const props = defineProps({
  busy: { type: Boolean, default: false },
  /** Helps Whisper spell the question's terms. */
  questionSlug: { type: String, default: null },
  label: { type: String, default: 'Your answer' },
  /** 'sql': the answer is a query — a code-style box, typed rather than spoken. */
  format: { type: String, default: 'text' },
  skippable: { type: Boolean, default: true },
  submitLabel: { type: String, default: 'Submit answer' },
  placeholder: { type: String, default: '' },
})
const isSql = computed(() => props.format === 'sql')
const emit = defineEmits(['submit', 'skip'])

const id = useId()
const text = ref('')
const box = ref(null)
const error = ref('')
const transcribing = ref(false)
const voice = ref(false)
const assistant = useAssistantStore()
const recorder = useRecorder({ maxSeconds: 240, onAutoStop: transcribe })

onMounted(async () => {
  const status = await assistant.loadStatus()
  voice.value = recorder.supported && Boolean(status?.voice)
})

const clock = (s) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
const canSubmit = computed(() => text.value.trim().length > 0 && !props.busy && !transcribing.value && !recorder.recording.value)

async function toggleMic() {
  error.value = ''
  if (recorder.recording.value) return transcribe(await recorder.stop())
  if (!(await recorder.start())) error.value = recorder.error.value
}

async function transcribe(result) {
  if (!result?.blob?.size || result.seconds < 1) return
  transcribing.value = true
  try {
    const { text: heard } = await assistantApi.transcribe(result.blob, { questionSlug: props.questionSlug, extension: result.extension })
    if (!heard) {
      error.value = "Didn't catch that — try again a little closer to the mic, or type your answer."
      return
    }
    text.value = (text.value ? `${text.value.trimEnd()} ` : '') + heard
    await nextTick()
    box.value?.focus()
  } catch (err) {
    error.value = (err.apiError ?? toApiError(err)).message
  } finally {
    transcribing.value = false
  }
}

function submit() {
  if (canSubmit.value) emit('submit', text.value.trim())
}
</script>

<template>
  <div>
    <div
      class="border bg-surface transition-colors"
      :class="recorder.recording.value ? 'border-danger' : 'border-rule-soft focus-within:border-accent'"
    >
      <label :for="`${id}-box`" class="sr-only">{{ label }}</label>
      <textarea
        :id="`${id}-box`"
        ref="box"
        v-model="text"
        :rows="isSql ? 9 : 6"
        maxlength="4000"
        :readonly="busy || transcribing"
        :spellcheck="!isSql"
        :placeholder="placeholder || (isSql ? 'SELECT …  — write your query here' : voice ? 'Press the mic and answer out loud — or type here.' : 'Type your answer…')"
        class="block min-h-36 w-full resize-y bg-transparent p-4 leading-relaxed placeholder:text-muted focus:outline-none"
        :class="isSql ? 'font-mono text-sm' : ''"
        @keydown.meta.enter.prevent="submit"
        @keydown.ctrl.enter.prevent="submit"
      />
      <div class="flex flex-wrap items-center gap-3 border-t border-rule-soft px-3 py-3">
        <button
          v-if="voice && !isSql"
          type="button"
          class="k-label inline-flex min-h-11 items-center gap-2 border px-4 text-[11px] transition-colors disabled:opacity-50"
          :class="recorder.recording.value ? 'border-danger bg-danger/10 text-danger' : 'border-accent text-accent-text hover:bg-accent/10'"
          :aria-pressed="recorder.recording.value"
          :disabled="busy || transcribing"
          @click="toggleMic"
        >
          <template v-if="recorder.recording.value">
            <span class="size-2 animate-pulse rounded-full bg-danger" aria-hidden="true" />
            Stop · {{ clock(recorder.seconds.value) }}
          </template>
          <template v-else-if="transcribing">
            <span class="size-3 animate-spin rounded-full border-2 border-current border-r-transparent" aria-hidden="true" />
            Listening back…
          </template>
          <template v-else><KIcon name="mic" :size="15" /> {{ text ? 'Add by voice' : 'Answer by voice' }}</template>
        </button>
        <span class="sr-only" aria-live="polite">{{ recorder.recording.value ? 'Recording.' : transcribing ? 'Transcribing.' : '' }}</span>
        <div class="ml-auto flex items-center gap-2">
          <button
            v-if="skippable"
            type="button"
            class="k-label min-h-11 px-3 text-[11px] text-muted hover:text-fg disabled:opacity-50"
            :disabled="busy || recorder.recording.value"
            @click="emit('skip')"
          >
            Skip
          </button>
          <button
            type="button"
            class="k-label inline-flex min-h-11 items-center gap-2 bg-accent px-5 text-[11px] text-on-accent transition-[filter] hover:brightness-95 disabled:opacity-50"
            :disabled="!canSubmit"
            @click="submit"
          >
            <span v-if="busy" class="size-3 animate-spin rounded-full border-2 border-current border-r-transparent" aria-hidden="true" />
            {{ submitLabel }}
          </button>
        </div>
      </div>
    </div>
    <p v-if="error" class="mt-3 text-sm text-danger" role="alert">{{ error }}</p>
  </div>
</template>
