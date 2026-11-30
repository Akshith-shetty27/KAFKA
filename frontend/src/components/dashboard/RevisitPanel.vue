<script setup>
/**
 * "Revisit today": solved coding problems and understood Core CS questions that are due to be
 * done again from memory (spaced repetition: 3, 7, 21, then 60 days), most overdue first.
 */
import KDifficulty from '@/components/ui/KDifficulty.vue'
import KEmptyState from '@/components/ui/KEmptyState.vue'
import { longDate } from '@/utils/format'

defineProps({
  data: { type: Object, required: true },
})

function overdue(item) {
  const days = -item.days_until
  if (days <= 0) return 'Due today'
  return days === 1 ? '1 day overdue' : `${days} days overdue`
}
</script>

<template>
  <div>
    <ul v-if="data.due.length">
      <li v-for="(r, i) in data.due" :key="r.question.slug" :class="i > 0 ? 'border-t border-rule-soft' : ''">
        <RouterLink
          :to="{ name: 'question', params: { slug: r.question.slug } }"
          class="group grid grid-cols-[1fr_auto] items-center gap-x-6 gap-y-2 py-4 sm:grid-cols-[minmax(0,1fr)_8rem_9rem]"
        >
          <div class="min-w-0">
            <p class="truncate font-medium group-hover:text-accent-text">{{ r.question.title }}</p>
            <p class="mt-1 truncate text-sm text-muted">
              {{ r.question.category.name }} · {{ r.question.topic.name }}
              <template v-if="r.review_count"> · revisited {{ r.review_count }}×</template>
            </p>
          </div>
          <KDifficulty :level="r.question.difficulty" class="hidden sm:inline-flex" />
          <span class="text-right text-sm" :class="r.days_until < 0 ? 'text-warning' : 'text-accent-text'">{{ overdue(r) }}</span>
        </RouterLink>
      </li>
    </ul>
    <KEmptyState v-else-if="data.total" title="Nothing to revisit today" glyph="✓">
      You're up to date.
      <template v-if="data.next_due_on">The next one comes back on {{ longDate(data.next_due_on) }}.</template>
    </KEmptyState>
    <KEmptyState v-else title="Nothing to revisit yet" glyph="↻">
      Problems you solve come back here after 3, 7 and 21 days, so you remember them on interview day.
    </KEmptyState>
    <p v-if="data.due_count > data.due.length" class="mt-4 text-sm text-muted">
      and {{ data.due_count - data.due.length }} more due — work through these first.
    </p>
  </div>
</template>
