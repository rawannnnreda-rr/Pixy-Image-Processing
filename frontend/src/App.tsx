import { useCallback, useEffect, useRef, useState } from 'react'
import type { ChangeEvent } from 'react'

import { ACCEPT_ATTRIBUTE } from './config'
import * as pixy from './api/pixy'
import type { ProcessedImage } from './types/api'

import { Dashboard } from './components/layout/Dashboard'
import { Header } from './components/layout/Header'
import { Sidebar } from './components/layout/Sidebar'
import type { View } from './components/layout/Sidebar'

import { Section3 } from './components/sections/Section3'
import type { Section3Operation } from './components/sections/Section3'

import { Section4 } from './components/sections/Section4'
import type { Section4Operation } from './components/sections/Section4'

import { Section5 } from './components/sections/Section5'
import type { Section5Operation } from './components/sections/Section5'

import { Section6 } from './components/sections/Section6'
import { Section7 } from './components/sections/Section7'
import type { Section7Operation } from './components/sections/Section7'

import { useApiStatus } from './hooks/useApiStatus'
import { useImageEditor } from './hooks/useImageEditor'

import { validateFile } from './utils/image'
import './App.css'

export default function App() {
  const editor = useImageEditor()
  const server = useApiStatus()

  const [view, setView] = useState<View>('dashboard')
  const [uploadError, setUploadError] = useState<string | null>(null)

  const fileInput = useRef<HTMLInputElement>(null)

  const {
    loadFile,
    runOperation,
    undo,
    redo,
    reset,
    jumpTo,
    clear,
    errorCode,
  } = editor

  const { limits, retry } = server

  const openPicker = useCallback(() => {
    fileInput.current?.click()
  }, [])

  const handleFile = useCallback(
    async (file: File) => {
      const problem = validateFile(file, limits)

      if (problem) {
        setUploadError(problem)
        return
      }

      setUploadError(null)

      const opened = await loadFile(file)

      if (opened) {
        setView((currentView) =>
          currentView === 'section4' || currentView === 'section5' || currentView === 'section6' || currentView === 'section7'
            ? currentView
            : 'section3',
        )
      }
    },
    [limits, loadFile],
  )

  const handleInputChange = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    event.target.value = ''

    if (file) {
      void handleFile(file)
    }
  }

  const handleSection3Operation = useCallback(
    (
      operation: Section3Operation,
      width?: number,
      height?: number,
    ) => {
      const operations: Partial<
        Record<
          Section3Operation,
          (image: Blob, signal: AbortSignal) => Promise<ProcessedImage>
        >
      > = {
        'bgr-to-rgb': (image, signal) => pixy.bgrToRgb(image, signal),

        resize: (image, signal) =>
          pixy.section3Resize(image, width ?? 340, height ?? 200, signal),

        rotate: (image, signal) => pixy.section3Rotate(image, signal),

        grayscale: (image, signal) => pixy.section3Grayscale(image, signal),

        binary: (image, signal) => pixy.section3Binary(image, signal),
      }

      if (operation === 'open-cv2' || operation === 'open-pil') {
        jumpTo(0)
        return
      }

      const selectedOperation = operations[operation]

      if (selectedOperation) {
        const labels: Record<string, string> = {
          'bgr-to-rgb': 'BGR to RGB',
          resize: 'Resize Image',
          rotate: 'Rotate 90 Counterclockwise',
          grayscale: 'Convert to Grayscale',
          binary: 'Convert to Binary',
        }

        void runOperation(labels[operation], selectedOperation)
      }
    },
    [jumpTo, runOperation],
  )

  // Section 4 Operations
  const handleSection4Operation = useCallback(
    (
      operation: Section4Operation,
      values?: {
        x?: number
        y?: number
        width?: number
        height?: number
        scale?: number
        levels?: number
      },
    ) => {
      const operations: Record<
        Section4Operation,
        (image: Blob, signal: AbortSignal) => Promise<ProcessedImage>
      > = {
        crop: (image, signal) => {
          if (
            values?.x === undefined ||
            values?.y === undefined ||
            values?.width === undefined ||
            values?.height === undefined
          ) {
            throw new Error('Please select an area to crop.')
          }

          return pixy.section4Crop(
            image,
            values.x,
            values.y,
            values.width,
            values.height,
            signal,
          )
        },

        resize: (image, signal) => {
          if (!values?.width || !values?.height) {
            throw new Error('Please enter valid width and height.')
          }

          return pixy.section4Resize(
            image,
            values.width,
            values.height,
            signal,
          )
        },

        rescale: (image, signal) =>
          pixy.section4Rescale(
            image,
            values?.scale ?? 0.5,
            signal,
          ),

        quantize: (image, signal) =>
          pixy.section4Quantize(
            image,
            values?.levels ?? 16,
            signal,
          ),
      }

      const labels: Record<Section4Operation, string> = {
        crop: 'Section 4 Crop',
        resize: 'Section 4 Resize',
        rescale: 'Section 4 Rescale',
        quantize: 'Section 4 Quantization',
      }

      void runOperation(labels[operation], operations[operation])
    },
    [runOperation],
  )

  const handleSection5Operation = useCallback(
    (operation: Section5Operation) => {
      const operations: Record<
        Section5Operation,
        (image: Blob, signal: AbortSignal) => Promise<ProcessedImage>
      > = {
        cmy: (image, signal) => pixy.section5CMY(image, signal),
        cmyk: (image, signal) => pixy.section5CMYK(image, signal),
        hsv: (image, signal) => pixy.section5HSV(image, signal),
      }

      const labels: Record<Section5Operation, string> = {
        cmy: 'Section 5 CMY',
        cmyk: 'Section 5 CMYK',
        hsv: 'Section 5 HSV',
      }

      void runOperation(labels[operation], operations[operation])
    },
    [runOperation],
  )

  const handleSection6Operation = useCallback(() => {
    void runOperation(
      'Section 6 DCT',
      (image, signal) => pixy.section6DCT(image, signal),
    )
  }, [runOperation])

  const handleSection7Operation = useCallback(
    (operation: Section7Operation) => {
      const operations: Record<
        Section7Operation,
        (image: Blob, signal: AbortSignal) => Promise<ProcessedImage>
      > = {
        dwt: (image, signal) => pixy.section7DWT(image, signal),
        multilevel: (image, signal) =>
          pixy.section7MultiLevel(image, signal),
      }

      const labels: Record<Section7Operation, string> = {
        dwt: 'Section 7 DWT',
        multilevel: 'Section 7 Multi-Level DWT',
      }

      void runOperation(labels[operation], operations[operation])
    },
    [runOperation],
  )
  const handleClose = useCallback(() => {
    clear()
    setUploadError(null)
    setView('dashboard')
  }, [clear])

  useEffect(() => {
    if (errorCode === 'network_error') {
      retry()
    }
  }, [errorCode, retry])

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (
        (view !== 'section3' &&
          view !== 'section4' &&
          view !== 'section5' &&
          view !== 'section6' &&
          view !== 'section7') ||
        !(event.ctrlKey || event.metaKey)
      ) {
        return
      }

      const target = event.target as HTMLElement | null

      if (
        target &&
        (
          target.tagName === 'TEXTAREA' ||
          (
            target.tagName === 'INPUT' &&
            (target as HTMLInputElement).type !== 'range'
          )
        )
      ) {
        return
      }

      const key = event.key.toLowerCase()

      if (key === 'z' && !event.shiftKey) {
        event.preventDefault()
        undo()
      } else if (key === 'y' || (key === 'z' && event.shiftKey)) {
        event.preventDefault()
        redo()
      }
    }

    window.addEventListener('keydown', onKey)

    return () => {
      window.removeEventListener('keydown', onKey)
    }
  }, [view, undo, redo])

  const hasImage = Boolean(editor.current)

  return (
    <div className="app-shell">
      <Sidebar
        view={view}
        connection={server.state}
        version={server.health?.version ?? null}
        onNavigate={setView}
        onRetry={server.retry}
      />

      <main className="main">
        <Header
          view={view}
          imageName={editor.source?.name ?? null}
        />

        {server.state === 'offline' ? (
          <div className="banner banner--warning" role="alert">
            <span className="banner__icon" aria-hidden="true">
              !
            </span>

            <p className="banner__text">
              The Pixy server is not reachable. Start the backend with:
              <code>uvicorn main:app --reload</code>
              Then press Try again in the sidebar.
            </p>
          </div>
        ) : null}

        {view === 'dashboard' && (
          <Dashboard
            maxBytes={limits.max_upload_bytes}
            uploadError={uploadError ?? editor.error}
            hasImage={hasImage}
            imageName={editor.source?.name ?? null}
            onBrowse={openPicker}
            onFile={(file) => void handleFile(file)}
            onContinue={() => setView('section3')}
          />
        )}

        {view === 'section3' && (
          <Section3
            maxBytes={limits.max_upload_bytes}
            error={uploadError ?? editor.error}
            imageUrl={editor.current?.url ?? null}
            imageName={editor.source?.name ?? null}
            busyLabel={editor.busyLabel}
            original={editor.original ?? null}
            current={editor.current ?? null}
            onBrowse={openPicker}
            onFile={(file) => void handleFile(file)}
            onRunOperation={handleSection3Operation}
          />
        )}

        {view === 'section4' && (
          <Section4
            maxBytes={limits.max_upload_bytes}
            error={uploadError ?? editor.error}
            imageUrl={editor.current?.url ?? null}
            imageName={editor.source?.name ?? null}
            busyLabel={editor.busyLabel}
            original={editor.original ?? null}
            current={editor.current ?? null}
            onBrowse={openPicker}
            onFile={(file) => void handleFile(file)}
            onRunOperation={handleSection4Operation}
          />
        )}

        {view === 'section5' && (
          <Section5
            maxBytes={limits.max_upload_bytes}
            error={uploadError ?? editor.error}
            imageUrl={editor.current?.url ?? null}
            imageName={editor.source?.name ?? null}
            busyLabel={editor.busyLabel}
            original={editor.original ?? null}
            current={editor.current ?? null}
            onBrowse={openPicker}
            onFile={(file) => void handleFile(file)}
            onRunOperation={handleSection5Operation}
          />
        )}

        {view === 'section6' && (
          <Section6
            maxBytes={limits.max_upload_bytes}
            error={uploadError ?? editor.error}
            imageUrl={editor.current?.url ?? null}
            imageName={editor.source?.name ?? null}
            busyLabel={editor.busyLabel}
            original={editor.original ?? null}
            current={editor.current ?? null}
            onBrowse={openPicker}
            onFile={(file) => void handleFile(file)}
            onRunOperation={handleSection6Operation}
          />
        )}

        {view === 'section7' && (
          <Section7
            maxBytes={limits.max_upload_bytes}
            error={uploadError ?? editor.error}
            imageUrl={editor.current?.url ?? null}
            imageName={editor.source?.name ?? null}
            busyLabel={editor.busyLabel}
            original={editor.original ?? null}
            current={editor.current ?? null}
            onBrowse={openPicker}
            onFile={(file) => void handleFile(file)}
            onRunOperation={handleSection7Operation}
          />
        )}
        {view !== 'dashboard' &&
          view !== 'section3' &&
          view !== 'section4' &&
          view !== 'section5' &&
          view !== 'section6' &&
          view !== 'section7' && (
            <section className="section">
              <div className="section__heading">
                <h2>{String(view).replace('section', 'Section ')}</h2>
                <p>
                  This workspace is ready for the practical content
                  of this section.
                </p>
              </div>
            </section>
          )}

        {editor.current && (
          view === 'section3' ||
          view === 'section4' ||
          view === 'section5' ||
          view === 'section6' ||
          view === 'section7'
        ) && (
          <div className="section3__history">
            <button
              type="button"
              disabled={!editor.canUndo}
              onClick={undo}
            >
              Undo
            </button>

            <button
              type="button"
              disabled={!editor.canRedo}
              onClick={redo}
            >
              Redo
            </button>

            <button
              type="button"
              disabled={Boolean(editor.busyLabel)}
              onClick={reset}
            >
              Reset
            </button>

            <button
              type="button"
              disabled={Boolean(editor.busyLabel)}
              onClick={handleClose}
            >
              Close Image
            </button>
          </div>
        )}
      </main>

      <input
        ref={fileInput}
        type="file"
        accept={ACCEPT_ATTRIBUTE}
        hidden
        onChange={handleInputChange}
      />
    </div>
  )
}


