/**
 * Records a voice answer from the microphone (MediaRecorder) and hands back
 * one compressed audio Blob. Nothing is uploaded here — the caller sends the
 * Blob for transcription.
 *
 *   const rec = useRecorder({ maxSeconds: 180 })
 *   await rec.start()           // asks for mic permission the first time
 *   const { blob, extension } = await rec.stop()
 *
 * Stops on its own at `maxSeconds`; `onAutoStop` then receives the result.
 * The mic is released (its indicator goes off) as soon as recording stops,
 * and when the component using it unmounts.
 */
import { computed, onBeforeUnmount, ref } from 'vue'

// First type the browser can record wins: Chrome/Firefox → webm/opus, Safari → mp4.
const TYPES = [
  ['audio/webm;codecs=opus', 'webm'],
  ['audio/webm', 'webm'],
  ['audio/mp4', 'mp4'],
  ['audio/ogg;codecs=opus', 'ogg'],
]

export function useRecorder({ maxSeconds = 180, onAutoStop } = {}) {
  const supported =
    typeof window !== 'undefined' && Boolean(navigator.mediaDevices?.getUserMedia) && typeof window.MediaRecorder !== 'undefined'
  const recording = ref(false)
  const seconds = ref(0)
  const error = ref(null)
  const remaining = computed(() => Math.max(0, maxSeconds - seconds.value))

  let recorder = null
  let stream = null
  let chunks = []
  let timer = null
  let extension = 'webm'
  let finish = null // resolves the pending stop()

  function release() {
    clearInterval(timer)
    timer = null
    stream?.getTracks().forEach((t) => t.stop())
    stream = null
    recording.value = false
  }

  async function start() {
    error.value = null
    if (!supported) {
      error.value = "This browser can't record audio."
      return false
    }
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } })
    } catch (err) {
      error.value =
        err?.name === 'NotAllowedError'
          ? 'Microphone access was blocked. Allow it in your browser’s site settings and try again.'
          : 'No microphone was found.'
      return false
    }
    const [mimeType, ext] = TYPES.find(([t]) => MediaRecorder.isTypeSupported?.(t)) ?? ['', 'webm']
    extension = ext
    chunks = []
    recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined)
    recorder.ondataavailable = (e) => e.data.size && chunks.push(e.data)
    recorder.onstop = () => {
      const blob = new Blob(chunks, { type: recorder.mimeType || mimeType || 'audio/webm' })
      release()
      finish?.({ blob, extension, seconds: seconds.value })
      finish = null
    }
    seconds.value = 0
    recorder.start(1000)
    recording.value = true
    timer = setInterval(() => {
      seconds.value += 1
      if (seconds.value >= maxSeconds) stop().then((r) => onAutoStop?.(r))
    }, 1000)
    return true
  }

  /** Stop and resolve with { blob, extension, seconds }; null if nothing was recording. */
  function stop() {
    if (!recorder || recorder.state === 'inactive') return Promise.resolve(null)
    clearInterval(timer)
    return new Promise((resolve) => {
      finish = resolve
      recorder.stop()
    })
  }

  /** Stop and throw the recording away. */
  function cancel() {
    finish = null
    if (recorder && recorder.state !== 'inactive') {
      recorder.onstop = null
      recorder.stop()
    }
    release()
  }

  onBeforeUnmount(cancel)

  return { supported, recording, seconds, remaining, error, start, stop, cancel }
}
