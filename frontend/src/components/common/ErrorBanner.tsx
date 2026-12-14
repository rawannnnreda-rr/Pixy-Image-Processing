interface ErrorBannerProps {
  message: string
  onDismiss: () => void
}

export function ErrorBanner({ message, onDismiss }: ErrorBannerProps) {
  return (
    <div className="banner banner--error" role="alert">
      <span className="banner__icon" aria-hidden="true">
        !
      </span>
      <p className="banner__text">{message}</p>
      <button type="button" className="banner__close" onClick={onDismiss} aria-label="Dismiss message">
        ×
      </button>
    </div>
  )
}
