/**
 * Focus mode: while a mock interview is in progress the app's header and
 * footer are hidden (AppLayout reads this), so nothing else in KAFKA is one
 * click away. Plus small helpers for the browser's full-screen mode.
 */
import { ref } from 'vue'

export const focusMode = ref(false)

export const fullscreenSupported = () => typeof document !== 'undefined' && Boolean(document.fullscreenEnabled)

export const isFullscreen = () => typeof document !== 'undefined' && Boolean(document.fullscreenElement)

/**
 * Set when this browser refused full screen (some embedded or locked-down browsers do). The
 * interview then carries on in focus mode instead of waiting for full screen that can't come.
 */
export const fullscreenBlocked = ref(false)

/**
 * Must run inside a click handler (browsers only allow full screen after a user action).
 * Resolves true once in full screen; false (and sets fullscreenBlocked) if the browser refuses or
 * doesn't respond within 1.5 s.
 */
export async function enterFullscreen() {
  if (!fullscreenSupported()) return false
  if (isFullscreen()) return true
  const request = document.documentElement.requestFullscreen({ navigationUI: 'hide' }).then(() => true, () => false)
  const ok = await Promise.race([request, new Promise((resolve) => setTimeout(() => resolve(false), 1500))])
  if (!ok || !isFullscreen()) fullscreenBlocked.value = true
  return isFullscreen()
}

export function exitFullscreen() {
  if (isFullscreen()) document.exitFullscreen().catch(() => {})
}

// --- the interview in progress, remembered across page loads -----------------------------------
// Typing another KAFKA address into the browser reloads the app; the router then sends the
// student straight back to the interview until it's finished or ended (see router/index.js).
const ACTIVE_KEY = 'kafka:active-interview'
const GRACE_MS = 2 * 60 * 1000 // the server accepts answers for two minutes after the deadline

export function rememberActiveInterview(id, deadline, userId) {
  try {
    localStorage.setItem(ACTIVE_KEY, JSON.stringify({ id, deadline, userId }))
  } catch {
    /* the in-app lock still applies */
  }
}

export function forgetActiveInterview() {
  try {
    localStorage.removeItem(ACTIVE_KEY)
  } catch {
    /* nothing to forget */
  }
}

/** The id of this user's interview still running in this browser, or null. */
export function activeInterviewId(userId) {
  try {
    const saved = JSON.parse(localStorage.getItem(ACTIVE_KEY) || 'null')
    if (saved && saved.userId !== userId) return null // someone else's, on a shared computer
    if (saved && new Date(saved.deadline).getTime() + GRACE_MS > Date.now()) return saved.id
    if (saved) forgetActiveInterview()
  } catch {
    /* unreadable: ignore */
  }
  return null
}
