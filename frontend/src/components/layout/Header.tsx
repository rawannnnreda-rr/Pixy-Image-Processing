import type { View } from './Sidebar'

interface HeaderProps {
  view: View
  imageName: string | null
}

const PAGE_INFO: Record<View, { eyebrow: string; title: string; subtitle: string }> = {
  dashboard: {
    eyebrow: 'Welcome to Pixy',
    title: 'Image Processing Studio',
    subtitle: 'Explore image processing techniques with Pixy.',
  },
  section3: {
    eyebrow: 'Multimedia Lab',
    title: 'Section 3: Image Processing',
    subtitle: 'Open, read, display and process images.',
  },
  section4: {
    eyebrow: 'Multimedia Lab',
    title: 'Section 4',
    subtitle: 'Section 4 workspace.',
  },
  section5: {
    eyebrow: 'Multimedia Lab',
    title: 'Section 5',
    subtitle: 'Section 5 workspace.',
  },
  section6: {
    eyebrow: 'Multimedia Lab',
    title: 'Section 6',
    subtitle: 'Section 6 workspace.',
  },
  section7: {
    eyebrow: 'Multimedia Lab',
    title: 'Section 7',
    subtitle: 'Section 7 workspace.',
  },
}

export function Header({ view, imageName }: HeaderProps) {
  const page = PAGE_INFO[view]

  return (
    <header className="header">
      <div>
        <p className="header__eyebrow">{page.eyebrow}</p>
        <h1 className="header__title">
          {view === 'section3' && imageName ? imageName : page.title}
        </h1>
        <p className="header__subtitle">{page.subtitle}</p>
      </div>
      <div className="header__badge">✦ Creative Workspace</div>
    </header>
  )
}