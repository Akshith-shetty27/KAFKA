/**
 * The guided tour's on/off switch, shared by the app shell (which shows it) and
 * Settings ("Take the tour again"). The tour itself is components/tour/ProductTour.vue.
 */
import { ref } from 'vue'

export const tourActive = ref(false)

export function startTour() {
  tourActive.value = true
}

export function stopTour() {
  tourActive.value = false
}
