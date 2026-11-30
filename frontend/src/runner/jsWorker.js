/**
 * JavaScript runner (module Web Worker) — the same judging rules as the
 * Python harness (harness.py): build linked lists / trees from plain values,
 * call the student's function (or class methods), compare strictly about
 * types and leniently about float rounding. Runs isolated from the page; the
 * page terminates the worker on the time limit.
 *
 * Messages in:  { type: 'run', id, code, spec, indexes }
 * Messages out: { type: 'result', id, report }
 */

class ListNode {
  constructor(val = 0, next = null) {
    this.val = val
    this.next = next
  }
}

class TreeNode {
  constructor(val = 0, left = null, right = null) {
    this.val = val
    this.left = left
    this.right = right
  }
}

const camel = (name) => name.replace(/_([a-z0-9])/g, (_, c) => c.toUpperCase())

function toLinked(values) {
  let head = null
  for (let i = (values?.length ?? 0) - 1; i >= 0; i--) head = new ListNode(values[i], head)
  return head
}
function toCycle({ values, pos = -1 }) {
  const nodes = values.map((v) => new ListNode(v))
  nodes.forEach((n, i) => (n.next = nodes[i + 1] ?? null))
  if (nodes.length && pos >= 0) nodes.at(-1).next = nodes[pos]
  return nodes[0] ?? null
}
function fromLinked(node, limit = 100000) {
  const out = []
  while (node) {
    if (out.length >= limit) throw new Error("The returned list doesn't end (it has a cycle, or is too long).")
    out.push(node.val)
    node = node.next
  }
  return out
}
function toTree(values) {
  if (!values?.length || values[0] === null) return null
  const nodes = values.map((v) => (v === null ? null : new TreeNode(v)))
  let k = 1
  for (const node of nodes) {
    if (!node) continue
    node.left = nodes[k++] ?? null
    node.right = nodes[k++] ?? null
  }
  return nodes[0]
}
function fromTree(root) {
  const out = []
  const queue = [root]
  for (let i = 0; i < queue.length; i++) {
    const node = queue[i]
    if (!node) {
      out.push(null)
      continue
    }
    out.push(node.val)
    queue.push(node.left, node.right)
  }
  while (out.length && out.at(-1) === null) out.pop()
  return out
}
const CONVERT_IN = { list: toLinked, tree: toTree, cycle: toCycle }

const key = (v) => JSON.stringify(v)

function plain(value, depth = 0) {
  if (depth > 50) return String(value)
  if (value === undefined) return null
  if (value instanceof ListNode) return fromLinked(value)
  if (value instanceof TreeNode) return fromTree(value)
  if (Array.isArray(value) || ArrayBuffer.isView(value)) return Array.from(value, (v) => plain(v, depth + 1))
  if (value instanceof Set) return [...value].map((v) => plain(v, depth + 1)).sort((a, b) => (key(a) < key(b) ? -1 : 1))
  if (value instanceof Map) return Object.fromEntries([...value].map(([k, v]) => [String(k), plain(v, depth + 1)]))
  if (typeof value === 'bigint') return Number(value)
  if (value && typeof value === 'object') return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, plain(v, depth + 1)]))
  return value
}

function normalise(value, compare) {
  const byKey = (a, b) => (key(a) < key(b) ? -1 : key(a) > key(b) ? 1 : 0)
  if (compare === 'unordered' && Array.isArray(value)) return [...value].sort(byKey)
  if (compare === 'groups' && Array.isArray(value)) return value.map((g) => (Array.isArray(g) ? [...g].sort(byKey) : g)).sort(byKey)
  return value
}

function equal(a, b) {
  if (typeof a === 'boolean' || typeof b === 'boolean') return a === b
  if (typeof a === 'number' && typeof b === 'number') return Math.abs(a - b) <= 1e-5 * Math.max(1, Math.abs(b))
  if (Array.isArray(a) && Array.isArray(b)) return a.length === b.length && a.every((x, i) => equal(x, b[i]))
  if (a && b && typeof a === 'object' && typeof b === 'object') {
    const ka = Object.keys(a)
    return ka.length === Object.keys(b).length && ka.every((k) => equal(a[k], b[k]))
  }
  return a === b
}

// Most problems compare with the expected value; problems that accept any of several answers
// check the answer's property instead (same rules as harness.py).
function passes(got, testCase, spec) {
  if (spec.compare === 'peak') {
    const nums = testCase.args.nums
    if (!Number.isInteger(got) || got < 0 || got >= nums.length) return false
    return (got === 0 || nums[got - 1] < nums[got]) && (got === nums.length - 1 || nums[got + 1] < nums[got])
  }
  if (spec.compare === 'palindrome') {
    const s = testCase.args.s
    return typeof got === 'string' && got === [...got].reverse().join('') && s.includes(got) && got.length === testCase.expected.length
  }
  return equal(normalise(got, spec.compare), normalise(testCase.expected, spec.compare))
}

// The student's code is wrapped in a function; its first line sits this many lines down.
const LINE_OFFSET = 3
function errorText(err) {
  const match = /<anonymous>:(\d+):\d+/.exec(err?.stack || '')
  const line = match ? Number(match[1]) - LINE_OFFSET : null
  return `${err?.name || 'Error'}: ${err?.message || err}${line > 0 ? ` (line ${line})` : ''}`
}

// console.log / print-debugging is collected per test case.
let buffer = []
const capture = (...args) => buffer.push(args.map((a) => (typeof a === 'string' ? a : safeJson(a))).join(' '))
function safeJson(v) {
  try {
    return JSON.stringify(plain(v))
  } catch {
    return String(v)
  }
}
for (const method of ['log', 'info', 'warn', 'error', 'debug']) console[method] = capture

function call(target, args, spec) {
  if (spec.kind === 'design') {
    let obj = null
    const got = []
    for (const [name, ...callArgs] of args.calls) {
      if (!obj) {
        obj = new target(...callArgs)
        continue
      }
      const method = obj[camel(name)]
      if (typeof method !== 'function') throw new TypeError(`${spec.entry} has no method ${camel(name)}()`)
      const result = method.apply(obj, callArgs)
      if (result !== undefined && result !== null) got.push(result)
    }
    return got
  }
  const types = Object.fromEntries(spec.params.map((p) => [p.name, p.type]))
  const values = spec.params
    .filter((p) => p.name in args)
    .map((p) => (CONVERT_IN[types[p.name]] ? CONVERT_IN[types[p.name]](args[p.name]) : args[p.name]))
  let got = target(...values)
  if (spec.returns === 'list') got = fromLinked(got)
  else if (spec.returns === 'tree') got = fromTree(got)
  return got
}

function run(code, spec, indexes) {
  const name = spec.kind === 'design' ? spec.entry : camel(spec.entry)
  let target
  buffer = []
  try {
    // eslint-disable-next-line no-new-func -- running the student's own code, isolated in this worker
    const factory = new Function('ListNode', 'TreeNode', `"use strict";\n${code}\n;return typeof ${name} !== "undefined" ? ${name} : undefined;`)
    target = factory(ListNode, TreeNode)
  } catch (err) {
    return { error: errorText(err), stdout: buffer.join('\n') }
  }
  if (typeof target !== 'function') {
    return { error: `Define a ${spec.kind === 'design' ? 'class' : 'function'} named ${name} — that's what the tests call.` }
  }
  const picked = indexes ?? spec.cases.map((_, i) => i)
  const results = picked.map((index) => {
    const testCase = spec.cases[index]
    buffer = []
    const started = performance.now()
    let got = null
    let error = null
    let passed = false
    try {
      got = plain(call(target, structuredClone(testCase.args), spec))
      passed = passes(got, testCase, spec)
    } catch (err) {
      error = err instanceof RangeError && /call stack/i.test(err.message) ? 'RangeError: maximum call stack size exceeded (infinite recursion?)' : errorText(err)
    }
    return {
      index,
      passed,
      got,
      expected: testCase.expected,
      error,
      stdout: buffer.join('\n').slice(-2000),
      ms: Math.round((performance.now() - started) * 100) / 100,
    }
  })
  return { results }
}

self.onmessage = ({ data }) => {
  if (data.type !== 'run') return
  let report
  try {
    report = run(data.code, data.spec, data.indexes)
  } catch (err) {
    report = { error: errorText(err) }
  }
  self.postMessage({ type: 'result', id: data.id, report: JSON.parse(JSON.stringify(report)) })
}
