<script setup>
/**
 * The confirmation dialog behind confirmDialog() (composables/useConfirm.js): KAFKA's own
 * look in every theme. Focus moves into it (to "Cancel" for destructive questions, so Enter
 * never deletes by accident), Tab stays inside, Esc or a click outside cancels, and focus
 * returns to where it was.
 */
import { nextTick, ref, watch } from 'vue'

import { confirmState, settleConfirm } from '@/composables/useConfirm'

const cancelButton = ref(null)
const confirmButton = ref(null)
let returnFocus = null

watch(
  () => confirmState.open,
  async (open) => {
    if (open) {
      returnFocus = document.activeElement
      await nextTick()
      ;(confirmState.tone === 'danger' ? cancelButton.value : confirmButton.value)?.focus()
    } else {
      returnFocus?.focus?.()
    }
  },
)

function onKeydown(event) {
  if (event.key === 'Escape') {
    event.preventDefault()
    settleConfirm(false)
  } else if (event.key === 'Tab') {
    // keep focus inside the two buttons
    const buttons = [cancelButton.value, confirmButton.value]
    const index = buttons.indexOf(document.activeElement)
    event.preventDefault()
    buttons[(index + (event.shiftKey ? -1 : 1) + buttons.length) % buttons.length]?.focus()
  }
}
</script>

<template>
  <Teleport to="body">
    <Transition enter-active-class="transition duration-200" enter-from-class="opacity-0" leave-active-class="transition duration-150" leave-to-class="opacity-0">
      <div
        v-if="confirmState.open"
        class="fixed inset-0 z-[70] grid place-items-center bg-black/60 p-4 backdrop-blur-[2px]"
        @click.self="settleConfirm(false)"
        @keydown="onKeydown"
      >
        <section
          role="alertdialog"
          aria-modal="true"
          aria-labelledby="k-confirm-title"
          aria-describedby="k-confirm-message"
          class="k-confirm-card w-full max-w-md border border-rule bg-canvas p-6 shadow-elevated sm:p-8"
        >
          <div class="flex items-center gap-3">
            <span class="k-display text-xl leading-none normal-case">KAFKA<span class="text-accent">.</span></span>
          </div>
          <h2 id="k-confirm-title" class="k-display mt-5 text-2xl leading-tight normal-case tracking-[-0.02em]">
            {{ confirmState.title }}
          </h2>
          <p id="k-confirm-message" class="mt-3 leading-relaxed text-muted">{{ confirmState.message }}</p>
          <div class="mt-8 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
            <button
              ref="cancelButton"
              type="button"
              class="k-label inline-flex min-h-11 items-center justify-center border border-rule px-5 text-[11px] hover:border-fg"
              @click="settleConfirm(false)"
            >
              {{ confirmState.cancelLabel }}
            </button>
            <button
              ref="confirmButton"
              type="button"
              class="k-label inline-flex min-h-11 items-center justify-center px-5 text-[11px] transition-[filter] hover:brightness-95"
              :class="confirmState.tone === 'danger' ? 'bg-danger text-white' : 'bg-accent text-on-accent'"
              @click="settleConfirm(true)"
            >
              {{ confirmState.confirmLabel }}
            </button>
          </div>
        </section>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.k-confirm-card {
  animation: k-confirm-in 0.28s cubic-bezier(0.2, 0.9, 0.3, 1.15) both;
}
@keyframes k-confirm-in {
  from { opacity: 0; transform: translateY(10px) scale(0.97); }
}
</style>
