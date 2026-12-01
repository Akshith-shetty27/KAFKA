import { http } from './http'

/**
 * Practise with AI: fresh questions for a topic or coding pattern, beyond the fixed bank.
 * Writing a question (and reviewing an answer) can take several seconds, hence the longer timeouts.
 */
export const practiceApi = {
  /** { category, topic?, pattern?, difficulty?, kind? } → a new question (no answer key) */
  async generate(body) {
    const { data } = await http.post('/practice/', body, { timeout: 90000 })
    return data
  },
  async get(id) {
    const { data } = await http.get(`/practice/${id}/`)
    return data
  },
  /** Multiple choice → { selected, is_correct, answer, explanation } */
  async answer(id, option) {
    const { data } = await http.post(`/practice/${id}/answer/`, { option })
    return data
  },
  /** Concept: { answer } → feedback. Coding: { code, language } → code review. */
  async review(id, body) {
    const { data } = await http.post(`/practice/${id}/review/`, body, { timeout: 90000 })
    return data
  },
}
