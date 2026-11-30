import { http } from './http'

const q = (slug) => `/questions/${encodeURIComponent(slug)}`

export const progressApi = {
  // --- reads (dashboard / progress page) ------------------------------------------
  /** { totals, answers, streak, categories[] } */
  async summary() {
    const { data } = await http.get('/progress/summary/')
    return data
  },
  /** { days, series: [{ date, questions, completed, answered, ai_messages }] } — days: 7|14|30|90|365 */
  async activity(days = 7) {
    const { data } = await http.get('/progress/activity/', { params: { days } })
    return data
  },
  /** [{ question, status, is_correct, updated_at, completed_at }] */
  async recent(limit = 6) {
    const { data } = await http.get('/progress/recent/', { params: { limit } })
    return data
  },
  /** { date, daily_goal, completed_today, items[], recommended_topics[] } */
  async plan() {
    const { data } = await http.get('/progress/plan/')
    return data
  },
  /** Coding problems solved per day: { days, today, series: [{ date, solved }], total_solved, active_days, current_streak, longest_streak } */
  async heatmap(days = 365) {
    const { data } = await http.get('/progress/heatmap/', { params: { days } })
    return data
  },
  /** { difficulty[], topics[] (with first-try accuracy), focus_areas[{ reason, topic }] } */
  async insights() {
    const { data } = await http.get('/progress/insights/')
    return data
  },

  // --- writes (question pages) --------------------------------------------------
  /** I opened this question → progress state */
  async attempt(slug) {
    const { data } = await http.post(`${q(slug)}/attempt/`)
    return data
  },
  /** MCQ → { is_correct, correct_option_id, explanation, progress } (graded on the server) */
  async answer(slug, optionId) {
    const { data } = await http.post(`${q(slug)}/answer/`, { option_id: optionId })
    return data
  },
  /** Coding/concept → progress state */
  async complete(slug) {
    const { data } = await http.put(`${q(slug)}/progress/`, { status: 'completed' })
    return data
  },
  /** My latest 20 code submissions on a coding question (newest first). */
  async submissions(slug) {
    const { data } = await http.get(`${q(slug)}/submissions/`)
    return data
  },
  /** Store a "Submit" (run in the browser) → { submission, progress, first_solve }. Accepted completes the question. */
  async submit(slug, payload) {
    const { data } = await http.post(`${q(slug)}/submissions/`, payload)
    return data
  },
  /** AI review of an accepted solution → { id, review }. Generated once (a few seconds), then stored. */
  async reviewSubmission(slug, id) {
    const { data } = await http.post(`${q(slug)}/submissions/${id}/review/`, null, { timeout: 60000 })
    return data
  },
  /** Rate my explanation of an accepted solution → { id, explanation_review }. */
  async explainSubmission(slug, id, explanation) {
    const { data } = await http.post(`${q(slug)}/submissions/${id}/explain/`, { explanation }, { timeout: 60000 })
    return data
  },
  /** Questions due for a revisit: { today, due_count, due: [{ question, due_on, days_until, stage, … }], upcoming_week, next_due_on, total } */
  async revisits() {
    const { data } = await http.get('/progress/revisits/')
    return data
  },
  /** Did a due question again from memory → { revisit } (remembered: false = "I need another look"). */
  async revisit(slug, remembered) {
    const { data } = await http.post(`${q(slug)}/revisit/`, { remembered })
    return data
  },
  /** Forget my progress on this question (history is kept). */
  async reset(slug) {
    await http.delete(`${q(slug)}/progress/`)
  },
}
