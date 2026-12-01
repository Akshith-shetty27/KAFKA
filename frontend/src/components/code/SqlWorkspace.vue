<script setup>
/**
 * The SQL workspace beside a SQL question — LeetCode-style: write the query, Run it on
 * the example tables, Submit it against every dataset (the hidden ones too). Queries run
 * in the browser on SQLite (src/runner/sql.js); the expected results were computed from
 * our reference query when the content was loaded. An accepted Submit completes the
 * question. "AI review" asks Ask KAFKA to analyse the query itself (style, edge cases,
 * other ways to write it).
 *
 * A write-the-DDL question (judge.kind 'schema') runs the CREATE TABLE and then checks
 * its constraints by trying inserts that must be accepted or rejected.
 */
import { computed, onMounted, ref } from 'vue'

import CodeEditor from '@/components/code/CodeEditor.vue'
import KIcon from '@/components/ui/KIcon.vue'
import { confirmDialog } from '@/composables/useConfirm'
import { compareResult, runSql, showCell, sqlRunnerState, warmSql } from '@/runner/sql'
import { catalogApi } from '@/services/catalog.api'
import { toApiError } from '@/services/http'

const props = defineProps({
  slug: { type: String, required: true },
  judge: { type: Object, required: true },
})
const emit = defineEmits(['solved'])

const isSchema = computed(() => props.judge.kind === 'schema')
const STARTER = computed(() =>
  isSchema.value ? '-- Write your CREATE TABLE statement here (SQLite)\n' : '-- Write your query here (SQLite)\nSELECT ',
)

// --- the draft (kept per question in this browser) ------------------------------------------
const draftKey = `kafka:sql:${props.slug}`
function read() {
  try {
    return localStorage.getItem(draftKey)
  } catch {
    return null
  }
}
function write(value) {
  try {
    if (value === null || value === STARTER.value) localStorage.removeItem(draftKey)
    else localStorage.setItem(draftKey, value)
  } catch {
    /* storage unavailable: the draft just isn't kept */
  }
}
const code = ref(read() ?? STARTER.value)
let saveTimer = null
function onInput(value) {
  code.value = value
  clearTimeout(saveTimer)
  saveTimer = setTimeout(() => write(value), 400)
}
async function resetCode() {
  if (code.value !== STARTER.value) {
    const ok = await confirmDialog({
      title: 'Reset your query?',
      message: 'Your query for this question will be replaced with an empty editor.',
      confirmLabel: 'Reset',
      tone: 'danger',
    })
    if (!ok) return
  }
  code.value = STARTER.value
  write(null)
}

onMounted(warmSql)
const loadingRunner = computed(() => sqlRunnerState.value === 'loading')

// --- running and judging ----------------------------------------------------------------------
const tab = ref('tests') // tests | result | review
const running = ref(null) // 'run' | 'submit' | null
const report = ref(null)
const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms))
const solvedOnce = ref(false)

const datasets = computed(() => props.judge.datasets ?? [])
const example = computed(() => datasets.value[0] ?? null)

const VERDICT = {
  accepted: { label: 'Accepted', tone: 'text-accent-text' },
  passed: { label: 'Example passed', tone: 'text-accent-text' },
  wrong_answer: { label: 'Wrong answer', tone: 'text-danger' },
  error: { label: 'Error', tone: 'text-danger' },
  time_limit: { label: 'Time limit exceeded', tone: 'text-warning' },
  ran: { label: 'Ran successfully', tone: 'text-accent-text' },
}

async function execute(mode) {
  if (running.value) return
  if (!code.value.replace(/--.*$/gm, '').replace(/\bSELECT\s*$/i, '').trim()) {
    tab.value = 'result'
    report.value = { mode, verdict: 'error', error: 'Write your query first.' }
    return
  }
  running.value = mode
  tab.value = 'result'
  report.value = null
  try {
    const indexes = isSchema.value || mode === 'submit' ? null : [0]
    const [raw] = await Promise.all([runSql({ sql: code.value, judge: props.judge, indexes }), pause(mode === 'submit' ? 1100 : 600)])
    report.value = isSchema.value ? judgeSchema(raw, mode) : judgeQuery(raw, mode)
    if (report.value.verdict === 'accepted') {
      if (!solvedOnce.value) emit('solved')
      solvedOnce.value = true
    }
  } finally {
    running.value = null
  }
}

function judgeQuery(raw, mode) {
  if (raw.timeout) return { mode, verdict: 'time_limit' }
  if (raw.error) return { mode, verdict: 'error', error: raw.error }
  const total = raw.results.length
  let shown = null
  let passed = 0
  for (const r of raw.results) {
    const expected = datasets.value[r.index].expected
    const outcome = r.error ? { passed: false, reason: 'error' } : compareResult(r, expected, { ordered: props.judge.ordered })
    if (outcome.passed) passed += 1
    else if (!shown) shown = { ...r, expected, outcome }
  }
  shown ??= { ...raw.results[0], expected: datasets.value[raw.results[0].index].expected, outcome: { passed: true } }
  let verdict = passed === total ? (mode === 'submit' ? 'accepted' : 'passed') : 'wrong_answer'
  if (shown.error) verdict = 'error'
  return { mode, verdict, passed, total, shown }
}

function judgeSchema(raw, mode) {
  if (raw.timeout) return { mode, verdict: 'time_limit' }
  if (raw.error) return { mode, verdict: 'error', error: raw.error }
  if (mode === 'run') return { mode, verdict: 'ran', tables: raw.tables }
  const passed = raw.checks.filter((c) => c.passed).length
  return {
    mode,
    verdict: passed === raw.checks.length ? 'accepted' : 'wrong_answer',
    passed,
    total: raw.checks.length,
    checks: raw.checks,
    tables: raw.tables,
  }
}

const hint = computed(() => {
  const s = report.value?.shown
  if (!s || s.outcome?.passed || s.error) return ''
  const want = s.expected.columns.join(', ')
  if (s.outcome.reason === 'columns') return `Your query returns ${s.columns.length} column${s.columns.length === 1 ? '' : 's'}; expected ${s.expected.columns.length} (${want}).`
  if (s.outcome.reason === 'names') return `Name your columns to match the expected output: ${want}.`
  if (s.truncated) return 'Your query returns far more rows than expected.'
  return props.judge.ordered ? 'The rows differ (this question asks for a specific order).' : 'The rows differ — any order is fine, but the values must match.'
})
const isHidden = (index) => index >= (props.judge.visible ?? 1)

// --- AI review (Ask KAFKA analyses the query) ---------------------------------------------------
const reviewing = ref(false)
const review = ref(null)
const reviewError = ref('')
async function askReview() {
  tab.value = 'review'
  if (reviewing.value) return
  reviewing.value = true
  reviewError.value = ''
  try {
    review.value = await catalogApi.checkAnswer(props.slug, code.value.trim())
  } catch (err) {
    const apiError = err.apiError ?? toApiError(err)
    reviewError.value = apiError.fields?.answer?.[0] ?? apiError.message
  } finally {
    reviewing.value = false
  }
}
const REVIEW_VERDICT = {
  correct: { label: 'Looks right', tone: 'text-accent-text' },
  partial: { label: 'Partly right', tone: 'text-warning' },
  incorrect: { label: 'Not quite', tone: 'text-danger' },
}

const tabs = [
  { id: 'tests', label: 'Testcase' },
  { id: 'result', label: 'Result' },
  { id: 'review', label: 'AI review' },
]
</script>

<template>
  <section class="flex min-h-0 flex-col border border-rule-soft bg-surface" aria-label="SQL workspace">
    <!-- toolbar -->
    <div class="flex flex-wrap items-center gap-x-3 gap-y-2 border-b border-rule-soft px-3 py-2">
      <span class="k-label border border-rule-soft bg-canvas px-2.5 py-1.5 text-[11px]" title="Queries run on SQLite in your browser">SQLite</span>
      <button type="button" class="k-label inline-flex items-center gap-1.5 text-[11px] text-muted hover:text-fg" @click="resetCode">
        <KIcon name="refresh" :size="12" /> Reset
      </button>
      <span v-if="loadingRunner" class="font-mono text-[10px] text-muted" aria-live="polite">Loading SQL…</span>
      <div class="ml-auto flex items-center gap-2">
        <button
          type="button"
          class="k-label inline-flex min-h-9 items-center gap-2 border border-rule px-4 text-[11px] transition-colors hover:border-fg disabled:opacity-50"
          :disabled="Boolean(running)"
          title="Run on the example tables (Ctrl/⌘ + Enter)"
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
          :title="isSchema ? 'Check every constraint (Ctrl/⌘ + Shift + Enter)' : 'Check every dataset, hidden ones included (Ctrl/⌘ + Shift + Enter)'"
          @click="execute('submit')"
        >
          <span v-if="running === 'submit'" class="size-3 animate-spin rounded-full border-2 border-current border-r-transparent" aria-hidden="true" />
          <KIcon v-else name="arrow-up-right" :size="12" />
          Submit
        </button>
      </div>
    </div>

    <!-- editor -->
    <div class="h-[18rem] min-h-0 lg:h-auto lg:flex-[3_1_0%]">
      <CodeEditor :model-value="code" language="sql" label="Your SQL query" @update:model-value="onInput" @run="execute('run')" @submit="execute('submit')" />
    </div>

    <!-- tabs -->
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
          @click="t.id === 'review' && !review && !reviewing ? askReview() : (tab = t.id)"
        >
          {{ t.label }}
        </button>
      </div>
      <span class="ml-auto hidden font-mono text-[10px] text-muted md:inline">Ctrl/⌘ + Enter to run</span>
    </div>

    <!-- panel -->
    <div class="max-h-[26rem] min-h-40 overflow-auto border-t border-rule-soft p-4 lg:max-h-none lg:flex-[2_1_0%]" aria-live="polite">
      <!-- Testcase: the example tables -->
      <div v-if="tab === 'tests'" class="flex flex-col gap-5">
        <template v-if="isSchema">
          <p class="text-xs text-muted">
            Run checks that your statement works. Submit then tests its constraints — inserting rows that must be accepted or rejected
            ({{ judge.checks.length }} checks).
          </p>
        </template>
        <template v-else-if="example">
          <p class="text-xs text-muted">
            Run uses these example tables. Submit checks all {{ datasets.length }} datasets, including {{ datasets.length - 1 }} hidden
            ones{{ judge.ordered ? '' : ' — rows may come back in any order' }}.
          </p>
          <div v-for="t in example.tables" :key="t.name">
            <p class="k-eyebrow mb-2 text-[10px] text-muted">{{ t.name }}</p>
            <div class="overflow-x-auto">
              <table class="k-sql-table">
                <thead><tr><th v-for="c in t.columns" :key="c">{{ c }}</th></tr></thead>
                <tbody><tr v-for="(r, i) in t.rows" :key="i"><td v-for="(v, j) in r" :key="j">{{ showCell(v) }}</td></tr></tbody>
              </table>
            </div>
          </div>
        </template>
      </div>

      <!-- Result -->
      <div v-else-if="tab === 'result'">
        <p v-if="running" class="flex items-center gap-3 text-sm text-muted">
          <span class="size-3 animate-spin rounded-full border-2 border-current border-r-transparent" aria-hidden="true" />
          {{ running === 'submit' ? (isSchema ? 'Checking your constraints…' : `Checking ${datasets.length} datasets…`) : 'Running your query…' }}
        </p>
        <p v-else-if="!report" class="text-sm text-muted">Run your query to see its output here.</p>
        <div v-else class="flex flex-col gap-5">
          <div class="flex flex-wrap items-baseline gap-x-4 gap-y-1">
            <p class="text-xl font-medium" :class="VERDICT[report.verdict].tone">{{ VERDICT[report.verdict].label }}</p>
            <p v-if="report.total" class="font-mono text-xs text-muted">
              {{ report.passed }} / {{ report.total }} {{ isSchema ? 'checks' : report.mode === 'submit' ? 'datasets' : 'example' }} passed
            </p>
          </div>
          <p v-if="report.verdict === 'time_limit'" class="text-sm text-muted">Your query ran for more than 5 seconds — check for a recursive CTE that never stops.</p>
          <pre v-if="report.error || report.shown?.error" class="overflow-x-auto bg-canvas p-3 font-mono text-xs whitespace-pre-wrap text-danger">{{ report.error || report.shown.error }}</pre>

          <!-- a query: the failing (or first) dataset -->
          <template v-if="report.shown && !report.shown.error">
            <p v-if="isHidden(report.shown.index) && !report.shown.outcome.passed" class="text-xs text-muted">
              Failed on hidden dataset {{ report.shown.index }} — its tables are shown below so you can see the case you missed.
            </p>
            <p v-if="hint" class="text-sm text-warning">{{ hint }}</p>
            <div v-if="isHidden(report.shown.index) && !report.shown.outcome.passed" class="flex flex-col gap-3">
              <div v-for="t in datasets[report.shown.index].tables" :key="t.name">
                <p class="k-eyebrow mb-2 text-[10px] text-muted">{{ t.name }}</p>
                <div class="overflow-x-auto">
                  <table class="k-sql-table">
                    <thead><tr><th v-for="c in t.columns" :key="c">{{ c }}</th></tr></thead>
                    <tbody>
                      <tr v-for="(r, i) in t.rows" :key="i"><td v-for="(v, j) in r" :key="j">{{ showCell(v) }}</td></tr>
                      <tr v-if="!t.rows.length"><td :colspan="t.columns.length" class="text-muted">(no rows)</td></tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
            <div class="grid grid-cols-1 gap-4 xl:grid-cols-2">
              <div>
                <p class="k-eyebrow mb-2 text-[10px] text-muted">Your output</p>
                <div class="overflow-x-auto">
                  <table class="k-sql-table">
                    <thead><tr><th v-for="c in report.shown.columns" :key="c">{{ c }}</th></tr></thead>
                    <tbody>
                      <tr v-for="(r, i) in report.shown.rows" :key="i"><td v-for="(v, j) in r" :key="j">{{ showCell(v) }}</td></tr>
                      <tr v-if="!report.shown.rows.length"><td :colspan="Math.max(1, report.shown.columns.length)" class="text-muted">(no rows)</td></tr>
                    </tbody>
                  </table>
                </div>
              </div>
              <div>
                <p class="k-eyebrow mb-2 text-[10px] text-muted">Expected</p>
                <div class="overflow-x-auto">
                  <table class="k-sql-table">
                    <thead><tr><th v-for="c in report.shown.expected.columns" :key="c">{{ c }}</th></tr></thead>
                    <tbody>
                      <tr v-for="(r, i) in report.shown.expected.rows" :key="i"><td v-for="(v, j) in r" :key="j">{{ showCell(v) }}</td></tr>
                      <tr v-if="!report.shown.expected.rows.length"><td :colspan="report.shown.expected.columns.length" class="text-muted">(no rows)</td></tr>
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </template>

          <!-- a CREATE TABLE -->
          <ul v-if="report.checks" class="flex flex-col gap-2 text-sm">
            <li v-for="c in report.checks" :key="c.label" class="flex gap-2.5">
              <KIcon :name="c.passed ? 'check' : 'x'" :size="14" class="mt-1 shrink-0" :class="c.passed ? 'text-accent-text' : 'text-danger'" />
              <span>{{ c.label }}<span v-if="!c.passed && c.detail" class="block font-mono text-xs text-muted">{{ c.detail }}</span></span>
            </li>
          </ul>
          <div v-if="report.tables?.length && report.verdict === 'ran'" class="flex flex-col gap-2">
            <p class="k-eyebrow text-[10px] text-muted">Tables now in the database</p>
            <pre v-for="t in report.tables" :key="t.name" class="overflow-x-auto bg-canvas p-3 font-mono text-xs">{{ t.sql }}</pre>
          </div>

          <button
            v-if="report.verdict !== 'accepted'"
            type="button"
            class="k-label inline-flex w-fit items-center gap-2 text-[11px] text-accent-text hover:underline"
            @click="askReview"
          >
            <KIcon name="sparkle" :size="12" /> Ask KAFKA to review my query
          </button>
          <p v-else class="text-sm text-muted">
            Nicely done. Want an interviewer's read on it?
            <button type="button" class="font-medium text-accent-text hover:underline" @click="askReview">Get an AI review</button>
          </p>
        </div>
      </div>

      <!-- AI review -->
      <div v-else>
        <p v-if="reviewing" class="flex items-center gap-3 text-sm text-muted">
          <span class="size-3 animate-spin rounded-full border-2 border-current border-r-transparent" aria-hidden="true" />
          KAFKA is reading your query…
        </p>
        <div v-else-if="reviewError" class="flex flex-col gap-3">
          <p class="text-sm text-danger" role="alert">{{ reviewError }}</p>
          <button type="button" class="k-label w-fit text-[11px] text-accent-text hover:underline" @click="askReview">Try again</button>
        </div>
        <div v-else-if="review" class="flex flex-col gap-4">
          <div class="flex flex-wrap items-baseline justify-between gap-3">
            <p class="text-xl font-medium" :class="REVIEW_VERDICT[review.verdict].tone">{{ REVIEW_VERDICT[review.verdict].label }}</p>
            <p class="font-mono text-xs text-muted">{{ review.score }} / 10</p>
          </div>
          <p class="text-sm leading-relaxed">{{ review.summary }}</p>
          <ul v-if="review.mistakes.length || review.missing.length" class="flex flex-col gap-2 text-sm leading-relaxed">
            <li v-for="(m, i) in review.mistakes" :key="`m${i}`" class="flex gap-2.5"><span class="font-mono text-danger">×</span><span>{{ m }}</span></li>
            <li v-for="(m, i) in review.missing" :key="`g${i}`" class="flex gap-2.5"><span class="font-mono text-warning">+</span><span>{{ m }}</span></li>
          </ul>
          <ul v-if="review.strengths.length" class="flex flex-col gap-2 text-sm leading-relaxed">
            <li v-for="(m, i) in review.strengths" :key="`s${i}`" class="flex gap-2.5"><span class="font-mono text-accent-text">✓</span><span>{{ m }}</span></li>
          </ul>
          <p v-if="review.tip" class="border-l-2 border-accent pl-3 text-sm">{{ review.tip }}</p>
          <p class="text-xs text-muted">Ask KAFKA reads your query; Submit is what checks it against the data.</p>
          <button type="button" class="k-label w-fit text-[11px] text-accent-text hover:underline" @click="askReview">Review my latest query</button>
        </div>
        <div v-else class="flex flex-col gap-3">
          <p class="text-sm text-muted">Ask KAFKA reads your query and tells you what's right, what's missing, and how an interviewer would see it.</p>
          <button type="button" class="k-label w-fit text-[11px] text-accent-text hover:underline" @click="askReview">Review my query</button>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.k-sql-table {
  border-collapse: collapse;
  font-family: var(--font-mono);
  font-size: 12px;
}
.k-sql-table th,
.k-sql-table td {
  border: 1px solid var(--k-rule-soft);
  padding: 4px 10px;
  text-align: left;
  white-space: nowrap;
}
.k-sql-table th {
  color: var(--k-text-muted);
  font-weight: 500;
}
</style>
