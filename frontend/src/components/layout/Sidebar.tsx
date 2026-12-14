import type { ConnectionState } from '../../hooks/useApiStatus'

export type View = 'dashboard' | 'section3' | 'section4' | 'section5' | 'section6' | 'section7'

interface SidebarProps {
  view: View
  connection: ConnectionState
  version: string | null
  onNavigate: (view: View) => void
  onRetry: () => void
}

const STATUS_TEXT: Record<ConnectionState, string> = {
  checking: 'Connecting to server...',
  online: 'Server connected',
  offline: 'Server offline',
}

const NAV_ITEMS: { id: View; label: string }[] = [
  { id: 'dashboard', label: 'Dashboard' },
  { id: 'section3', label: 'Section 3' },
  { id: 'section4', label: 'Section 4' },
  { id: 'section5', label: 'Section 5' },
  { id: 'section6', label: 'Section 6' },
  { id: 'section7', label: 'Section 7' },
]

export function Sidebar({ view, connection, version, onNavigate, onRetry }: SidebarProps) {
  return (
    <aside className="sidebar">
      <div className="logo">
        <span className="logo__mark" aria-hidden="true">✿</span>
        <h2 className="logo__name">Pixy</h2>
      </div>

      <p className="menu-title">Workspace</p>

      <nav className="sidebar__nav" aria-label="Main">
        {NAV_ITEMS.map((item) => (
          <button
            key={item.id}
            type="button"
            className={`nav-item${view === item.id ? ' nav-item--active' : ''}`}
            aria-current={view === item.id ? 'page' : undefined}
            onClick={() => onNavigate(item.id)}
          >
            {item.label}
          </button>
        ))}
      </nav>

      <div className="sidebar__bottom">
        <div className={`status status--${connection}`} role="status" aria-live="polite">
          <span className="status__dot" aria-hidden="true" />
          <span>{STATUS_TEXT[connection]}</span>
          {connection === 'online' && version ? (
            <span className="status__version">v{version}</span>
          ) : null}
        </div>

        {connection === 'offline' ? (
          <button type="button" className="link-button" onClick={onRetry}>
            Try again
          </button>
        ) : null}

        <p className="sidebar__tag">Image processing</p>
        <span className="sidebar__made">Made with Pixy</span>
      </div>
    </aside>
  )
}