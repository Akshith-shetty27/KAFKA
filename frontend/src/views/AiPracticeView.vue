<script setup>
/**
 * Practise with AI — fresh questions for one topic (or coding pattern),
 * beyond the fixed bank: /prepare/<track>/ai?topic=… | ?pattern=…
 *
 *   aptitude (quant, logical)  → a new question from KAFKA's generators (answers worked out exactly)
 *   verbal, Core CS            → written by the AI: multiple choice or explain-in-your-own-words
 *   coding                     → a problem written by the AI, tested in the browser, then an AI code review
 *
 * The current question's id sits in the URL (?q=), so a refresh keeps it.
 * Nothing here changes the student's progress on the bank.
 */
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import AnswerPractice from '@/components/question/AnswerPractice.vue'
import McqOptions from '@/components/question/McqOptions.vue'
import RevealPanel from '@/components/question/RevealPanel.vue'
import AiCodingPractice from '@/components/practice/AiCodingPractice.vue'
import KButton from '@/components/ui/KButton.vue'
import KDifficulty from '@/components/ui/KDifficulty.vue'
import KErrorState from '@/components/ui/KErrorState.vue'
import KEyebrow from '@/components/ui/KEyebrow.vue'
import KIcon from '@/components/ui/KIcon.vue'
import KMarkdown from '@/components/ui/KMarkdown.vue'
import KSelect from '@/components/ui/KSelect.vue'
import KSkeleton from '@/components/ui/KSkeleton.vue'
import { useAsync } from '@/composables/useAsync'
import { useToast } from '@/composables/useToast'
import { catalogApi } from '@/services/catalog.api'
import { toApiError } from '@/services/http'
import { practiceApi } from '@/services/practice.api'

const route = useRoute()
const router = useRouter()
const toast = useToast()

const category = computed(() => route.params.category)
const isCoding = computed(() => category.value === 'coding')
const topicSlug = computed(() => route.query.topic ?? '')
const patternSlug = computed(() => route.query.pattern ?? '')

// --- the track, its topics / patterns ---------------------------------------------------------
const categories = useAsync(() => catalogApi.categories())
const topics = useAsync(() => catalogApi.topics(category.value))
const patterns = useAsync(() => catalogApi.patterns())
onMounted(() => Promise.all([categories.run(), topics.run(), patterns.run()]))
watch(category, () => topics.run())

const track = computed(() => categories.data.value?.find((c) => c.slug === category.value) ?? null)
const sections = computed(() =>
  isCoding.value
    ? (patterns.data.value ?? []).filter((p) => p.question_count > 0)
    : (topics.data.value ?? []),
)
const scope = computed(() => sections.value.find((s) => s.slug === (isCoding.value ? patternSlug.value : topicSlug.value)) ?? null)
const sectionOptions = computed(() => [
  { value: '', label: isCoding.value ? 'Any pattern' : 'Any topic' },
  ...sections.value.map((s) => ({ value: s.slug, label: s.name })),
])
function chooseSection(slug) {
  router.replace({ query: slug ? { [isCoding.value ? 'pattern' : 'topic']: slug } : {} })
  question.value = null
}

// Aptitude topics with a generator get exactly-worked questions; the rest are AI-written.
const GENERATED = new Set([
  'percentages', 'profit-and-loss', 'time-and-work', 'speed-time-distance', 'averages', 'ratio-and-proportion',
  'simple-and-compound-interest', 'number-series', 'blood-relations', 'coding-decoding', 'direction-sense',
])
const intro = computed(() => {
  if (isCoding.value) return 'A new problem written by KAFKA’s AI. Run it against tests in your browser, then get an AI review of your code.'
  if (category.value === 'aptitude' && GENERATED.has(topicSlug.value))
    return 'A fresh question from KAFKA’s question generators — new numbers every time, with the answer worked out exactly.'
  return 'A new question written by KAFKA’s AI for this topic, checked the same way as the question bank.'
})

// --- settings (remembered per track in this browser) ------------------------------------------
const storeKey = (name) => `kafka:ai-practice:${category.value}:${name}`
function read(name, fallback) {
  try {
    return localStorage.getItem(storeKey(name)) ?? fallback
  } catch {
    return fallback
  }
}
function remember(name, value) {
  try {
    localStorage.setItem(storeKey(name), value)
  } catch {
    /* storage unavailable: settings just aren't remembered */
  }
}
const difficulty = ref(read('difficulty', 'easy'))
const kind = ref(read('kind', ''))
watch(difficulty, (v) => remember('difficulty', v))
watch(kind, (v) => remember('kind', v))
const DIFFICULTIES = ['easy', 'medium', 'hard']
const KINDS = [
  { value: '', label: 'Mixed' },
  { value: 'mcq', label: 'Multiple choice' },
  { value: 'concept', label: 'Explain it' },
]
const showKinds = computed(() => category.value === 'core-cs')

// --- the question -------------------------------------------------------------------------------
const question = ref(null)
const loading = ref(false)
const error = ref(null)
const tally = ref({ answered: 0, correct: 0 })

async function newQuestion() {
  if (loading.value) return
  loading.value = true
  error.value = null
  try {
    const q = await practiceApi.generate({
      category: category.value,
      topic: isCoding.value ? '' : topicSlug.value,
      pattern: isCoding.value ? patternSlug.value : '',
      difficulty: difficulty.value,
      kind: showKinds.value ? kind.value : '',
    })
    question.value = q
    router.replace({ query: { ...route.query, q: q.id } })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  } catch (err) {
    error.value = err.apiError ?? toApiError(err)
  } finally {
    loading.value = false
  }
}

async function load(id) {
  loading.value = true
  error.value = null
  try {
    question.value = await practiceApi.get(id)
  } catch {
    question.value = null
    const { q, ...rest } = route.query // gone (pruned) or not mine: start fresh
    void q
    router.replace({ query: rest })
  } finally {
    loading.value = false
  }
}
watch(
  () => route.query.q,
  (id) => {
    if (id && String(question.value?.id) !== String(id)) load(id)
  },
  { immediate: true },
)

// multiple choice
const answering = ref(false)
const mcqResult = computed(() =>
  question.value?.result ? { selectedId: question.value.result.selected, correctId: question.value.result.answer } : null,
)
async function submitAnswer(option) {
  answering.value = true
  try {
    const result = await practiceApi.answer(question.value.id, option)
    question.value = { ...question.value, result }
    count(result.is_correct)
  } catch (err) {
    toast.error((err.apiError ?? toApiError(err)).message)
  } finally {
    answering.value = false
  }
}

// explain it
const showModel = ref(false)
watch(question, () => (showModel.value = false))
async function checkConcept(text) {
  const review = await practiceApi.review(question.value.id, { answer: text })
  count(review.verdict === 'correct')
  return review
}

function count(correct) {
  tally.value = { answered: tally.value.answered + 1, correct: tally.value.correct + (correct ? 1 : 0) }
}

const sourceLabel = computed(() =>
  question.value?.source === 'generator' ? 'Generated · answer worked out exactly' : 'Written by KAFKA’s AI',
)
const scopeName = computed(() => question.value?.pattern?.name ?? question.value?.topic?.name ?? scope.value?.name ?? null)
const backTo = computed(() => ({
  name: 'practice',
  params: { category: category.value },
  query: isCoding.value ? (patternSlug.value ? { pattern: patternSlug.value } : {}) : topicSlug.value ? { topic: topicSlug.value } : {},
}))
</script>

<template>
  <div class="k-container py-12 lg:py-16">
    <header class="max-w-3xl">
      <KEyebrow tone="muted">
        <RouterLink :to="{ name: 'prepare' }" class="hover:text-fg">Prepare</RouterLink> ·
        <RouterLink :to="backTo" class="hover:text-fg">{{ track?.name ?? '…' }}</RouterLink> · Practise with AI
      </KEyebrow>
      <h1 class="k-display mt-5 text-[clamp(2.5rem,6vw,4.5rem)] leading-[0.95] normal-case tracking-[-0.035em]">
        {{ scope?.name ?? (isCoding ? 'Any pattern' : 'Any topic') }}<span class="text-accent">.</span>
      </h1>
      <p class="mt-5 max-w-2xl text-lg leading-relaxed text-muted">{{ intro }}</p>
    </header>

    <!-- settings -->
    <section class="mt-10 flex flex-col gap-6 border-y border-rule-soft py-6 md:flex-row md:flex-wrap md:items-end md:gap-x-10" aria-label="Question settings">
      <KSelect
        class="md:w-64"
        :model-value="isCoding ? patternSlug : topicSlug"
        :label="isCoding ? 'Pattern' : 'Topic'"
        :options="sectionOptions"
        @update:model-value="chooseSection"
      />
      <div>
        <p class="k-eyebrow text-muted">Difficulty</p>
        <div class="mt-2 flex" role="radiogroup" aria-label="Difficulty">
          <button
            v-for="d in DIFFICULTIES"
            :key="d"
            type="button"
            role="radio"
            :aria-checked="difficulty === d"
            class="k-label -ml-px min-h-10 border px-4 text-[11px] capitalize transition-colors first:ml-0"
            :class="difficulty === d ? 'relative z-10 border-accent bg-accent/10 text-fg' : 'border-rule-soft text-muted hover:text-fg'"
            @click="difficulty = d"
          >
            {{ d }}
          </button>
        </div>
      </div>
      <div v-if="showKinds">
        <p class="k-eyebrow text-muted">Question type</p>
        <div class="mt-2 flex" role="radiogroup" aria-label="Question type">
          <button
            v-for="k in KINDS"
            :key="k.value"
            type="button"
            role="radio"
            :aria-checked="kind === k.value"
            class="k-label -ml-px min-h-10 border px-4 text-[11px] whitespace-nowrap transition-colors first:ml-0"
            :class="kind === k.value ? 'relative z-10 border-accent bg-accent/10 text-fg' : 'border-rule-soft text-muted hover:text-fg'"
            @click="kind = k.value"
          >
            {{ k.label }}
          </button>
        </div>
      </div>
      <div class="flex flex-wrap items-center gap-6 md:ml-auto">
        <p v-if="tally.answered" class="font-mono text-xs text-muted" aria-live="polite">
          This session: <span class="text-fg">{{ tally.correct }}</span> / {{ tally.answered }} right
        </p>
        <KButton class="whitespace-nowrap" :loading="loading" icon="sparkle" @click="newQuestion">{{ question ? 'New question' : 'Give me a question' }}</KButton>
      </div>
    </section>

    <!-- the question -->
    <div class="mt-12">
      <KErrorState v-if="error" :message="error.message" :retryable="![400, 502].includes(error.status)" @retry="newQuestion" />

      <div v-else-if="loading" class="max-w-3xl" aria-live="polite">
        <p class="flex items-center gap-3 text-sm text-muted">
          <span class="size-3 animate-spin rounded-full border-2 border-current border-r-transparent" aria-hidden="true" />
          {{ isCoding || !GENERATED.has(topicSlug) ? 'KAFKA is writing a new question…' : 'Generating a new question…' }}
        </p>
        <KSkeleton class="mt-6" :lines="6" />
      </div>

      <div v-else-if="!question" class="max-w-3xl border border-dashed border-rule-soft p-8 text-center">
        <KIcon name="sparkle" :size="22" class="mx-auto text-accent-text" />
        <p class="mt-4 text-lg">Pick a difficulty and get a question you haven’t seen.</p>
        <p class="mt-2 text-sm text-muted">Practice here doesn’t change your progress on the question bank.</p>
      </div>

      <article v-else :key="question.id" :aria-label="question.title">
        <div class="flex flex-wrap items-center gap-x-5 gap-y-2">
          <KDifficulty :level="question.difficulty" />
          <span v-if="scopeName" class="k-eyebrow text-muted">{{ scopeName }}</span>
          <span class="k-label inline-flex items-center gap-1.5 border border-rule-soft px-2 py-1 text-[10px] text-muted">
            <KIcon name="sparkle" :size="11" class="text-accent-text" /> {{ sourceLabel }}
          </span>
        </div>
        <h2 class="k-display mt-4 text-[clamp(1.75rem,3.5vw,2.75rem)] leading-tight normal-case tracking-[-0.02em]">{{ question.title }}</h2>

        <!-- coding -->
        <div v-if="question.question_type === 'coding'" class="mt-8">
          <AiCodingPractice :question="question" @attempted="count" />
        </div>

        <div v-else class="mt-8 max-w-3xl">
          <KMarkdown :source="question.statement" size="lg" />

          <!-- multiple choice -->
          <template v-if="question.question_type === 'mcq'">
            <section class="mt-10" aria-label="Options">
              <McqOptions :options="question.options" :result="mcqResult" :submitting="answering" @submit="submitAnswer" />
            </section>
            <Transition enter-active-class="transition duration-500 ease-[var(--ease-out-soft)]" enter-from-class="translate-y-3 opacity-0">
              <section v-if="question.result" class="mt-10 border-t border-rule pt-8" aria-live="polite">
                <p class="k-display text-4xl normal-case tracking-[-0.03em]" :class="question.result.is_correct ? 'text-accent-text' : 'text-danger'">
                  {{ question.result.is_correct ? 'Correct.' : 'Not quite.' }}
                </p>
                <div class="mt-6">
                  <KEyebrow as="h3" tone="muted" class="mb-4">Explanation</KEyebrow>
                  <KMarkdown :source="question.result.explanation" />
                </div>
              </section>
            </Transition>
          </template>

          <!-- explain it -->
          <div v-else class="mt-12 flex flex-col gap-12">
            <AnswerPractice :format="question.answer_format" :checker="checkConcept" @compare="showModel = true" />
            <RevealPanel v-model:open="showModel" title="Model answer" prompt="Answer it yourself first, then compare." action-label="Show model answer">
              <KMarkdown :source="question.model_answer" />
            </RevealPanel>
          </div>
        </div>

        <div class="mt-14 flex flex-wrap items-center gap-x-10 gap-y-4 border-t border-rule-soft pt-8">
          <KButton :loading="loading" icon="sparkle" @click="newQuestion">Next question</KButton>
          <RouterLink :to="backTo" class="k-label inline-flex items-center gap-3 border-b border-current pb-2 hover:text-accent-text">
            Back to the question bank
          </RouterLink>
        </div>
        <p v-if="question.source === 'ai'" class="mt-6 text-xs text-muted">
          Written by KAFKA’s AI for practice. If something looks wrong, ask KAFKA about it.
        </p>
      </article>
    </div>
  </div>
</template>
