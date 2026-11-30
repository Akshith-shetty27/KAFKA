import { http } from './http'

const base = '/interviews/'
const step = (id, stepId, action) => `${base}${id}/steps/${stepId}/${action}/`

/** Mock interviews. Every action returns the whole interview (steps, report, server_time). */
export const interviewsApi = {
  /** My interviews, newest first: [{ id, length, company, status, score, readiness, … }] */
  async list() {
    const { data } = await http.get(base)
    return data
  },
  /** { length: 'short' | 'full', plan_id? } — picking questions may take a few seconds with a company plan. */
  async start(payload) {
    const { data } = await http.post(base, payload, { timeout: 60000 })
    return data
  },
  async get(id) {
    const { data } = await http.get(`${base}${id}/`)
    return data
  },
  async remove(id) {
    await http.delete(`${base}${id}/`)
  },
  /** A spoken/typed answer (Core CS answers come back with the interviewer's follow-up). */
  async answer(id, stepId, answer) {
    const { data } = await http.post(step(id, stepId, 'answer'), { answer }, { timeout: 60000 })
    return data
  },
  async followup(id, stepId, answer) {
    const { data } = await http.post(step(id, stepId, 'followup'), { answer })
    return data
  },
  /** A coding step's solution: { language, code, result, passed, total } (judged in the browser). */
  async code(id, stepId, payload) {
    const { data } = await http.post(step(id, stepId, 'code'), payload)
    return data
  },
  async skip(id, stepId) {
    const { data } = await http.post(step(id, stepId, 'skip'))
    return data
  },
  /** End the interview and write the report card (an AI call: up to a minute). Also retries a failed report. */
  async finish(id) {
    const { data } = await http.post(`${base}${id}/finish/`, null, { timeout: 120000 })
    return data
  },
}
