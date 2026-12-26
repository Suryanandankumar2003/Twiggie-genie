import PauseIcon from '@mui/icons-material/PauseOutlined'
import PlayIcon from '@mui/icons-material/PlayArrowOutlined'
import StopIcon from '@mui/icons-material/StopOutlined'
import IconButton from '@mui/material/IconButton'
import Stack from '@mui/material/Stack'
import { useEffect, useState } from 'react'

import { speakable } from './speech'

export default function SpeechControls({ text }: { text: string }) {
  const [state, setState] = useState<'idle' | 'playing' | 'paused'>('idle')
  const supported = typeof window !== 'undefined' && 'speechSynthesis' in window

  useEffect(
    () => () => {
      if (supported) window.speechSynthesis.cancel()
    },
    [supported, text],
  )

  if (!supported || !speakable(text)) return null

  function play() {
    if (state === 'paused') {
      window.speechSynthesis.resume()
      setState('playing')
      return
    }
    window.speechSynthesis.cancel()
    const utterance = new SpeechSynthesisUtterance(text)
    const hindi = /[\u0900-\u097f]/.test(text)
    utterance.lang = hindi ? 'hi-IN' : 'en-IN'
    const voice = window.speechSynthesis.getVoices().find((item) => item.lang === utterance.lang)
    if (voice) utterance.voice = voice
    utterance.onend = () => setState('idle')
    utterance.onerror = () => setState('idle')
    window.speechSynthesis.speak(utterance)
    setState('playing')
  }

  return (
    <Stack direction="row" spacing={0.5} aria-label="Read assistant response aloud">
      <IconButton
        size="small"
        aria-label={state === 'paused' ? 'Resume reading' : 'Play response'}
        onClick={play}
      >
        <PlayIcon fontSize="small" />
      </IconButton>
      <IconButton
        size="small"
        aria-label="Pause reading"
        disabled={state !== 'playing'}
        onClick={() => {
          window.speechSynthesis.pause()
          setState('paused')
        }}
      >
        <PauseIcon fontSize="small" />
      </IconButton>
      <IconButton
        size="small"
        aria-label="Stop reading"
        disabled={state === 'idle'}
        onClick={() => {
          window.speechSynthesis.cancel()
          setState('idle')
        }}
      >
        <StopIcon fontSize="small" />
      </IconButton>
    </Stack>
  )
}
