import type { Source } from '../types'

interface Props {
  open: boolean
  onClose: () => void
  sources: Source[]
}

export function SourcesPanel({ open, onClose, sources }: Props) {
  return (
    <>
      {open && (
        <div className="fixed inset-0 z-30 bg-black/60 lg:hidden" onClick={onClose} />
      )}

      <aside
        className={`fixed inset-y-0 right-0 z-40 w-80 max-w-[85vw] overflow-y-auto border-l border-edge bg-panel p-5 transition-transform duration-200 lg:static lg:z-auto lg:w-72 lg:max-w-none lg:translate-x-0 lg:bg-transparent ${
          open ? 'translate-x-0' : 'translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between">
          <p className="text-xs font-medium tracking-widest text-muted uppercase">Fonti</p>
          <button onClick={onClose} className="text-muted lg:hidden" aria-label="Chiudi pannello fonti">
            ✕
          </button>
        </div>

        {sources.length === 0 ? (
          <p className="mt-4 text-sm text-muted">
            I frammenti usati per rispondere compaiono qui, con la distanza
            semantica dalla domanda: più è bassa, più il frammento è
            pertinente.
          </p>
        ) : (
          <ul className="mt-4 space-y-3">
            {sources.map((s, i) => (
              <li key={i} className="rounded-lg border border-edge p-3 text-sm">
                <span className="text-xs font-medium text-lime">
                  distanza {s.distance.toFixed(2)}
                </span>
                <p className="mt-1 line-clamp-5 text-xs text-muted whitespace-pre-wrap">
                  {s.document}
                </p>
              </li>
            ))}
          </ul>
        )}
      </aside>
    </>
  )
}
