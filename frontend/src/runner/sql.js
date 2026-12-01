/**
 * SQL questions, judged in the browser (SQLite via sql.js, in sqlWorker.js).
 *
 *   const report = await runSql({ sql, judge, indexes })
 *   → worker report (see sqlWorker.js) | { error } | { timeout: true }
 *
 * compareResult(got, expected, { ordered }) decides one dataset, like LeetCode:
 * same columns (names compared case-insensitively), same rows — in any order unless
 * the question asks for one; numbers compared by value (80000 = 80000.0).
 */
import { ref } from 'vue'

import wasmUrl from 'sql.js/dist/sql-wasm.wasm?url'

const TIME_LIMIT = 5000

/** 'idle' | 'loading' | 'ready' | 'failed' — for the UI. */
export const sqlRunnerState = ref('idle')

let entry = null
let nextId = 1

function getWorker() {
  if (entry) return entry
  const worker = new Worker(new URL('./sqlWorker.js', import.meta.url), { type: 'module' })
  sqlRunnerState.value = 'loading'
  const ready = new Promise((resolve, reject) => {
    const onMessage = ({ data }) => {
      if (data.type !== 'ready' && data.type !== 'failed') return
      worker.removeEventListener('message', onMessage)
      if (data.type === 'ready') {
        sqlRunnerState.value = 'ready'
        resolve()
      } else {
        sqlRunnerState.value = 'failed'
        reject(new Error(`Couldn't load SQL in your browser (${data.message}). Check your connection and try again.`))
      }
    }
    worker.addEventListener('message', onMessage)
  })
  worker.postMessage({ type: 'init', wasmUrl })
  entry = { worker, ready }
  return entry
}

function kill() {
  entry?.worker.terminate()
  entry = null
  sqlRunnerState.value = 'idle'
}

/** Load SQLite ahead of the first Run. */
export function warmSql() {
  getWorker().ready.catch(kill)
}

export async function runSql({ sql, judge, indexes = null }) {
  const current = getWorker()
  try {
    await current.ready
  } catch (err) {
    kill()
    return { error: err.message }
  }
  const id = nextId++
  return new Promise((resolve) => {
    const timer = setTimeout(() => {
      current.worker.removeEventListener('message', onMessage)
      kill()
      resolve({ timeout: true })
    }, TIME_LIMIT)
    function onMessage({ data }) {
      if (data.type !== 'result' || data.id !== id) return
      clearTimeout(timer)
      current.worker.removeEventListener('message', onMessage)
      resolve(data.report)
    }
    current.worker.addEventListener('message', onMessage)
    current.worker.postMessage({ type: 'run', id, sql, judge: JSON.parse(JSON.stringify(judge)), indexes })
  })
}

const norm = (v) => (typeof v === 'number' ? Math.round(v * 1e4) / 1e4 : v ?? null)
const rowKey = (row) => JSON.stringify(row.map(norm))

/** → { passed, reason: null | 'columns' | 'names' | 'rows' } */
export function compareResult(got, expected, { ordered = false } = {}) {
  if (got.columns.length !== expected.columns.length) return { passed: false, reason: 'columns' }
  const names = (cols) => cols.map((c) => String(c).toLowerCase())
  if (names(got.columns).join('\u0000') !== names(expected.columns).join('\u0000')) return { passed: false, reason: 'names' }
  if (got.truncated) return { passed: false, reason: 'rows' }
  const a = got.rows.map(rowKey)
  const b = expected.rows.map(rowKey)
  if (!ordered) {
    a.sort()
    b.sort()
  }
  return { passed: a.length === b.length && a.every((k, i) => k === b[i]), reason: 'rows' }
}

/** A cell for display: NULL, numbers without float noise (61110.50000000001 → 61110.5). */
export function showCell(v) {
  if (v === null || v === undefined) return 'NULL'
  if (typeof v === 'number') return String(Math.round(v * 1e4) / 1e4)
  return String(v)
}
