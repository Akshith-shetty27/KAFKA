/**
 * KAFKA's own confirmation dialog, instead of the browser's "localhost says…" pop-up.
 *
 *   if (await confirmDialog({ title: 'Delete this plan?', message: '…', confirmLabel: 'Delete', tone: 'danger' })) …
 *
 * Resolves true (confirmed) or false (cancelled, Esc, or a click outside). One dialog at a time;
 * it's drawn by <KConfirmDialog /> in App.vue, above everything — including full-screen interviews.
 */
import { reactive } from 'vue'

export const confirmState = reactive({
  open: false,
  title: '',
  message: '',
  confirmLabel: 'Continue',
  cancelLabel: 'Cancel',
  tone: 'accent', // 'accent' | 'danger'
  resolve: null,
})

export function confirmDialog(options) {
  confirmState.resolve?.(false) // a newer question replaces an unanswered one
  return new Promise((resolve) => {
    Object.assign(confirmState, {
      title: '',
      message: '',
      confirmLabel: 'Continue',
      cancelLabel: 'Cancel',
      tone: 'accent',
      ...options,
      open: true,
      resolve,
    })
  })
}

export function settleConfirm(answer) {
  const resolve = confirmState.resolve
  confirmState.open = false
  confirmState.resolve = null
  resolve?.(answer)
}
