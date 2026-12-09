import { useEffect, useRef, useState } from 'react'
import type { Message, Source } from '../types'

interface Props {
  messages: Message[]
  loading: boolean
  onSend: (text: string) => void
  onOpenSources: (sources: Source[]) => void
}

const SUGGESTIONS = [
  'Come funziona il monte ore?',
  "Come si richiede un'assenza?",
  'Chi può vedere il carico del team?',
]

export function ChatView({ messages, loading, onSend, onOpenSources }: Props) {
  const [input, setInput] = useState('')
  const hasMessages = messages.length > 0
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight })
  }, [messages, loading])

  function submit(text: string) {
    const value = text.trim()
    if (!value || loading) return
    onSend(value)
    setInput('')
  }

  return (
    <main className="flex min-w-0 flex-1 flex-col">
      <div className="flex shrink-0 items-center justify-between border-b border-edge px-4 py-4 md:px-8">
        <h1 className="font-display text-base font-semibold text-white md:text-lg">
          Chiedi al Gestionale Anitia
        </h1>
        <span className="rounded-full border border-edge px-3 py-1 text-xs text-muted">
          RAG
        </span>
      </div>

      <div ref={scrollRef} className="flex-1 overflow-y-auto px-4 py-6 md:px-8">
        {!hasMessages ? (
          <div className="mx-auto max-w-xl">
            <h2 className="font-display text-4xl font-semibold tracking-tight text-white md:text-5xl">
              Cosa vuoi sapere<span className="text-lime">?</span>
            </h2>
            <p className="mt-4 text-sm text-muted md:text-base">
              Scrivi una domanda o parti da un suggerimento. Ogni risposta
              arriva con le fonti da cui è stata costruita.
            </p>
            <div className="mt-6 flex flex-wrap gap-2">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => submit(s)}
                  className="rounded-full border border-edge px-4 py-2 text-left text-sm text-lede transition hover:border-lime/60 hover:text-white"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="mx-auto flex max-w-2xl flex-col gap-4">
            {messages.map((m, i) => (
              <div
                key={i}
                className={m.role === 'user' ? 'flex justify-end' : 'flex justify-start'}
              >
                <div
                  className={
                    m.role === 'user'
                      ? 'max-w-[85%] rounded-2xl rounded-br-sm bg-lime px-4 py-2.5 text-sm font-medium text-ink'
                      : 'max-w-[85%] rounded-2xl rounded-bl-sm border border-edge bg-panel px-4 py-3 text-sm text-lede'
                  }
                >
                  <p className="whitespace-pre-wrap">{m.content}</p>
                  {m.role === 'assistant' && m.sources && m.sources.length > 0 && (
                    <button
                      type="button"
                      onClick={() => onOpenSources(m.sources!)}
                      className="mt-2 text-xs text-lime hover:underline lg:hidden"
                    >
                      {m.sources.length} fonti
                    </button>
                  )}
                </div>
              </div>
            ))}
            {loading && (
              <div className="flex justify-start">
                <div className="rounded-2xl rounded-bl-sm border border-edge bg-panel px-4 py-3 text-sm text-muted">
                  Sto cercando nella knowledge base…
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault()
          submit(input)
        }}
        className="flex shrink-0 items-center gap-2 border-t border-edge px-4 py-4 md:px-8"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Scrivi la tua domanda..."
          className="flex-1 rounded-full border border-edge bg-panel px-4 py-3 text-sm text-lede placeholder:text-muted focus:border-lime/60 focus:outline-none"
        />
        <button
          type="submit"
          disabled={loading}
          className="grid h-11 w-11 shrink-0 place-items-center rounded-full bg-lime text-ink transition disabled:opacity-50"
          aria-label="Invia"
        >
          <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 19V5M5 12l7-7 7 7" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </button>
      </form>
    </main>
  )
}
