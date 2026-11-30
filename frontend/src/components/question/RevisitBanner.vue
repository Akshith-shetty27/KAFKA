<script setup>
/**
 * On a question that's due for a revisit: do it again from memory.
 *   coding  — the editor starts fresh; an accepted Submit counts as remembered
 *   concept — answer it, then "I remembered it" / "I need another look"
 * "I need another look" brings it back tomorrow and restarts the 3 · 7 · 21 day schedule.
 */
import { computed, ref } from 'vue'

import KIcon from '@/components/ui/KIcon.vue'
import { useToast } from '@/composables/useToast'
import { toApiError } from '@/services/http'
import { progressApi } from '@/services/progress.api'

const props = defineProps({
  slug: { type: String, required: true },
  kind: { type: String, required: true }, // question_type
  revisit: { type: Object, required: true },
  completedAt: { type: String, default: null },
})
const emit = defineEmits(['updated'])
const toast = useToast()
const busy = ref(false)

const since = computed(() => {
  const from = props.revisit.last_reviewed_on ?? props.completedAt?.slice(0, 10)
  if (!from) return ''
  const days = Math.round((Date.now() - new Date(`${from}T12:00:00`).getTime()) / 86400000)
  return days <= 0 ? 'today' : days === 1 ? 'yesterday' : `${days} days ago`
})

async function answer(remembered) {
  busy.value = true
  try {
    const { revisit } = await progressApi.revisit(props.slug, remembered)
    emit('updated', revisit)
  } catch (err) {
    toast.error((err.apiError ?? toApiError(err)).message)
  } finally {
    busy.value = false
  }
}

const nextIn = computed(() => {
  const days = props.revisit.days_until
  return days === 1 ? 'tomorrow' : `in ${days} days`
})
</script>

<template>
  <section class="mt-8 border border-accent bg-surface p-5" aria-label="Revisit">
    <!-- due -->
    <template v-if="revisit.due">
      <div class="flex flex-wrap items-start gap-4">
        <KIcon name="refresh" :size="18" class="mt-0.5 shrink-0 text-accent-text" />
        <div class="min-w-0 flex-1">
          <p class="font-medium">Revisit — {{ kind === 'coding' ? 'solve' : 'answer' }} it again from memory</p>
          <p class="mt-1 text-sm text-muted">
            <template v-if="since">You last did this {{ since }}. </template>
            <template v-if="kind === 'coding'">The editor starts fresh — an accepted Submit counts as remembered.</template>
            <template v-else>Answer it before opening the model answer, then say how it went.</template>
          </p>
        </div>
      </div>
      <div class="mt-4 flex flex-wrap gap-3 sm:pl-9">
        <button
          v-if="kind !== 'coding'"
          type="button"
          class="k-label inline-flex min-h-10 items-center gap-2 bg-accent px-4 text-[11px] text-on-accent hover:brightness-95 disabled:opacity-60"
          :disabled="busy"
          @click="answer(true)"
        >
          <KIcon name="check" :size="13" /> I remembered it
        </button>
        <button
          type="button"
          class="k-label inline-flex min-h-10 items-center border border-rule px-4 text-[11px] hover:border-fg disabled:opacity-60"
          :disabled="busy"
          @click="answer(false)"
        >
          I need another look
        </button>
      </div>
    </template>

    <!-- just done -->
    <div v-else class="flex items-center gap-3 text-sm" aria-live="polite">
      <KIcon name="check" :size="16" class="text-accent-text" />
      <span>
        <template v-if="revisit.stage > 0">Remembered — it comes back {{ nextIn }}.</template>
        <template v-else>No problem — it comes back {{ nextIn }} for another go.</template>
      </span>
    </div>
  </section>
</template>
