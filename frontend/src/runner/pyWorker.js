/**
 * Python runner (module Web Worker). Loads Pyodide — CPython compiled to
 * WebAssembly — from the jsDelivr CDN on first use (~10 MB, then cached by the
 * browser), defines KAFKA's harness, and runs the student's code against the
 * requested test cases. Everything happens in this worker: no DOM, no access
 * to the page, and the page can terminate it at any time (time limit).
 *
 * Messages in:  { type: 'init', harness }  then  { type: 'run', id, code, spec, indexes }
 * Messages out: { type: 'ready' } | { type: 'failed', message } | { type: 'result', id, report }
 */
const PYODIDE = 'https://cdn.jsdelivr.net/pyodide/v0.27.2/full/'

let pyodide = null

self.onmessage = async ({ data }) => {
  if (data.type === 'init') {
    try {
      const { loadPyodide } = await import(/* @vite-ignore */ `${PYODIDE}pyodide.mjs`)
      pyodide = await loadPyodide({ indexURL: PYODIDE })
      pyodide.runPython(data.harness)
      self.postMessage({ type: 'ready' })
    } catch (err) {
      self.postMessage({ type: 'failed', message: String(err?.message || err) })
    }
    return
  }
  if (data.type === 'run') {
    const run = pyodide.globals.get('run')
    try {
      const out = run(data.code, JSON.stringify(data.spec), JSON.stringify(data.indexes ?? null))
      self.postMessage({ type: 'result', id: data.id, report: JSON.parse(out) })
    } catch (err) {
      self.postMessage({ type: 'result', id: data.id, report: { error: String(err?.message || err).split('\n').slice(-2).join(' ') } })
    } finally {
      run.destroy()
    }
  }
}
