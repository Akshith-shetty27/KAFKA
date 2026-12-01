/**
 * Runs a student's SQL in the browser: SQLite compiled to WebAssembly (sql.js), in this
 * Web Worker so a runaway query (an endless recursive CTE) can be stopped by terminating
 * the worker. Every dataset gets a fresh in-memory database; nothing touches the server.
 *
 *   { type: 'init', wasmUrl }                         → { type: 'ready' } | { type: 'failed', message }
 *   { type: 'run', id, sql, judge, indexes }          → { type: 'result', id, report }
 *
 * report (query judge):  { results: [{ index, columns, rows, truncated, error }] }
 * report (schema judge): { tables: [{ name, sql }], checks: [{ label, passed, detail }] } | { error }
 */
import initSqlJs from 'sql.js'

const MAX_ROWS = 200
let SQL = null

self.onmessage = async ({ data }) => {
  if (data.type === 'init') {
    try {
      SQL = await initSqlJs({ locateFile: () => data.wasmUrl })
      self.postMessage({ type: 'ready' })
    } catch (err) {
      self.postMessage({ type: 'failed', message: String(err?.message || err) })
    }
    return
  }
  if (data.type === 'run') {
    const report = data.judge.kind === 'schema' ? runSchema(data.sql, data.judge) : runQuery(data.sql, data.judge, data.indexes)
    self.postMessage({ type: 'result', id: data.id, report })
  }
}

const quote = (name) => `"${String(name).replace(/"/g, '""')}"`

function load(db, tables) {
  for (const t of tables) {
    db.run(`CREATE TABLE ${t.name} (${t.columns.map(quote).join(', ')})`)
    if (!t.rows.length) continue
    const insert = db.prepare(`INSERT INTO ${t.name} VALUES (${t.columns.map(() => '?').join(', ')})`)
    for (const row of t.rows) insert.run(row)
    insert.free()
  }
}

/** Every statement in `sql`, in order; the last one that returns columns is the answer. */
function execute(db, sql) {
  let last = null
  for (const stmt of db.iterateStatements(sql)) {
    try {
      const columns = stmt.getColumnNames()
      const rows = []
      let truncated = false
      while (stmt.step()) {
        if (rows.length < MAX_ROWS) rows.push(stmt.get())
        else truncated = true
      }
      if (columns.length) last = { columns, rows, truncated }
    } finally {
      stmt.free()
    }
  }
  return last
}

function runQuery(sql, judge, indexes) {
  const picked = indexes ?? judge.datasets.map((_, i) => i)
  const results = picked.map((index) => {
    const db = new SQL.Database()
    try {
      load(db, judge.datasets[index].tables)
      let out = execute(db, sql)
      // UPDATE / DELETE questions are judged on the changed table.
      if (judge.mutates) out = execute(db, `SELECT * FROM ${judge.mutates}`)
      return { index, ...(out ?? { columns: [], rows: [], truncated: false }), error: null }
    } catch (err) {
      return { index, columns: [], rows: [], truncated: false, error: String(err?.message || err) }
    } finally {
      db.close()
    }
  })
  return { results }
}

function runSchema(sql, judge) {
  const db = new SQL.Database()
  try {
    db.run('PRAGMA foreign_keys = ON')
    db.exec(judge.setup)
    try {
      db.exec(sql)
    } catch (err) {
      return { error: String(err?.message || err) }
    }
    const tables = (db.exec("SELECT name, sql FROM sqlite_master WHERE type = 'table' ORDER BY rowid")[0]?.values ?? [])
      .map(([name, ddl]) => ({ name, sql: ddl }))
    const checks = judge.checks.map((check) => {
      try {
        const stmt = db.prepare(check.sql)
        const value = stmt.step() ? stmt.get()[0] : undefined
        stmt.free()
        if (check.expect === 'ok') return { label: check.label, passed: true }
        if (check.expect === 'error') return { label: check.label, passed: false, detail: 'It was accepted, but should have been rejected.' }
        return { label: check.label, passed: value === check.expect.value, detail: value === check.expect.value ? '' : `Got ${JSON.stringify(value ?? null)}.` }
      } catch (err) {
        const passed = check.expect === 'error'
        return { label: check.label, passed, detail: passed ? '' : String(err?.message || err) }
      }
    })
    return { tables, checks }
  } catch (err) {
    return { error: String(err?.message || err) }
  } finally {
    db.close()
  }
}
