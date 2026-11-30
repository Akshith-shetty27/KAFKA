/**
 * The interviewer's voice.
 *
 * First choice: a natural voice from the server (Groq Orpheus — Diana, Hannah
 * or Autumn), fetched per question as audio and played here. If that isn't
 * available (offline provider, the free daily limit, network trouble) or the
 * student picks "Device voice", the browser's own speech synthesis reads the
 * text instead, preferring natural-sounding female voices. The chosen voice
 * and the mute switch are remembered in this browser.
 */
import { onBeforeUnmount, ref } from 'vue'

import { http } from '@/services/http'

const MUTE_KEY = 'kafka:interview-muted'
const VOICE_KEY = 'kafka:interview-voice'
export const DEVICE_VOICE = 'device'

function read(key) {
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}
function write(key, value) {
  try {
    localStorage.setItem(key, value)
  } catch {
    /* not remembered */
  }
}

/** "Explain `ACID` with **an example**:\n```sql …```" → "Explain ACID with an example:" */
export function speakable(markdown) {
  return (markdown || '')
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/^#+\s*/gm, '')
    .replace(/[`*_>#|]/g, '')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, 900)
}

// Device voices, best first: neural female voices (Edge, Windows), Google's female voices
// (Chrome), then good macOS/iOS voices. Novelty voices (Grandma, Bubbles…) and male voices never.
const RANKED = [
  /Microsoft (Aria|Jenny|Ava|Emma|Sonia|Libby|Natasha|Neerja|Clara|Michelle).*(Natural|Online)/i,
  /Google UK English Female/i,
  /Google US English/i,
  /\b(Samantha|Ava|Allison|Susan|Zoe|Nicky)\b/i,
  /\b(Moira|Tessa|Karen|Serena|Victoria|Kate|Fiona|Veena|Zira)\b/i,
  /Microsoft (Aria|Jenny|Zira|Hazel|Heera)/i,
]

function deviceVoice() {
  const english = window.speechSynthesis.getVoices().filter((v) => v.lang?.toLowerCase().startsWith('en'))
  for (const pattern of RANKED) {
    const match = english.find((v) => pattern.test(v.name))
    if (match) return match
  }
  return null // let the browser use its default rather than guess a novelty or male voice
}

export function useSpeech() {
  const deviceSupported = typeof window !== 'undefined' && 'speechSynthesis' in window
  const muted = ref(read(MUTE_KEY) === '1')
  const voice = ref(read(VOICE_KEY) || '')
  const speaking = ref(false)
  const usingFallback = ref(false)

  let audio = null
  let token = 0 // the latest request wins; older ones are ignored when they finish
  const cache = new Map() // url → object URL, so "Repeat" doesn't download again

  function stop() {
    token += 1
    if (audio) {
      audio.pause()
      audio = null
    }
    if (deviceSupported) window.speechSynthesis.cancel()
    speaking.value = false
  }

  function speakDevice(text) {
    if (!deviceSupported || !text) return
    const utterance = new SpeechSynthesisUtterance(speakable(text))
    const chosen = deviceVoice()
    if (chosen) utterance.voice = chosen
    utterance.rate = 1
    utterance.onstart = () => (speaking.value = true)
    utterance.onend = utterance.onerror = () => (speaking.value = false)
    window.speechSynthesis.speak(utterance)
  }

  /**
   * Read a question aloud.
   * { url } — the server's speech endpoint for this question (or null); voices — the server's voices ([] = none);
   * text — what the device voice reads if the server's voice isn't used.
   */
  async function speak({ url, voices = [], text }) {
    stop()
    if (muted.value) return
    const mine = token
    const name = voice.value === DEVICE_VOICE ? DEVICE_VOICE : voices.includes(voice.value) ? voice.value : voices[0]
    if (url && name && name !== DEVICE_VOICE) {
      try {
        const key = `${url}|${name}`
        let src = cache.get(key)
        if (!src) {
          const { data } = await http.get(url, { params: { voice: name }, responseType: 'blob', timeout: 20000 })
          src = URL.createObjectURL(data)
          cache.set(key, src)
        }
        if (mine !== token) return // something else started meanwhile
        audio = new Audio(src)
        audio.onplay = () => (speaking.value = true)
        audio.onended = audio.onpause = () => (speaking.value = false)
        await audio.play()
        usingFallback.value = false
        return
      } catch (err) {
        if (mine !== token) return
        if (err?.name === 'NotAllowedError') return // the browser wants a click first; "Repeat" will work
        usingFallback.value = true // limit reached or offline: the device's voice takes over
      }
    }
    speakDevice(text)
  }

  function setVoice(value) {
    voice.value = value
    write(VOICE_KEY, value)
  }

  function toggleMute() {
    muted.value = !muted.value
    write(MUTE_KEY, muted.value ? '1' : '0')
    if (muted.value) stop()
  }

  onBeforeUnmount(() => {
    stop()
    cache.forEach((src) => URL.revokeObjectURL(src))
  })

  return { muted, voice, speaking, usingFallback, deviceSupported, speak, stop, setVoice, toggleMute }
}
