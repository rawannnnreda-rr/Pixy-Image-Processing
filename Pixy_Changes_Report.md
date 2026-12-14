# Pixy - Changes Report

## 1. Summary
Pixy now has a modular FastAPI backend (settings, errors, image I/O, 13 processing services, thin routes) and a rebuilt
React + TypeScript studio in which **every visible control calls a real endpoint**. PNG transparency, RGB/BGR order and phone-photo
rotation are preserved. No runtime dependency changed (`requirements.txt` is identical), and no npm package was added.
The original baseline (Phase 0 state) was never modified; this version was built in a separate folder.

## 2. Files
### Changed (existing paths, new content)
- `backend/main.py`
- `frontend/src/App.css`
- `frontend/src/App.tsx`
- `frontend/src/index.css`
### Added (68)
- `backend/app/__init__.py`
- `backend/app/api/__init__.py`
- `backend/app/api/deps.py`
- `backend/app/api/handlers.py`
- `backend/app/api/pipeline.py`
- `backend/app/api/routes_adjust.py`
- `backend/app/api/routes_analysis.py`
- `backend/app/api/routes_export.py`
- `backend/app/api/routes_filters.py`
- `backend/app/api/routes_legacy.py`
- `backend/app/api/routes_system.py`
- `backend/app/api/routes_transform.py`
- `backend/app/config.py`
- `backend/app/errors.py`
- `backend/app/imaging/__init__.py`
- `backend/app/imaging/decode.py`
- `backend/app/imaging/encode.py`
- `backend/app/imaging/model.py`
- `backend/app/imaging/validation.py`
- `backend/app/main.py`
- `backend/app/schemas.py`
- `backend/app/services/__init__.py`
- `backend/app/services/adjust.py`
- `backend/app/services/analysis.py`
- `backend/app/services/common.py`
- `backend/app/services/filters.py`
- `backend/app/services/transform.py`
- `backend/scripts/smoke_test.py`
- `backend/tests/__init__.py`
- `backend/tests/factories.py`
- `backend/tests/test_adjust.py`
- `backend/tests/test_analysis.py`
- `backend/tests/test_api.py`
- `backend/tests/test_config.py`
- `backend/tests/test_filters.py`
- `backend/tests/test_imaging.py`
- `backend/tests/test_imports.py`
- `backend/tests/test_legacy_compat.py`
- `backend/tests/test_pipeline.py`
- `backend/tests/test_transform.py`
- `frontend/src/api/client.ts`
- `frontend/src/api/pixy.ts`
- `frontend/src/components/analysis/Histogram.tsx`
- `frontend/src/components/analysis/InfoPanel.tsx`
- `frontend/src/components/common/ErrorBanner.tsx`
- `frontend/src/components/common/Spinner.tsx`
- `frontend/src/components/editor/CompareView.tsx`
- `frontend/src/components/editor/ExportPanel.tsx`
- `frontend/src/components/editor/ImageStage.tsx`
- `frontend/src/components/editor/Toolbar.tsx`
- `frontend/src/components/editor/Workspace.tsx`
- `frontend/src/components/history/HistoryPanel.tsx`
- `frontend/src/components/layout/Dashboard.tsx`
- `frontend/src/components/layout/Header.tsx`
- `frontend/src/components/layout/Sidebar.tsx`
- `frontend/src/components/tools/ParamControls.tsx`
- `frontend/src/components/tools/ToolForm.tsx`
- `frontend/src/components/tools/ToolPanel.tsx`
- `frontend/src/components/upload/Dropzone.tsx`
- `frontend/src/config.ts`
- `frontend/src/hooks/useAnalysis.ts`
- `frontend/src/hooks/useApiStatus.ts`
- `frontend/src/hooks/useImageEditor.ts`
- `frontend/src/tools/definitions.ts`
- `frontend/src/types/api.ts`
- `frontend/src/types/tools.ts`
- `frontend/src/utils/format.ts`
- `frontend/src/utils/image.ts`
### Removed
- (none)
(The original `backend/main.py` still exists unchanged in `backend_backup/main.py`; `backend/image_processing.py` is untouched and is used by the
compatibility tests as the "answer key".)

## 3. Important changes
**Backend**
- `app/config.py`: settings from environment variables. `PIXY_CORS_ORIGINS` (comma-separated, trimmed, each origin validated). Default origins:
  `http://localhost:5173`, `http://localhost:5175`, `http://127.0.0.1:5173`, `http://127.0.0.1:5175`. `PIXY_ENV=production` refuses `*` and
  requires origins to be set explicitly. Also `PIXY_MAX_UPLOAD_MB`, `PIXY_MAX_PIXELS`, `PIXY_MAX_OUTPUT_SIDE`.
- `app/imaging`: Pillow reads and validates uploads (real format, size before decoding, EXIF rotation, palette/gray/16-bit/CMYK, MPO); the single
  RGB->BGR conversion lives here. Transparency is stored separately (`ImageData.alpha`) so colour operations cannot damage it. JPEG export paints
  transparent areas white.
- `app/services`: resize, rotate (any angle, clockwise positive, transparent corners), flip, crop, brightness, contrast, saturation, grayscale,
  threshold, gaussian/median blur, sharpen, edges (canny/sobel/laplacian), info, histogram. Interpolating operations use premultiplied alpha:
  a naive resize left edge-colour errors of 112-220 levels (dark halos); Pixy's stays within 0-2.
- API: `/api/v1/...` (see Swagger at `/docs`). Errors are always `{"detail": "...", "code": "..."}` (400/413/415/422/500).
  The old endpoints `/`, `/resize`, `/rotate`, `/grayscale`, `/threshold`, `/rgb` still work (marked deprecated).
- Middleware order verified on your installed Starlette: CORS is outermost, so even 413 errors are readable by the browser.
- `main.py` is now a 2-line shim, so `uvicorn main:app --reload` still works.

**Frontend**
- Components, hooks (`useImageEditor`, `useApiStatus`, `useAnalysis`), an API layer (`src/api`) and a tool registry (`src/tools/definitions.ts`).
- Upload by click or drag & drop, preview with a transparency checkerboard, 13 tools, undo/redo (buttons, Ctrl+Z / Ctrl+Y), clickable history,
  before/after comparison, histogram, image information, PNG/JPEG download, loading states and readable errors, responsive layout.

## 4. Behaviour changes you should know about
1. **Upload limit is 100 MB, not the 15 MB we discussed.** Pixy re-uploads the PNG working copy at each step; an 8 MP photo is a 2.3 MB JPEG but a
   16 MB PNG, so 15 MB would block the second edit. Lower it with `PIXY_MAX_UPLOAD_MB` if you wish.
2. Transparent PNGs keep transparency (the old code dropped it).
3. Grayscale/threshold results are stored as 3 identical channels (look the same).
4. JPEG results can differ by a few levels from the old code (different decoder); PNG results are pixel-identical (tested).
5. UI: the centred 1126 px column from the Vite template is gone (the editor needs width); the non-functional "Recent Projects" menu item was
   removed because there is no project storage; text is left-aligned and headings are bolder. Palette and typography are kept.
6. New endpoint `POST /api/v1/export` (PNG/JPEG conversion for download).

## 5. Install and run (Windows PowerShell)
```powershell
# Backend (new virtual environment, same pinned packages)
cd Pixy_Improved\backend
py -3.14 -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload

# Frontend (second terminal)
cd Pixy_Improved\frontend
npm install
npm run dev
```
If Vite starts on a port other than 5173/5175, allow it before starting the backend:
`$env:PIXY_CORS_ORIGINS="http://localhost:5176"` (list several with commas).

## 6. Testing
**Ran in my sandbox (Python 3.12, OpenCV 5.0, Pillow 13.0): PASSED**
- Backend: 231 tests (`python -m unittest discover -s tests -t .`): settings/CORS parsing, decoding of every format and mode, rejection of bad files,
  every operation incl. transparency/overflow/edge cases, pipeline error handling, old-vs-new comparison against your original `image_processing.py`.
- Frontend: TypeScript compile with `strict` plus your tsconfig flags (a planted error proved the check is real); esbuild bundle; 59 browser checks in
  Chromium against a stand-in server that uses the SAME pipeline/services (upload, bad files, all 13 tools, undo/redo, compare, downloads, drag & drop,
  server error, server offline and reconnect, no horizontal scroll at 1440/900/390 px, no unexpected console errors).
- `smoke_test.py`: 58 of 59 passed against the stand-in (the one miss is `/docs`, which only the real FastAPI provides).

**NOT TESTED (cannot run in my sandbox)**
- Starting the real FastAPI app and `tests/test_api.py` (37 HTTP tests): FastAPI needs `pydantic_core`, which only exists as a Windows binary in your venv.
  I verified every FastAPI/Starlette name and signature I use against the source in your venv. **Please run the two commands in section 7.**
- `npm run build` (Vite + TypeScript 7): your `node_modules` only has Windows binaries.
- Python 3.14.4 itself (I ran 3.12). `scripts\check_environment.py` checks this on your machine.

## 7. Verify on your machine
```powershell
cd Pixy_Improved\backend
python scripts\check_environment.py                       # expect 0 failed
python -m unittest discover -s tests -t . -v                # 231 tests (37 skipped until httpx2 is installed)
pip install httpx2                                          # test tool only; then re-run the line above: 0 skipped
uvicorn main:app --reload                                   # in another terminal, then:
python scripts\smoke_test.py --base-url http://127.0.0.1:8000
cd ..\frontend ; npm run build                              # expect no errors
```
If anything fails, send me the full output.

## 8. Migration guide (safe)
1. Back up: from `Pixy\` run `git add -A`, `git commit -m "before improved"`, `git tag before-improved` (or copy the folder).
2. Extract `Pixy_Improved.zip` NEXT TO your `Pixy` folder. Do not extract over it.
3. Follow sections 5 and 7 inside `Pixy_Improved`. Your old `Pixy` keeps working meanwhile.
4. When everything passes, use `Pixy_Improved` as your project (or copy `backend\app`, `backend\tests`, `backend\scripts`, `backend\main.py`,
   and `frontend\src` into `Pixy`). Rollback: `git checkout before-improved`.

## 9. Known limitations
- Stateless design: each step uploads the working copy; very large images mean big requests (see limit above). Reduce `PIXY_MAX_PIXELS` on small servers.
- Metadata (EXIF/ICC/GPS) is not kept in results. Animated images use their first frame.
- History keeps the last 25 steps (the original is always kept).
- Edge/sharpen on 40 MP images can use several hundred MB of RAM per request.
- `npm run build`/real-server behaviour must be confirmed by you (section 7).
