import { act, fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import Composer from '../../src/features/genie/Composer'
import { detectSpeechLocale, initialSpeechLocale, speakable } from '../../src/features/genie/speech'

describe('browser voice', () => {
  it('keeps recognition editable and requires a separate Send action', () => {
    const instances: Recognition[] = []
    class Recognition {
      lang = ''
      continuous = false
      interimResults = false
      onresult: null | ((event: { results: [{ transcript: string }][] }) => void) = null
      onerror = null
      onend: (() => void) | null = null
      start() {
        instances.push(this)
      }
      stop() {
        /* optional browser cleanup */
      }
    }
    vi.stubGlobal('SpeechRecognition', Recognition)
    const send = vi.fn()
    render(<Composer label="Ask" waiting={false} onSend={send} />)
    expect(screen.getByRole('combobox', { name: 'Voice' })).toHaveTextContent('Auto')
    fireEvent.click(screen.getByRole('button', { name: 'Use microphone' }))
    expect(instances).toHaveLength(1)
    expect(instances[0].lang).toBe('en-IN')
    act(() => instances[0].onresult?.({ results: [[{ transcript: 'Bhai spicy khana' }]] }))
    expect(screen.getByRole('textbox', { name: 'Ask' })).toHaveValue('Bhai spicy khana')
    expect(send).not.toHaveBeenCalled()
    act(() => instances[0].onend?.())
    fireEvent.click(screen.getByRole('button', { name: 'Use microphone' }))
    expect(instances[1].lang).toBe('hi-IN')
    fireEvent.change(screen.getByRole('textbox', { name: 'Ask' }), {
      target: { value: 'Bhai veg khana' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Send' }))
    expect(send).toHaveBeenCalledWith('Bhai veg khana')
  })

  it('keeps text input when microphone start is denied', () => {
    class DeniedRecognition {
      lang = ''
      continuous = false
      interimResults = false
      onresult = null
      onerror = null
      onend = null
      start() {
        throw new Error('denied')
      }
      stop() {
        /* nothing started */
      }
    }
    vi.stubGlobal('SpeechRecognition', DeniedRecognition)
    render(<Composer label="Ask" waiting={false} onSend={vi.fn()} />)
    fireEvent.click(screen.getByRole('button', { name: 'Use microphone' }))
    expect(screen.getByRole('alert')).toHaveTextContent('You can type instead')
    expect(screen.getByRole('textbox', { name: 'Ask' })).toBeEnabled()
  })

  it('refuses to read credentials or internal tool traces aloud', () => {
    expect(speakable('Your order is preparing.')).toBe(true)
    expect(speakable('Bearer abc123')).toBe(false)
    expect(speakable('tool_call: place_order')).toBe(false)
    expect(speakable('gsk_secret123')).toBe(false)
  })

  it('chooses the browser language first and then follows the recognized voice', () => {
    expect(initialSpeechLocale('hi-IN')).toBe('hi-IN')
    expect(initialSpeechLocale('en-US')).toBe('en-IN')
    expect(detectSpeechLocale('मुझे डोसा चाहिए')).toBe('hi-IN')
    expect(detectSpeechLocale('Bhai kuch spicy suggest karo')).toBe('hi-IN')
    expect(detectSpeechLocale('Mera order kahan hai')).toBe('hi-IN')
    expect(detectSpeechLocale('Suggest a spicy dosa')).toBe('en-IN')
  })
})
