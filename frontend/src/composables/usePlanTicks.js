/**
 * When a solve ticks off a study-plan item (the server reports `plan_ticks`), say so — once per item.
 *   announcePlanTicks(response.plan_ticks)
 */
import { useToast } from './useToast'

export function announcePlanTicks(ticks) {
  if (!ticks?.length) return
  const toast = useToast()
  for (const tick of ticks) toast.success(`Study plan: “${tick.title}” ticked off — goal reached.`)
}
