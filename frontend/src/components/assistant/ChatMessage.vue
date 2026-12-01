<script setup>
import KCopyButton from '@/components/ui/KCopyButton.vue'
import KMarkdown from '@/components/ui/KMarkdown.vue'

import KAssistantMark from './KAssistantMark.vue'

defineProps({
  message: { type: Object, required: true },
  /** Show one-tap follow-ups under this reply (the latest finished answer only). */
  followups: { type: Boolean, default: false },
})
const emit = defineEmits(['followup'])

// One tap turns into the student's next message, so going simpler or deeper never needs typing.
const FOLLOWUPS = [
  { label: 'Explain it more simply', prompt: 'Explain that more simply, like I am a beginner — fewer technical words.' },
  { label: 'Show another example', prompt: 'Show me one more concrete example of that, step by step.' },
  { label: 'Go one level deeper', prompt: 'Go one level deeper on that — what would an interviewer ask next?' },
  { label: 'Quiz me', prompt: 'Quiz me on that: ask me 3 short questions one at a time, and wait for my answer to each.' },
]

const MODE_LABEL = { hint: 'Hint', explain: 'Explain the solution', review: 'Review my answer' }
const STATUS_NOTE = {
  incomplete: 'Stopped before the end',
  error: 'Interrupted by an error',
  refused: 'Declined',
}
</script>

<template>
  <!-- Student -->
  <div v-if="message.role === 'user'" class="flex flex-col items-end gap-1.5">
    <span v-if="message.mode !== 'chat'" class="k-eyebrow text-[10px] text-accent-text">
      {{ MODE_LABEL[message.mode] }}<template v-if="message.mode === 'hint'"> · level {{ message.hint_level }}</template>
    </span>
    <p class="max-w-[85%] bg-surface px-4 py-3 text-[15px] leading-relaxed whitespace-pre-wrap">{{ message.content }}</p>
  </div>

  <!-- KAFKA -->
  <div v-else class="border-l-2 border-accent pl-4 sm:pl-5">
    <p class="mb-3 flex items-center gap-2.5">
      <KAssistantMark :active="message.status === 'streaming'" :size="14" />
      <span class="k-eyebrow text-[10px] text-accent-text">Kafka</span>
    </p>
    <p v-if="message.status === 'streaming' && !message.content" class="k-eyebrow py-1 text-[10px] text-muted" role="status">
      Thinking…
    </p>
    <KMarkdown v-else :source="message.content" class="k-answer" />
    <span v-if="message.status === 'streaming' && message.content" class="ml-0.5 inline-block h-4 w-1.5 animate-pulse bg-accent align-middle" aria-hidden="true" />
    <p v-if="STATUS_NOTE[message.status]" class="k-eyebrow mt-3 text-[10px] text-muted">{{ STATUS_NOTE[message.status] }}</p>
    <div v-if="message.status !== 'streaming' && message.content" class="mt-3 flex">
      <KCopyButton :text="message.content" label="Copy reply" variant="inline" />
    </div>
    <div v-if="followups && message.status === 'complete'" class="mt-4 flex flex-wrap gap-2" role="group" aria-label="Follow up">
      <button
        v-for="f in FOLLOWUPS"
        :key="f.label"
        type="button"
        class="border border-rule-soft px-3 py-1.5 text-xs transition-colors hover:border-accent hover:text-accent-text"
        @click="emit('followup', f.prompt)"
      >
        {{ f.label }}
      </button>
    </div>
  </div>
</template>
