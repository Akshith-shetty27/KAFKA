<script setup>
/**
 * The coding workspace beside a problem: pick a language, write code, Run it
 * on the examples, Submit it against every test. Code runs in the browser
 * (src/runner) — Python through Pyodide, JavaScript natively — inside Web
 * Workers with a time limit. A Submit is stored; an accepted one completes
 * the question (and lights up today's square on the heatmap).
 *
 * Drafts are kept per question and language in this browser (localStorage),
 * so switching language or leaving the page never loses code.
 */
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import CodeEditor from '@/components/code/CodeEditor.vue'
import SolutionReview from '@/components/code/SolutionReview.vue'
import SolvedCelebration from '@/components/code/SolvedCelebration.vue'
import KIcon from '@/components/ui/KIcon.vue'
import { confirmDialog } from '@/composables/useConfirm'
import { announcePlanTicks } from '@/composables/usePlanTicks'
import { useToast } from '@/composables/useToast'
import { LANGUAGES, runCode, runnerState, timeLimitSeconds, warm } from '@/runner'
import { toApiError } from '@/services/http'
import { progressApi } from '@/services/progress.api'
import { timeAgo } from '@/utils/format'

const props = defineProps({
  slug: { type: String, required: true },
  judge: { type: Object, required: true },
  /** The next problem in this topic, for the celebration's "Next problem" button. */
  nextSlug: { type: String, default: null },
  /** Inside a mock interview: Submit hands the solution to the interview (no celebration). */
  interview: { type: Boolean, default: false },
  /** A revisit: start from the starter code, not the saved draft (solve it again from memory). */
  fresh: { type: Boolean, default: false },
  /** Practise with AI: "Run all tests" checks every test in the browser; nothing is saved to the server. */
  local: { type: Boolean, default: false },
})
const emit = defineEmits(['solved', 'submitted', 'skip', 'revisited'])

async function skipProblem() {
  const ok = await confirmDialog({
    title: 'Skip this problem?',
    message: 'Okay, we are trying to skip this problem. It counts as unanswered. Do you wish to move on to the next question?',
    confirmLabel: 'Move on',
    cancelLabel: 'Keep solving',
  })
  if (ok) emit('skip')
}
const toast = useToast()
const router = useRouter()

// --- language + drafts -------------------------------------------------------------------
const LANG_KEY = 'kafka:code-language'
const draftKey = (lang) => `kafka:code:${props.slug}:${lang}`
function read(key) {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}
function write(key, value) {
  try {
    if (value === null) localStorage.removeItem(key)
    else localStorage.setItem(key, value)
  } catch {
    /* private mode / storage full: drafts just don't persist */
  }
}

const language = ref(LANGUAGES.some((l) => l.value === read(LANG_KEY)) ? read(LANG_KEY) : 'python')
const starter = (lang) => props.judge.starter?.[lang] ?? ''
const code = ref((props.fresh ? null : read(draftKey(language.value))) ?? starter(language.value))

watch(language, (lang, previous) => {
  write(draftKey(previous), code.value === starter(previous) ? null : code.value)
  write(LANG_KEY, lang)
  code.value = read(draftKey(lang)) ?? starter(lang)
  warm(lang)
})
let saveTimer = null
watch(code, (value) => {
  clearTimeout(saveTimer)
  saveTimer = setTimeout(() => write(draftKey(language.value), value === starter(language.value) ? null : value), 400)
})

async function resetCode() {
  if (code.value !== starter(language.value)) {
    const ok = await confirmDialog({
      title: 'Reset your code?',
      message: 'Your code for this problem will be replaced with the starter code.',
      confirmLabel: 'Reset',
      tone: 'danger',
    })
    if (!ok) return
  }
  code.value = starter(language.value)
  write(draftKey(language.value), null)
}

onMounted(() => warm(language.value))
const loadingRunner = computed(() => runnerState.value[language.value] === 'loading')

// --- running -----------------------------------------------------------------------------
const tab = ref('tests') // tests | result | submissions
const running = ref(null) // 'run' | 'submit' | null
const report = ref(null) // { mode, verdict, passed, total, ms, results?, error?, stdout? }
const activeCase = ref(0)
const visibleCases = computed(() => props.judge.cases.slice(0, props.judge.visible))

const VERDICT = {
  accepted: { label: 'Accepted', tone: 'text-accent-text' },
  passed: { label: 'Examples passed', tone: 'text-accent-text' },
  wrong_answer: { label: 'Wrong answer', tone: 'text-danger' },
  runtime_error: { label: 'Runtime error', tone: 'text-danger' },
  compile_error: { label: 'Error', tone: 'text-danger' },
  time_limit: { label: 'Time limit exceeded', tone: 'text-warning' },
}

function judgeReport(raw, mode, total) {
  if (raw.timeout) return { mode, verdict: 'time_limit', passed: 0, total, results: [] }
  if (raw.error) return { mode, verdict: 'compile_error', passed: 0, total, error: raw.error, stdout: raw.stdout, results: [] }
  const results = raw.results
  const passed = results.filter((r) => r.passed).length
  const ms = results.reduce((sum, r) => sum + (r.ms || 0), 0)
  let verdict = 'wrong_answer'
  if (results.some((r) => r.error)) verdict = 'runtime_error'
  else if (passed === total) verdict = mode === 'submit' ? 'accepted' : 'passed'
  return { mode, verdict, passed, total, ms, results }
}

// Judging feels considered rather than instant: results never arrive faster than this
// (ms, randomised within the range). The code itself runs as soon as it's sent; only the reveal waits.
const MIN_WAIT = { run: [850, 1250], submit: [1700, 2400] }
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms))
const phase = ref('') // what the judge is doing, shown while running
let phaseTimers = []

function startPhases(mode, total, wait) {
  const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`
  const steps =
    mode === 'submit'
      ? [[0, 'Queued'], [0.18, 'Compiling'], [0.38, `Judging ${plural(total, 'test')}`], [0.85, 'Checking results']]
      : [[0, 'Compiling'], [0.35, `Running ${plural(total, 'example')}`]]
  phaseTimers.forEach(clearTimeout)
  phaseTimers = steps.map(([at, text]) => setTimeout(() => (phase.value = text), at * wait))
}

async function execute(mode) {
  if (running.value) return
  running.value = mode
  tab.value = 'result'
  report.value = null
  const indexes = mode === 'run' ? visibleCases.value.map((_, i) => i) : null
  const total = mode === 'run' ? visibleCases.value.length : props.judge.cases.length
  const [lo, hi] = MIN_WAIT[mode]
  const wait = lo + Math.random() * (hi - lo)
  startPhases(mode, total, wait)
  try {
    const [raw] = await Promise.all([
      runCode({ language: language.value, code: code.value, spec: props.judge, indexes }),
      pause(wait),
    ])
    const result = judgeReport(raw, mode, total)
    // Show the first failing case (on Submit that may be a hidden one — that's how you learn from it).
    const failing = result.results.findIndex((r) => !r.passed)
    activeCase.value = failing >= 0 ? failing : 0
    report.value = result
    if (mode === 'submit' && props.local) {
      emit('submitted', { language: language.value, code: code.value, verdict: result.verdict, passed: result.passed, total: result.total })
    } else if (mode === 'submit') {
      await store(result)
      if (props.interview) {
        emit('submitted', {
          language: language.value,
          code: code.value,
          result: result.verdict === 'compile_error' ? 'runtime_error' : result.verdict,
          passed: result.passed,
          total: result.total,
        })
      }
    }
  } finally {
    phaseTimers.forEach(clearTimeout)
    phase.value = ''
    running.value = null
  }
}

async function store(result) {
  const stored = result.verdict === 'compile_error' ? 'runtime_error' : result.verdict
  try {
    const outcome = await progressApi.submit(props.slug, {
      language: language.value,
      code: code.value,
      result: stored,
      passed: result.passed,
      total: result.total,
      runtime_ms: result.ms ? Math.round(result.ms * 100) / 100 : null,
    })
    submissions.value = submissions.value ? [outcome.submission, ...submissions.value].slice(0, 20) : null
    if (outcome.submission.result === 'accepted' && !props.interview) {
      lastAccepted.value = outcome.submission
      autoReview.value = false
    }
    if (outcome.first_solve) emit('solved', outcome.progress)
    announcePlanTicks(outcome.plan_ticks)
    if (outcome.revisited) emit('revisited', outcome.revisit) // only an actual revisit, not a first solve
    if (result.verdict === 'accepted' && !props.interview) await celebrate(result, outcome.first_solve)
  } catch (err) {
    // Show the specific reason (a field message) rather than the generic "correct the highlighted fields".
    const apiError = err.apiError ?? toApiError(err)
    const reason = Object.values(apiError.fields ?? {}).flat()[0] ?? apiError.message
    toast.error(`Your result couldn't be saved: ${reason}`)
  }
}

// --- after Accepted: the interviewer's review (SolutionReview) ---------------------------------
const lastAccepted = ref(null) // the latest accepted submission in this session
const reviewingPast = ref(null) // an accepted submission opened from the Submissions tab
const autoReview = ref(false)
const reviewPanel = ref(null)
function reviewFromCelebration() {
  celebrating.value = false
  tab.value = 'result'
  autoReview.value = true
  reviewPanel.value?.startReview()
}

// --- celebration (every accepted Submit) ------------------------------------------------------
const celebrating = ref(false)
const celebration = ref({ result: null, attempts: [] })

async function celebrate(result, firstSolve) {
  let history = submissions.value
  if (!history) {
    try {
      history = await progressApi.submissions(props.slug)
      submissions.value = history
    } catch {
      history = []
    }
  }
  celebration.value = {
    result: { passed: result.passed, total: result.total, language: language.value, ms: result.ms, firstSolve },
    attempts: [...history].reverse(), // oldest → newest
  }
  celebrating.value = true
}

function goNext() {
  if (props.nextSlug) router.push({ name: 'question', params: { slug: props.nextSlug } })
}

// --- display helpers -------------------------------------------------------------------
function show(value) {
  const text = JSON.stringify(value)
  return text === undefined ? 'undefined' : text
}
function inputs(args) {
  if (args.calls) {
    // Method names as the chosen language spells them (get_min / getMin).
    const name = (n, i) => (i === 0 || language.value === 'python' ? n : n.replace(/_([a-z0-9])/g, (_, ch) => ch.toUpperCase()))
    return [{ name: 'calls', value: args.calls.map((c, i) => `${name(c[0], i)}(${c.slice(1).map(show).join(', ')})`).join(', ') }]
  }
  return Object.entries(args).map(([name, value]) => ({
    name,
    value: value && typeof value === 'object' && 'values' in value && 'pos' in value
      ? `${show(value.values)}, cycle back to index ${value.pos}`
      : show(value),
  }))
}
const tabs = computed(() => [
  { id: 'tests', label: 'Testcases' },
  { id: 'result', label: 'Result' },
  ...(props.local ? [] : [{ id: 'submissions', label: 'Submissions' }]),
])
const shownCase = computed(() => report.value?.results?.[activeCase.value] ?? null)
const caseArgs = (index) => props.judge.cases[index]?.args ?? {}
const isHidden = (index) => index >= props.judge.visible

// --- submission history -----------------------------------------------------------------
const submissions = ref(null)
const loadingSubs = ref(false)
async function openSubmissions() {
  tab.value = 'submissions'
  if (submissions.value || loadingSubs.value) return
  loadingSubs.value = true
  try {
    submissions.value = await progressApi.submissions(props.slug)
  } catch {
    submissions.value = []
  } finally {
    loadingSubs.value = false
  }
}
async function loadSubmission(sub) {
  if (code.value !== sub.code) {
    const ok = await confirmDialog({
      title: 'Load this submission?',
      message: 'The code in the editor will be replaced with the code from this submission.',
      confirmLabel: 'Load it',
    })
    if (!ok) return
  }
  language.value = sub.language
  // the language watcher loads that language's draft; put the submission in after it
  setTimeout(() => (code.value = sub.code))
}
</script>

<template>
  <section class="flex min-h-0 flex-col border border-rule-soft bg-surface" aria-label="Code workspace">
    <!-- toolbar: language and reset on the left, Run and Submit on the right (like LeetCode's header) -->
    <div class="flex flex-wrap items-center gap-x-3 gap-y-2 border-b border-rule-soft px-3 py-2">
      <label class="sr-only" for="code-language">Language</label>
      <select
        id="code-language"
        v-model="language"
        class="k-label border border-rule-soft bg-canvas px-2.5 py-1.5 text-[11px] focus:border-accent focus:outline-none"
        :disabled="Boolean(running)"
      >
        <option v-for="l in LANGUAGES" :key="l.value" :value="l.value">{{ l.label }}</option>
      </select>
      <button
        type="button"
        class="k-label inline-flex items-center gap-1.5 text-[11px] text-muted hover:text-fg"
        @click="resetCode"
      >
        <KIcon name="refresh" :size="12" /> Reset
      </button>
      <div class="ml-auto flex items-center gap-2">
        <button
          v-if="interview"
          type="button"
          class="k-label inline-flex min-h-9 items-center gap-2 border border-rule-soft px-3 text-[11px] transition-colors hover:border-fg disabled:opacity-50"
          :disabled="Boolean(running)"
          title="Move on to the next question without solving this one"
          @click="skipProblem"
        >
          Skip problem <KIcon name="arrow-right" :size="12" />
        </button>
        <button
          type="button"
          class="k-label inline-flex min-h-9 items-center gap-2 border border-rule px-4 text-[11px] transition-colors hover:border-fg disabled:opacity-50"
          :disabled="Boolean(running)"
          title="Run the examples (Ctrl/⌘ + Enter)"
          @click="execute('run')"
        >
          <span v-if="running === 'run'" class="size-3 animate-spin rounded-full border-2 border-current border-r-transparent" aria-hidden="true" />
          <KIcon v-else name="arrow-right" :size="12" />
          Run
        </button>
        <button
          type="button"
          class="k-label inline-flex min-h-9 items-center gap-2 bg-accent px-4 text-[11px] text-on-accent transition-[filter] hover:brightness-95 disabled:opacity-50"
          :disabled="Boolean(running)"
          :title="local ? 'Check every test (Ctrl/⌘ + Shift + Enter)' : 'Check every test and save your result (Ctrl/⌘ + Shift + Enter)'"
          @click="execute('submit')"
        >
          <span v-if="running === 'submit'" class="size-3 animate-spin rounded-full border-2 border-current border-r-transparent" aria-hidden="true" />
          <KIcon v-else name="arrow-up-right" :size="12" />
          {{ interview ? 'Submit solution' : local ? 'Run all tests' : 'Submit' }}
        </button>
      </div>
    </div>

    <!-- editor -->
    <div class="h-[22rem] min-h-0 lg:h-auto lg:flex-[3_1_0%]">
      <CodeEditor
        v-model="code"
        :language="language"
        :label="`Your ${language === 'python' ? 'Python' : 'JavaScript'} solution`"
        @run="execute('run')"
        @submit="execute('submit')"
      />
    </div>

    <!-- result tabs -->
    <div class="flex flex-wrap items-center gap-3 border-t border-rule-soft px-3 py-2">
      <div class="flex gap-1" role="tablist" aria-label="Results">
        <button
          v-for="t in tabs"
          :key="t.id"
          type="button"
          role="tab"
          :aria-selected="tab === t.id"
          class="k-label border-b-2 px-2 py-1 text-[10px] transition-colors"
          :class="tab === t.id ? 'border-accent text-fg' : 'border-transparent text-muted hover:text-fg'"
          @click="t.id === 'submissions' ? openSubmissions() : (tab = t.id)"
        >
          {{ t.label }}
        </button>
      </div>
      <span class="ml-auto hidden font-mono text-[10px] text-muted md:inline">Ctrl/⌘ + Enter to run · Esc then Tab to leave the editor</span>
    </div>

    <!-- panel -->
    <div class="max-h-[24rem] min-h-40 overflow-auto border-t border-rule-soft p-4 lg:max-h-none lg:flex-[2_1_0%]" aria-live="polite">
      <!-- Testcases: the examples -->
      <div v-if="tab === 'tests'" class="flex flex-col gap-4">
        <p class="text-xs text-muted">
          Run checks {{ visibleCases.length === 1 ? 'this example' : `these ${visibleCases.length} examples` }}.
          <template v-if="local">Run all tests checks {{ judge.cases.length === 1 ? 'it' : `all ${judge.cases.length} tests` }}.</template>
          <template v-else>Submit checks {{ judge.cases.length === 1 ? 'it' : `all ${judge.cases.length} tests` }} and saves your result.</template>
        </p>
        <div v-for="(c, i) in visibleCases" :key="i" class="flex flex-col gap-1.5">
          <p class="k-eyebrow text-[10px] text-muted">Case {{ i + 1 }}</p>
          <p v-for="arg in inputs(c.args)" :key="arg.name" class="bg-canvas px-3 py-2 font-mono text-xs break-all">
            <span class="text-muted">{{ arg.name }} = </span>{{ arg.value }}
          </p>
        </div>
      </div>

      <!-- Result -->
      <div v-else-if="tab === 'result'">
        <div v-if="running" class="flex flex-col gap-4 py-2" role="status">
          <p class="flex items-center gap-3 text-sm">
            <span class="size-3.5 animate-spin rounded-full border-2 border-accent border-r-transparent" aria-hidden="true" />
            <template v-if="loadingRunner">Loading Python in your browser — first time only, a few seconds…</template>
            <template v-else>
              <span class="k-display text-xl normal-case tracking-[-0.02em]">{{ running === 'submit' ? 'Judging' : 'Running' }}</span>
              <span class="font-mono text-xs text-muted">{{ phase }}…</span>
            </template>
          </p>
          <span class="k-judge-bar relative block h-[2px] w-full overflow-hidden bg-rule-soft" aria-hidden="true" />
        </div>
        <p v-else-if="!report" class="text-sm text-muted">Run your code to see results here.</p>
        <div v-else class="k-result-in">
          <div class="flex flex-wrap items-baseline gap-x-4 gap-y-1">
            <p class="k-display text-2xl normal-case tracking-[-0.02em]" :class="VERDICT[report.verdict].tone">
              {{ VERDICT[report.verdict].label }}
            </p>
            <p v-if="report.results.length" class="font-mono text-xs text-muted">
              {{ report.passed }} / {{ report.total }} {{ report.mode === 'run' ? 'examples' : 'tests' }} passed
              <template v-if="report.ms"> · {{ report.ms < 1 ? '<1' : Math.round(report.ms) }} ms</template>
            </p>
          </div>
          <SolutionReview
            v-if="report.mode === 'submit' && report.verdict === 'accepted' && lastAccepted && !interview"
            ref="reviewPanel"
            :key="lastAccepted.id"
            :slug="slug"
            :submission="lastAccepted"
            :auto-start="autoReview"
          />
          <p v-if="report.verdict === 'time_limit'" class="mt-3 text-sm text-muted">
            Your code ran longer than {{ timeLimitSeconds(language) }} seconds — usually an infinite loop, or an approach that's too slow.
          </p>
          <pre v-if="report.error" class="mt-3 bg-danger/10 px-3 py-2 font-mono text-xs whitespace-pre-wrap text-danger">{{ report.error }}</pre>
          <pre v-if="report.stdout" class="mt-3 bg-canvas px-3 py-2 font-mono text-xs whitespace-pre-wrap">{{ report.stdout }}</pre>

          <template v-if="report.results.length">
            <div class="mt-4 flex flex-wrap gap-1.5" role="tablist" aria-label="Test cases">
              <button
                v-for="(r, i) in report.results"
                v-show="report.mode === 'run' || !r.passed || i === activeCase || report.results.length <= 12"
                :key="r.index"
                type="button"
                role="tab"
                :aria-selected="activeCase === i"
                class="k-chip-in inline-flex items-center gap-1.5 border px-2 py-1 font-mono text-[11px]"
                :style="{ animationDelay: `${Math.min(i, 15) * 45}ms` }"
                :class="activeCase === i ? 'border-fg' : 'border-rule-soft text-muted hover:border-muted'"
                @click="activeCase = i"
              >
                <span :class="r.passed ? 'text-accent-text' : 'text-danger'" aria-hidden="true">{{ r.passed ? '✓' : '×' }}</span>
                {{ isHidden(r.index) ? `Test ${r.index + 1}` : `Case ${r.index + 1}` }}
                <span class="sr-only">{{ r.passed ? 'passed' : 'failed' }}</span>
              </button>
            </div>

            <div v-if="shownCase" class="mt-4 flex flex-col gap-3 text-xs">
              <p v-if="isHidden(shownCase.index)" class="text-muted">A hidden test — shown because it's the first one your code got wrong.</p>
              <div>
                <p class="k-eyebrow text-[10px] text-muted">Input</p>
                <p v-for="arg in inputs(caseArgs(shownCase.index))" :key="arg.name" class="mt-1.5 bg-canvas px-3 py-2 font-mono break-all">
                  <span class="text-muted">{{ arg.name }} = </span>{{ arg.value }}
                </p>
              </div>
              <div v-if="shownCase.error">
                <p class="k-eyebrow text-[10px] text-danger">Error</p>
                <pre class="mt-1.5 bg-danger/10 px-3 py-2 font-mono whitespace-pre-wrap text-danger">{{ shownCase.error }}</pre>
              </div>
              <div v-else class="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div>
                  <p class="k-eyebrow text-[10px] text-muted">Your output</p>
                  <p class="mt-1.5 bg-canvas px-3 py-2 font-mono break-all" :class="shownCase.passed ? '' : 'text-danger'">{{ show(shownCase.got) }}</p>
                </div>
                <div>
                  <p class="k-eyebrow text-[10px] text-muted">Expected</p>
                  <p class="mt-1.5 bg-canvas px-3 py-2 font-mono break-all">{{ show(shownCase.expected) }}</p>
                </div>
              </div>
              <div v-if="shownCase.stdout">
                <p class="k-eyebrow text-[10px] text-muted">Printed</p>
                <pre class="mt-1.5 bg-canvas px-3 py-2 font-mono whitespace-pre-wrap">{{ shownCase.stdout }}</pre>
              </div>
            </div>
          </template>
        </div>
      </div>

      <!-- Submissions -->
      <div v-else>
        <p v-if="loadingSubs" class="text-sm text-muted">Loading your submissions…</p>
        <p v-else-if="!submissions?.length" class="text-sm text-muted">No submissions yet. Submit runs every test and saves the result here.</p>
        <ul v-else class="flex flex-col divide-y divide-rule-soft">
          <li v-for="s in submissions" :key="s.id" class="flex flex-wrap items-center gap-x-4 gap-y-1 py-2.5 text-sm">
            <span class="font-medium" :class="VERDICT[s.result]?.tone">{{ VERDICT[s.result]?.label ?? s.result }}</span>
            <span class="font-mono text-xs text-muted">{{ s.passed }}/{{ s.total }} · {{ s.language === 'python' ? 'Python' : 'JavaScript' }}</span>
            <span class="text-xs text-muted">{{ timeAgo(s.created_at) }}</span>
            <span class="ml-auto flex items-center gap-4">
              <button
                v-if="s.result === 'accepted' && !interview"
                type="button"
                class="k-label text-[10px] text-muted hover:text-accent-text"
                :aria-expanded="reviewingPast?.id === s.id"
                @click="reviewingPast = reviewingPast?.id === s.id ? null : s"
              >
                {{ s.review ? 'View review' : 'Review' }}
              </button>
              <button type="button" class="k-label text-[10px] text-muted hover:text-accent-text" @click="loadSubmission(s)">Load code</button>
            </span>
          </li>
        </ul>
        <SolutionReview
          v-if="reviewingPast"
          :key="`past-${reviewingPast.id}`"
          :slug="slug"
          :submission="reviewingPast"
          :auto-start="Boolean(reviewingPast.review)"
        />
      </div>
    </div>

    <SolvedCelebration
      v-model:open="celebrating"
      :result="celebration.result"
      :attempts="celebration.attempts"
      :next-slug="nextSlug"
      @next="goNext"
      @review="reviewFromCelebration"
    />
  </section>
</template>

<style scoped>
/* The judging bar: a short highlight sweeping across while the code is judged. */
.k-judge-bar::after {
  content: '';
  position: absolute;
  inset: 0 auto 0 0;
  width: 35%;
  background: var(--k-accent);
  animation: k-judge 1.1s var(--ease-out-soft) infinite;
}
@keyframes k-judge {
  from { transform: translateX(-100%); }
  to { transform: translateX(300%); }
}

/* Results arrive, then the per-case chips follow one after another. */
.k-result-in {
  animation: k-rise 0.35s var(--ease-out-soft) both;
}
.k-chip-in {
  animation: k-rise 0.3s var(--ease-out-soft) both;
}
@keyframes k-rise {
  from { opacity: 0; transform: translateY(6px); }
}
</style>
