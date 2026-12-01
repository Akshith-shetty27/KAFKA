<script setup>
/**
 * One question. Layout adapts to the type:
 *   coding  → problem on the left (statement, examples, constraints, approach and solution
 *             reveals), code workspace on the right (write, run, submit — completes on Accepted)
 *   mcq     → statement, options, server-graded result + explanation
 *   concept → statement, your answer (typed or spoken, AI feedback), model answer (reveal), SQL solution if any
 * Opening the page records an "attempt" for progress tracking.
 */
import { computed, defineAsyncComponent, nextTick, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

import AssistantDrawer from '@/components/assistant/AssistantDrawer.vue'
import AnswerPractice from '@/components/question/AnswerPractice.vue'
import RevisitBanner from '@/components/question/RevisitBanner.vue'
import ExampleList from '@/components/question/ExampleList.vue'
import McqOptions from '@/components/question/McqOptions.vue'
import QuestionMobileBar from '@/components/question/QuestionMobileBar.vue'
import QuestionAside from '@/components/question/QuestionAside.vue'
import RevealPanel from '@/components/question/RevealPanel.vue'
import KCodeBlock from '@/components/ui/KCodeBlock.vue'
import KEmptyState from '@/components/ui/KEmptyState.vue'
import KErrorState from '@/components/ui/KErrorState.vue'
import KEyebrow from '@/components/ui/KEyebrow.vue'
import KIcon from '@/components/ui/KIcon.vue'
import KMarkdown from '@/components/ui/KMarkdown.vue'
import KSkeleton from '@/components/ui/KSkeleton.vue'
import { useAsync } from '@/composables/useAsync'
import { catalogApi } from '@/services/catalog.api'
import { progressApi } from '@/services/progress.api'
import { announcePlanTicks } from '@/composables/usePlanTicks'
import { useToast } from '@/composables/useToast'
import { toApiError } from '@/services/http'

// The editor (CodeMirror) and runner load only on coding problems.
const CodeWorkspace = defineAsyncComponent(() => import('@/components/code/CodeWorkspace.vue'))
const SqlWorkspace = defineAsyncComponent(() => import('@/components/code/SqlWorkspace.vue'))

const route = useRoute()
const slug = computed(() => route.params.slug)

const detail = useAsync((s) => catalogApi.question(s))
const question = computed(() => detail.data.value)
const progress = ref(null)
const reveal = reactive({ approach: false, solution: false })

// MCQ result once graded: { selectedId, correctId, explanation, isCorrect }
const mcqResult = ref(null)
// Set when an action on this page completes the question (not when opening a completed one).
const justCompleted = ref(false)
const toast = useToast()

function celebrateIfCompleted(before, after) {
  if (before !== 'completed' && after?.status === 'completed') {
    justCompleted.value = true
    toast.success(`“${question.value.title}” completed.`)
  }
}

async function load(s) {
  reveal.approach = false
  reveal.solution = false
  mcqResult.value = null
  progress.value = null
  justCompleted.value = false
  const data = await detail.run(s)
  if (!data) return
  progress.value = data.progress
  if (data.question_type === 'mcq' && data.answer && data.progress?.selected_option_id) {
    mcqResult.value = {
      selectedId: data.progress.selected_option_id,
      correctId: data.answer.correct_option_id,
      explanation: data.explanation,
      isCorrect: data.progress.is_correct,
    }
  }
  document.title = `${data.title} · KAFKA`
  // Record the visit; failures here shouldn't disturb reading.
  progressApi
    .attempt(s)
    .then((p) => {
      if (slug.value === s) progress.value = p
    })
    .catch(() => {})
}
watch(slug, load, { immediate: true })

// --- actions ---------------------------------------------------------------------------
const busy = ref(false)
const actionError = ref(null)

async function act(fn) {
  busy.value = true
  actionError.value = null
  try {
    await fn()
  } catch (err) {
    actionError.value = err.apiError ?? toApiError(err)
  } finally {
    busy.value = false
  }
}

const submitAnswer = (optionId) =>
  act(async () => {
    const before = progress.value?.status
    const r = await progressApi.answer(slug.value, optionId)
    progress.value = r.progress
    celebrateIfCompleted(before, r.progress)
    announcePlanTicks(r.plan_ticks)
    mcqResult.value = { selectedId: optionId, correctId: r.correct_option_id, explanation: r.explanation, isCorrect: r.is_correct }
  })

const markComplete = () =>
  act(async () => {
    const before = progress.value?.status
    const updated = await progressApi.complete(slug.value)
    progress.value = updated
    celebrateIfCompleted(before, updated)
    announcePlanTicks(updated.plan_ticks)
  })

const resetProgress = () =>
  act(async () => {
    await progressApi.reset(slug.value)
    progress.value = null
    mcqResult.value = null
    justCompleted.value = false
  })

// Revisit: shown while due, and (once done) for the rest of the visit, with when it comes back.
// (Its own ref: the question data isn't deeply reactive, so updating it in place wouldn't redraw.)
const revisit = ref(null)
const revisitDone = ref(false)
watch(question, (q) => {
  revisit.value = q?.revisit ?? null
  revisitDone.value = false
})
const showRevisit = computed(() => Boolean(revisit.value && (revisit.value.due || revisitDone.value)))
function onRevisited(next) {
  revisit.value = next
  revisitDone.value = true
}

// An accepted submission completed the question (the workspace already showed the toast).
function onSolved(p) {
  progress.value = p
  justCompleted.value = true
}
const isCoding = computed(() => question.value?.question_type === 'coding' && Boolean(question.value.coding?.judge?.cases?.length))
// SQL questions with a judge get the LeetCode-style workspace (write, Run, Submit) instead of a text box.
const isSql = computed(() => question.value?.answer_format === 'sql' && Boolean(question.value.sql_judge))
const hasWorkspace = computed(() => isCoding.value || isSql.value)
// An accepted SQL Submit completes the question (once).
function onSqlSolved() {
  if (progress.value?.status !== 'completed') markComplete()
}

// From the answer feedback: open the model answer and bring it into view.
const modelAnswer = ref(null)
async function compareWithModel() {
  reveal.solution = true
  await nextTick()
  // After the panel's 300 ms opening transition, so the page is tall enough to scroll to it.
  setTimeout(() => modelAnswer.value?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 320)
}

// Already ordered by the API with my preferred language first.
const solutions = computed(() => question.value?.solutions ?? [])

// --- ASK KAFKA -------------------------------------------------------------------------
// Mirrors the server's rules (apps/assistant/context.py); the server re-checks.
const askOpen = ref(false)
const askCapabilities = computed(() => {
  if (!question.value) return { hint: false, explain: false, review: false }
  const answered = Boolean(progress.value?.answer_count)
  if (question.value.question_type === 'mcq') return { hint: !answered, explain: answered, review: answered }
  return { hint: true, explain: true, review: false }
})
watch(slug, () => (askOpen.value = false))
</script>

<template>
  <!-- pb-28 leaves room for the fixed mobile action bar -->
  <div class="k-container pt-10 pb-28 lg:py-14" :class="hasWorkspace ? 'lg:max-w-[100rem]' : ''">
    <KErrorState
      v-if="detail.error.value && detail.error.value.status !== 404"
      :message="detail.error.value.message"
      @retry="load(slug)"
    />
    <KEmptyState v-else-if="detail.error.value" title="Question not found">
      It may have been moved or unpublished.
      <RouterLink :to="{ name: 'prepare' }" class="underline underline-offset-4">Browse topics</RouterLink>.
    </KEmptyState>

    <div v-else-if="!question" class="grid grid-cols-1 gap-12 lg:grid-cols-12">
      <div class="lg:col-span-8"><KSkeleton :lines="10" height="1.25rem" /></div>
    </div>

    <template v-else>
      <!-- Breadcrumb -->
      <div class="flex flex-wrap items-center justify-between gap-x-6 gap-y-4">
      <nav class="k-eyebrow flex flex-wrap items-center gap-x-3 gap-y-2 text-muted" aria-label="Breadcrumb">
        <RouterLink :to="{ name: 'practice', params: { category: question.category.slug } }" class="hover:text-fg">
          {{ question.category.name }}
        </RouterLink>
        <span aria-hidden="true">·</span>
        <RouterLink
          v-if="question.question_type === 'coding' && question.patterns.length"
          :to="{ name: 'practice', params: { category: 'coding' }, query: { pattern: question.patterns[0].slug } }"
          class="hover:text-fg"
        >
          {{ question.patterns[0].name }}
        </RouterLink>
        <RouterLink
          v-else
          :to="{ name: 'practice', params: { category: question.category.slug }, query: { topic: question.topic.slug } }"
          class="hover:text-fg"
        >
          {{ question.topic.name }}
        </RouterLink>
      </nav>

      <!-- Position in the topic: "7 of 50" with previous/next -->
      <nav v-if="question.navigation.total" class="flex items-center gap-4" aria-label="Question navigation">
        <RouterLink
          v-if="question.navigation.previous"
          :to="{ name: 'question', params: { slug: question.navigation.previous } }"
          class="flex size-8 items-center justify-center border border-rule-soft text-muted transition-colors hover:border-accent hover:text-fg"
          aria-label="Previous question"
        >
          <KIcon name="arrow-left" :size="14" />
        </RouterLink>
        <span v-else class="size-8" aria-hidden="true" />
        <div class="flex flex-col items-center gap-1.5">
          <span class="font-mono text-xs">
            <span class="sr-only">Question </span>{{ question.navigation.position }}<span class="text-muted"> of {{ question.navigation.total }}</span>
          </span>
          <span class="block h-[2px] w-20 bg-rule-soft" aria-hidden="true">
            <span
              class="block h-full bg-accent transition-[width] duration-500"
              :style="{ width: `${(question.navigation.position / question.navigation.total) * 100}%` }"
            />
          </span>
        </div>
        <RouterLink
          v-if="question.navigation.next"
          :to="{ name: 'question', params: { slug: question.navigation.next } }"
          class="flex size-8 items-center justify-center border border-rule-soft text-muted transition-colors hover:border-accent hover:text-fg"
          aria-label="Next question"
        >
          <KIcon name="arrow-right" :size="14" />
        </RouterLink>
        <span v-else class="size-8" aria-hidden="true" />
      </nav>
      </div>

      <div class="mt-8 grid grid-cols-1 gap-14 lg:grid-cols-12" :class="hasWorkspace ? 'lg:gap-8' : 'lg:gap-12'">
        <article class="min-w-0" :class="[hasWorkspace ? 'lg:col-span-5' : 'lg:col-span-8', question.question_type === 'concept' ? 'k-reading' : '']">
          <h1
            class="k-display leading-[0.95] normal-case tracking-[-0.035em]"
            :class="hasWorkspace ? 'text-[clamp(2rem,3.4vw,3rem)]' : 'text-[clamp(2.25rem,5vw,3.75rem)]'"
          >
            {{ question.title }}
          </h1>

          <RevisitBanner
            v-if="showRevisit"
            :slug="question.slug"
            :kind="question.question_type"
            :revisit="revisit"
            :completed-at="progress?.completed_at"
            @updated="onRevisited"
          />

          <!-- Statement -->
          <section class="mt-10">
            <KMarkdown :source="question.statement" size="lg" />
          </section>

          <!-- ============================== CODING ============================== -->
          <template v-if="question.question_type === 'coding' && question.coding">
            <section v-if="question.coding.examples.length" class="mt-10">
              <KEyebrow as="h2" class="mb-5">Examples</KEyebrow>
              <ExampleList :examples="question.coding.examples" />
            </section>

            <section v-if="question.coding.constraints" class="mt-10">
              <KEyebrow as="h2" class="mb-4">Constraints</KEyebrow>
              <KMarkdown :source="question.coding.constraints" />
            </section>

            <div class="mt-14 flex flex-col gap-10">
              <RevealPanel
                v-model:open="reveal.approach"
                title="Approach"
                prompt="Give it a real try first. Open the approach when you're stuck — it explains the idea, not the code."
                action-label="Show approach"
              >
                <KMarkdown :source="question.coding.approach" />
              </RevealPanel>

              <RevealPanel
                v-model:open="reveal.solution"
                title="Solution"
                prompt="Full code and the reasoning behind it."
                action-label="Show solution"
              >
                <KCodeBlock v-if="solutions.length" :solutions="solutions" />
                <div class="mt-8">
                  <KEyebrow as="h3" tone="muted" class="mb-4">Why it works</KEyebrow>
                  <KMarkdown :source="question.explanation" />
                </div>
              </RevealPanel>
            </div>
          </template>

          <!-- =============================== MCQ =============================== -->
          <template v-else-if="question.question_type === 'mcq'">
            <section class="mt-10">
              <McqOptions
                :options="question.options"
                :result="mcqResult"
                :submitting="busy"
                @submit="submitAnswer"
              />
            </section>

            <Transition
              enter-active-class="transition duration-500 ease-[var(--ease-out-soft)]"
              enter-from-class="translate-y-3 opacity-0"
            >
            <section v-if="mcqResult" class="mt-10 border-t border-rule pt-8" aria-live="polite">
              <p class="k-display text-4xl normal-case tracking-[-0.03em]" :class="mcqResult.isCorrect ? 'text-accent-text' : 'text-danger'">
                {{ mcqResult.isCorrect ? 'Correct.' : 'Not quite.' }}
              </p>
              <div class="mt-6">
                <KEyebrow as="h2" tone="muted" class="mb-4">Explanation</KEyebrow>
                <KMarkdown :source="mcqResult.explanation" />
              </div>
              <div class="mt-10 flex flex-wrap items-center gap-x-10 gap-y-4">
                <button
                  v-if="!mcqResult.isCorrect"
                  type="button"
                  class="k-label inline-flex items-center gap-3 border-b border-current pb-2 text-accent-text"
                  @click="askOpen = true"
                >
                  Ask Kafka why →
                </button>
                <RouterLink
                  v-if="question.navigation.next"
                  :to="{ name: 'question', params: { slug: question.navigation.next } }"
                  class="k-label inline-flex items-center gap-3 border-b border-current pb-2 hover:text-accent-text"
                >
                  Next question →
                </RouterLink>
              </div>
            </section>
            </Transition>
          </template>

          <!-- ============================= CONCEPT ============================= -->
          <template v-else>
            <div class="mt-14 flex flex-col gap-12">
              <AnswerPractice v-if="!isSql" :key="question.slug" :slug="question.slug" :format="question.answer_format" @compare="compareWithModel" />
              <div ref="modelAnswer" class="scroll-mt-28">
              <RevealPanel
                v-model:open="reveal.solution"
                title="Model answer"
                prompt="Answer it yourself first, then compare it with the model answer."
                action-label="Reveal answer"
              >
                <KMarkdown :source="question.explanation" />
                <div v-if="solutions.length" class="mt-8">
                  <KEyebrow as="h3" tone="muted" class="mb-4">Query</KEyebrow>
                  <KCodeBlock :solutions="solutions" />
                </div>
              </RevealPanel>
              </div>
            </div>
          </template>
        </article>

        <!-- Coding and SQL: the workspace takes the right side; status and facts move under the problem. -->
        <div v-if="isSql" class="min-w-0 lg:col-span-7 lg:col-start-6 lg:row-span-2 lg:row-start-1">
          <div class="flex flex-col lg:sticky lg:top-28 lg:h-[calc(100vh-8.5rem)]">
            <SqlWorkspace :key="question.slug" :slug="question.slug" :judge="question.sql_judge" class="lg:flex-1" @solved="onSqlSolved" />
          </div>
        </div>
        <div v-else-if="isCoding" class="min-w-0 lg:col-span-7 lg:col-start-6 lg:row-span-2 lg:row-start-1">
          <div class="flex flex-col lg:sticky lg:top-28 lg:h-[calc(100vh-8.5rem)]">
            <CodeWorkspace
              :key="question.slug"
              :slug="question.slug"
              :judge="question.coding.judge"
              :next-slug="question.navigation.next"
              :fresh="Boolean(revisit?.due)"
              class="lg:flex-1"
              @solved="onSolved"
              @revisited="onRevisited"
            />
          </div>
        </div>

        <aside :class="hasWorkspace ? 'lg:col-span-5 lg:col-start-1' : 'lg:col-span-4'">
          <div :class="hasWorkspace ? '' : 'lg:sticky lg:top-28'">
            <QuestionAside
              :question="question"
              :progress="progress"
              :busy="busy"
              :error="actionError"
              :just-completed="justCompleted"
              @complete="markComplete"
              @reset="resetProgress"
              @ask="askOpen = true"
            />
          </div>
        </aside>
      </div>

      <!-- v-show (not v-if): its "Ask Kafka" button must survive so focus can return to it -->
      <QuestionMobileBar
        v-show="!askOpen"
        :question="question"
        :progress="progress"
        :busy="busy"
        @complete="markComplete"
        @ask="askOpen = true"
      />
      <AssistantDrawer v-model:open="askOpen" :question="question" :capabilities="askCapabilities" />
    </template>
  </div>
</template>
