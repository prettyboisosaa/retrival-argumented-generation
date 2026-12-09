import { useEffect, useState } from 'react'
import { ChatView } from './components/ChatView'
import { Sidebar } from './components/Sidebar'
import { SourcesPanel } from './components/SourcesPanel'
import { TopNav } from './components/TopNav'
import type { Message, Source } from './types'

export default function App() {
  const [messages, setMessages] = useState<Message[]>([])
  const [loading, setLoading] = useState(false)
  const [filesOpen, setFilesOpen] = useState(false)
  const [sourcesOpen, setSourcesOpen] = useState(false)
  const [activeSources, setActiveSources] = useState<Source[]>([])
  const [chunkCount, setChunkCount] = useState<number | null>(null)

  useEffect(() => {
    fetch('/stats')
      .then((r) => r.json())
      .then((data) => setChunkCount(data.chunks))
      .catch(() => {})
  }, [])

  async function handleSend(question: string) {
    setMessages((prev) => [...prev, { role: 'user', content: question }])
    setLoading(true)

    try {
      const response = await fetch('/ask', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question }),
      })
      const data = await response.json()
      const sources: Source[] = data.sources ?? []
      setMessages((prev) => [...prev, { role: 'assistant', content: data.answer, sources }])
      setActiveSources(sources)
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: 'Errore di connessione al backend. Il server (python -m uvicorn app:app) è acceso?',
        },
      ])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex min-h-dvh flex-col bg-ambient lg:items-center lg:justify-center lg:p-10">
      <div className="flex h-dvh w-full flex-col overflow-hidden bg-ink text-lede lg:h-[calc(100vh-5rem)] lg:max-h-[880px] lg:w-[94vw] lg:max-w-6xl lg:rounded-[28px] lg:border lg:border-white/10 lg:shadow-[0_40px_100px_-25px_rgba(0,0,0,0.9)]">
        <TopNav onToggleFiles={() => setFilesOpen((v) => !v)} />

        <div className="flex min-h-0 flex-1">
          <Sidebar open={filesOpen} onClose={() => setFilesOpen(false)} chunkCount={chunkCount} />

          <ChatView
            messages={messages}
            loading={loading}
            onSend={handleSend}
            onOpenSources={(sources) => {
              setActiveSources(sources)
              setSourcesOpen(true)
            }}
          />

          <SourcesPanel
            open={sourcesOpen}
            onClose={() => setSourcesOpen(false)}
            sources={activeSources}
          />
        </div>
      </div>
    </div>
  )
}
