/**
 * Help the browser remember sign-ins, so students don't retype their details.
 *
 * - The last email used on this device is kept in localStorage and pre-filled on the
 *   sign-in page (only the email — never the password).
 * - After a successful sign-in or sign-up, browsers with the Credential Management API
 *   (Chrome, Edge) are handed the email and password, so their password manager reliably
 *   offers to save them; next time it fills them in with one tap / fingerprint / Face ID.
 *   Other browsers (Safari, Firefox) detect the form themselves from its autocomplete tags.
 */
const EMAIL_KEY = 'kafka:last-email'

export function lastEmail() {
  try {
    return localStorage.getItem(EMAIL_KEY) ?? ''
  } catch {
    return '' // storage blocked (private mode): nothing to pre-fill
  }
}

export function rememberSignIn({ email, password, name }) {
  try {
    localStorage.setItem(EMAIL_KEY, email)
  } catch {
    /* storage blocked: the email just isn't pre-filled next time */
  }
  if (!('PasswordCredential' in window) || !navigator.credentials?.store) return
  try {
    // Fire and forget: the browser shows its own "Save password?" prompt (or stays quiet if saved).
    navigator.credentials.store(new window.PasswordCredential({ id: email, password, name: name || email })).catch(() => {})
  } catch {
    /* not allowed here (e.g. insecure context): the form's autocomplete tags still help */
  }
}
