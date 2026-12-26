/** Browser speech APIs are optional. Text chat remains available everywhere. */
export interface RecognitionResult {
  readonly results: ArrayLike<ArrayLike<{ transcript: string }>>
}

export interface BrowserRecognition {
  lang: string
  continuous: boolean
  interimResults: boolean
  onresult: ((event: RecognitionResult) => void) | null
  onerror: ((event: { error: string }) => void) | null
  onend: (() => void) | null
  start(): void
  stop(): void
}

export type SpeechPreference = 'auto' | 'en-IN' | 'hi-IN'
export type SpeechLocale = Exclude<SpeechPreference, 'auto'>

interface SpeechWindow extends Window {
  SpeechRecognition?: new () => BrowserRecognition
  webkitSpeechRecognition?: new () => BrowserRecognition
}

export function recognitionClass(): (new () => BrowserRecognition) | undefined {
  if (typeof window === 'undefined') return undefined
  const browser = window as SpeechWindow
  return browser.SpeechRecognition ?? browser.webkitSpeechRecognition
}

/** Start in the browser's locale; refine Auto after hearing the first transcript. */
export function initialSpeechLocale(browserLocale: string): SpeechLocale {
  return browserLocale.toLowerCase().startsWith('hi') ? 'hi-IN' : 'en-IN'
}

const HINDI_TRANSCRIPT_HINTS = new Set([
  'aap',
  'aur',
  'bhai',
  'chahiye',
  'haan',
  'hain',
  'hai',
  'kahan',
  'kar',
  'karo',
  'kardo',
  'karna',
  'khana',
  'kitna',
  'kuch',
  'mera',
  'mere',
  'meri',
  'mujhe',
  'mein',
  'nahi',
  'nahin',
  'paisa',
  'rupaye',
  'thoda',
])

/** Hindi script or common Hindi words identify the locale for the next capture. */
export function detectSpeechLocale(transcript: string): SpeechLocale {
  if (/[\u0900-\u097f]/.test(transcript)) return 'hi-IN'
  const words = transcript.toLowerCase().match(/[a-z]+/g) ?? []
  return words.some((word) => HINDI_TRANSCRIPT_HINTS.has(word)) ? 'hi-IN' : 'en-IN'
}

/** Credentials and internal tool data must never be spoken. */
export function speakable(text: string): boolean {
  return !/(?:Bearer\s+\S+|gsk_[A-Za-z0-9]+|eyJ[A-Za-z0-9_-]{30,}|tool[_ -]?(?:call|input|output)|system prompt|api[_ -]?key|access[_ -]?token|confirmation[_ -]?id|password)/i.test(
    text,
  )
}
