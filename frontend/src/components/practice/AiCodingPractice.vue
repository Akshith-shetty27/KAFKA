<script setup>
/**
 * A coding problem written by the AI, solved in the same workspace as the bank.
 *
 * The AI supplies the problem, the test inputs and a reference solution, but
 * not trusted outputs: before the student starts, the reference solution runs
 * here in the browser's sandbox (the Pyodide worker — never on the server) to
 * compute every test's expected output. So the examples shown always agree
 * with what "Run all tests" checks. An example's one-line explanation is only
 * shown when it agrees with the computed output.
 *
 * After running the tests, the student can ask for an AI review of the code.
 */
import { computed, onMounted, ref } from 'vue'

import CodeWorkspace from '@/components/code/CodeWorkspace.vue'
import RevealPanel from '@/components/question/RevealPanel.vue'
import KButton from '@/components/ui/KButton.vue'
import KCodeBlock from '@/components/ui/KCodeBlock.vue'
import KEyebrow from '@/components/ui/KEyebrow.vue'
import KIcon from '@/components/ui/KIcon.vue'
import KMarkdown from '@/components/ui/KMarkdown.vue'
import { useToast } from '@/composables/useToast'
import { runCode } from '@/runner'
import { toApiError } from '@/services/http'
import { practiceApi } from '@/services/practice.api'

const props = defineProps({
  question: { type: Object, required: true },
})
const emit = defineEmits(['attempted'])
const toast = useToast()

// --- expected outputs, computed from the reference solution ------------------------------------
const status = ref('checking') // checking | ready | failed
const judge = ref(null)

onMounted(prepare)

async function prepare() {
  status.value = 'checking'
  const spec = props.question.judge
  const raw = await runCode({ language: 'python', code: props.question.solution?.python ?? '', spec })
  if (raw.error || raw.timeout || !raw.results) {
    status.value = 'failed'
    return
  }
  const cases = []
  let visible = 0
  raw.results.forEach((r, i) => {
    if (r.error) return // the reference couldn't handle this input: leave the test out
    cases.push({ args: spec.cases[r.index ?? i].args, expected: r.got })
    if ((r.index ?? i) < spec.visible) visible += 1
  })
  if (!visible) {
    status.value = 'failed'
    return
  }
  judge.value = { ...spec, cases, visible }
  status.value = 'ready'
}

const show = (value) => JSON.stringify(value) ?? 'undefined'
const examples = computed(() =>
  (judge.value?.cases ?? []).slice(0, judge.value?.visible ?? 0).map((c, i) => {
    const claim = props.question.examples[i]
    return {
      inputs: Object.entries(c.args).map(([name, value]) => `${name} = ${show(value)}`).join(', '),
      output: show(c.expected),
      // The AI's own one-liner, only when its claimed output matches the computed one.
      explanation: claim && show(claim.claimed) === show(c.expected) ? claim.explanation : '',
    }
  }),
)

// --- after running the tests: the AI review ---------------------------------------------------
const lastRun = ref(null) // { language, code, verdict, passed, total }
const review = ref(props.question.review ?? null)
const reviewing = ref(false)
function onSubmitted(result) {
  lastRun.value = result
  emit('attempted', result.verdict === 'accepted')
}
async function askReview() {
  if (!lastRun.value || reviewing.value) return
  reviewing.value = true
  try {
    review.value = await practiceApi.review(props.question.id, { code: lastRun.value.code, language: lastRun.value.language })
  } catch (err) {
    const apiError = err.apiError ?? toApiError(err)
    toast.error(`Couldn't review your code: ${Object.values(apiError.fields ?? {}).flat()[0] ?? apiError.message}`)
  } finally {
    reviewing.value = false
  }
}

const VERDICT = {
  looks_correct: { label: 'Looks correct', tone: 'text-accent-text border-accent' },
  has_bugs: { label: 'Has bugs', tone: 'text-danger border-danger' },
  incomplete: { label: 'Incomplete', tone: 'text-warning border-warning' },
}
const APPROACH = { optimal: 'Optimal approach', could_improve: 'Could be faster', brute_force: 'Brute force' }
const reviewLists = computed(() =>
  review.value
    ? [
        { key: 'bugs', title: 'Bugs', items: review.value.bugs, mark: '×', tone: 'text-danger' },
        { key: 'strengths', title: "What's good", items: review.value.strengths, mark: '✓', tone: 'text-accent-text' },
        { key: 'suggestions', title: 'To improve', items: review.value.suggestions, mark: '+', tone: 'text-warning' },
      ].filter((l) => l.items?.length)
    : [],
)

const reveal = ref({ hints: false, approach: false })
const solutions = computed(() => [{ language: 'python', code: props.question.solution?.python ?? '' }])
</script>

<template>
  <div class="grid grid-cols-1 gap-10 lg:grid-cols-12">
    <!-- the problem -->
    <article class="min-w-0 lg:col-span-5">
      <KMarkdown :source="question.statement" />

      <section class="mt-10" aria-label="Examples">
        <KEyebrow as="h2" tone="muted">Examples</KEyebrow>
        <p v-if="status === 'checking'" class="mt-4 flex items-center gap-3 text-sm text-muted" aria-live="polite">
          <span class="size-3 animate-spin rounded-full border-2 border-current border-r-transparent" aria-hidden="true" />
          Working out the expected outputs…
        </p>
        <p v-else-if="status === 'failed'" class="mt-4 text-sm text-warning" role="alert">
          KAFKA couldn't compute this problem's test outputs, so it can't be checked here. Try a new question.
        </p>
        <ol v-else class="mt-4 flex flex-col gap-4">
          <li v-for="(e, i) in examples" :key="i" class="border border-rule-soft bg-surface p-4 font-mono text-xs leading-relaxed">
            <p><span class="text-muted">Input:</span> {{ e.inputs }}</p>
            <p class="mt-1"><span class="text-muted">Output:</span> {{ e.output }}</p>
            <p v-if="e.explanation" class="mt-2 font-sans text-sm text-muted">{{ e.explanation }}</p>
          </li>
        </ol>
      </section>

      <section v-if="question.constraints?.length" class="mt-8">
        <KEyebrow as="h2" tone="muted">Constraints</KEyebrow>
        <ul class="mt-3 flex flex-col gap-1.5 text-sm">
          <li v-for="(c, i) in question.constraints" :key="i" class="flex gap-2"><span class="text-accent-text" aria-hidden="true">·</span><KMarkdown :source="c" class="min-w-0" /></li>
        </ul>
      </section>

      <div class="mt-10 flex flex-col gap-8">
        <RevealPanel v-if="question.hints?.length" v-model:open="reveal.hints" title="Hints" prompt="Stuck? Open one hint at a time." action-label="Show hints">
          <ol class="flex flex-col gap-3 text-sm leading-relaxed">
            <li v-for="(h, i) in question.hints" :key="i" class="flex gap-3"><span class="font-mono text-accent-text">{{ i + 1 }}</span><KMarkdown :source="h" class="min-w-0" /></li>
          </ol>
        </RevealPanel>
        <RevealPanel v-model:open="reveal.approach" title="Approach and solution" prompt="Try it yourself first." action-label="Show approach">
          <KMarkdown :source="question.model_answer" />
          <p class="mt-4 font-mono text-xs text-muted">Time {{ question.time_complexity }} · Space {{ question.space_complexity }}</p>
          <KCodeBlock class="mt-5" :solutions="solutions" />
        </RevealPanel>
      </div>
    </article>

    <!-- the workspace and the review -->
    <div class="min-w-0 lg:col-span-7">
      <div v-if="status === 'ready'" class="flex h-[44rem] flex-col">
        <CodeWorkspace :slug="`practice-${question.id}`" :judge="judge" local class="flex-1" @submitted="onSubmitted" />
      </div>
      <div v-else class="flex h-64 items-center justify-center border border-rule-soft bg-surface text-sm text-muted">
        {{ status === 'checking' ? 'Preparing the tests…' : 'Tests unavailable for this problem.' }}
      </div>
      <p class="mt-3 text-xs text-muted">
        Written by KAFKA's AI. The tests' expected outputs come from running its reference solution in your browser.
        Nothing here is saved to your progress.
      </p>

      <section class="mt-8 border-t border-rule pt-6" aria-label="AI review">
        <div class="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 class="k-eyebrow">AI review</h2>
            <p class="mt-2 text-sm text-muted">
              <template v-if="!lastRun">Run all tests first, then ask for a review of your code.</template>
              <template v-else>Passed {{ lastRun.passed }} of {{ lastRun.total }} tests. Get an interviewer's read on your code.</template>
            </p>
          </div>
          <KButton :loading="reviewing" :disabled="!lastRun" icon="sparkle" @click="askReview">Review my code</KButton>
        </div>

        <div v-if="review" class="mt-6 border border-rule-soft bg-surface p-5 sm:p-6" aria-live="polite">
          <div class="flex flex-wrap items-center gap-2">
            <span class="k-label border px-2.5 py-1 text-[10px]" :class="VERDICT[review.verdict]?.tone">{{ VERDICT[review.verdict]?.label }}</span>
            <span class="max-w-full truncate border border-rule-soft px-2.5 py-1 font-mono text-[11px]">Time {{ review.time_complexity }}</span>
            <span class="max-w-full truncate border border-rule-soft px-2.5 py-1 font-mono text-[11px]">Space {{ review.space_complexity }}</span>
            <span class="border border-rule-soft px-2.5 py-1 text-[11px] text-muted">{{ APPROACH[review.approach] }}</span>
          </div>
          <p class="mt-4 leading-relaxed">{{ review.summary }}</p>
          <p v-if="review.better_approach" class="mt-4 border-l-2 border-warning pl-4 text-sm leading-relaxed">
            <span class="k-eyebrow block text-[11px]">A better approach</span>{{ review.better_approach }}
          </p>
          <div v-if="reviewLists.length" class="mt-6 grid grid-cols-1 gap-6 md:grid-cols-2">
            <div v-for="list in reviewLists" :key="list.key">
              <h3 class="k-eyebrow text-[11px] text-muted">{{ list.title }}</h3>
              <ul class="mt-3 flex flex-col gap-2 text-sm leading-relaxed">
                <li v-for="(item, i) in list.items" :key="i" class="flex gap-2.5">
                  <span class="font-mono" :class="list.tone" aria-hidden="true">{{ list.mark }}</span><span class="min-w-0">{{ item }}</span>
                </li>
              </ul>
            </div>
          </div>
          <p v-if="review.interview_tip" class="mt-6 flex gap-2 text-sm"><KIcon name="check" :size="14" class="mt-1 shrink-0 text-accent-text" />{{ review.interview_tip }}</p>
          <p class="mt-5 text-xs text-muted">The review reads your code; it doesn't run it.</p>
        </div>
      </section>
    </div>
  </div>
</template>
