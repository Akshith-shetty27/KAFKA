/**
 * Runs a student's code against a problem's test cases, in the browser.
 *
 *   const report = await runCode({ language: 'python', code, spec, indexes })
 *   → { results: [{ index, passed, got, expected, error, stdout, ms }] }
 *   | { error, stdout? }          (didn't compile / no entry point / runner failed)
 *   | { timeout: true }          (ran past the time limit: likely an infinite loop)
 *
 * Each language has one long-lived Web Worker. A run past the time limit is
 * killed by terminating its worker (the only way to stop a busy loop); the
 * next run starts a fresh one. Python's first run also downloads Pyodide.
 */
import { ref } from 'vue'

import harness from './harness.py?raw'

export const LANGUAGES = [
  { value: 'python', label: 'Python 3', file: 'solution.py' },
  { value: 'javascript', label: 'JavaScript', file: 'solution.js' },
]

// Per run (all the cases together). Pyodide is slower than native CPython.
const TIME_LIMIT = { python: 10000, javascript: 5000 }

/** 'idle' | 'loading' | 'ready' | 'failed' — per language, for the UI. */
export const runnerState = ref({ python: 'idle', javascript: 'idle' })

const workers = {}
let nextId = 1

function setState(language, state) {
  runnerState.value = { ...runnerState.value, [language]: state }
}

function createWorker(language) {
  if (language === 'python') {
    const worker = new Worker(new URL('./pyWorker.js', import.meta.url), { type: 'module' })
    setState('python', 'loading')
    const ready = new Promise((resolve, reject) => {
      const onMessage = ({ data }) => {
        if (data.type === 'ready') {
          worker.removeEventListener('message', onMessage)
          setState('python', 'ready')
          resolve()
        } else if (data.type === 'failed') {
          worker.removeEventListener('message', onMessage)
          setState('python', 'failed')
          reject(new Error(`Couldn't load Python in your browser (${data.message}). Check your connection and try again.`))
        }
      }
      worker.addEventListener('message', onMessage)
    })
    worker.postMessage({ type: 'init', harness })
    return { worker, ready }
  }
  const worker = new Worker(new URL('./jsWorker.js', import.meta.url), { type: 'module' })
  setState('javascript', 'ready')
  return { worker, ready: Promise.resolve() }
}

function getWorker(language) {
  workers[language] ??= createWorker(language)
  return workers[language]
}

function kill(language) {
  workers[language]?.worker.terminate()
  delete workers[language]
  setState(language, 'idle')
}

/** Start loading a language's runner ahead of the first run (Python takes a few seconds). */
export function warm(language) {
  getWorker(language).ready.catch(() => kill(language))
}

export async function runCode({ language, code, spec, indexes = null }) {
  const entry = getWorker(language)
  try {
    await entry.ready
  } catch (err) {
    kill(language)
    return { error: err.message }
  }
  const id = nextId++
  return new Promise((resolve) => {
    const timer = setTimeout(() => {
      entry.worker.removeEventListener('message', onMessage)
      kill(language)
      resolve({ timeout: true })
    }, TIME_LIMIT[language])
    function onMessage({ data }) {
      if (data.type !== 'result' || data.id !== id) return
      clearTimeout(timer)
      entry.worker.removeEventListener('message', onMessage)
      resolve(data.report)
    }
    entry.worker.addEventListener('message', onMessage)
    entry.worker.postMessage({ type: 'run', id, code, spec: JSON.parse(JSON.stringify(spec)), indexes })
  })
}

export const timeLimitSeconds = (language) => TIME_LIMIT[language] / 1000
