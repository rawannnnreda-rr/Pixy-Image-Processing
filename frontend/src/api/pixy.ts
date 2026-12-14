// One small function per backend endpoint. This is the ONLY place that knows the URLs.
import type { Health, Histogram, ImageInfo, Limits, OutputFormat, ProcessedImage } from '../types/api'
import { getJson, postForImage, postForJson } from './client'

export const getHealth = (signal?: AbortSignal) => getJson<Health>('/health', signal)
export const getLimits = (signal?: AbortSignal) => getJson<Limits>('/limits', signal)

export const getInfo = (image: Blob, signal?: AbortSignal) =>
  postForJson<ImageInfo>('/analysis/info', image, signal)

export const getHistogram = (image: Blob, signal?: AbortSignal) =>
  postForJson<Histogram>('/analysis/histogram', image, signal)

type Op = (image: Blob, signal?: AbortSignal) => Promise<ProcessedImage>

// Existing operations
export const resize = (image: Blob, width: number, height: number, signal?: AbortSignal) =>
  postForImage('/transform/resize', image, { width, height }, signal)

export const rotate = (image: Blob, angle: number, expand: boolean, signal?: AbortSignal) =>
  postForImage('/transform/rotate', image, { angle, expand }, signal)

export const flip = (image: Blob, direction: 'horizontal' | 'vertical' | 'both', signal?: AbortSignal) =>
  postForImage('/transform/flip', image, { direction }, signal)

export const crop = (image: Blob, x: number, y: number, width: number, height: number, signal?: AbortSignal) =>
  postForImage('/transform/crop', image, { x, y, width, height }, signal)

export const brightness = (image: Blob, value: number, signal?: AbortSignal) =>
  postForImage('/adjust/brightness', image, { value }, signal)

export const contrast = (image: Blob, value: number, signal?: AbortSignal) =>
  postForImage('/adjust/contrast', image, { value }, signal)

export const saturation = (image: Blob, value: number, signal?: AbortSignal) =>
  postForImage('/adjust/saturation', image, { value }, signal)

export const grayscale: Op = (image, signal) =>
  postForImage('/adjust/grayscale', image, {}, signal)

export const threshold = (image: Blob, value: number, signal?: AbortSignal) =>
  postForImage('/filters/threshold', image, { value }, signal)

export const gaussianBlur = (image: Blob, kernelSize: number, signal?: AbortSignal) =>
  postForImage('/filters/gaussian-blur', image, { kernel_size: kernelSize }, signal)

export const medianBlur = (image: Blob, kernelSize: number, signal?: AbortSignal) =>
  postForImage('/filters/median-blur', image, { kernel_size: kernelSize }, signal)

export const sharpen = (image: Blob, amount: number, radius: number, signal?: AbortSignal) =>
  postForImage('/filters/sharpen', image, { amount, radius }, signal)

export const edges = (
  image: Blob,
  method: 'canny' | 'sobel' | 'laplacian',
  low: number,
  high: number,
  signal?: AbortSignal,
) => postForImage('/filters/edges', image, { method, low, high }, signal)

export const exportImage = (image: Blob, format: OutputFormat, quality: number, signal?: AbortSignal) =>
  postForImage('/export', image, { format, quality }, signal)

// Section 3 operations
// Section 3 operations

// Convert OpenCV BGR channel order to RGB.
export const bgrToRgb = (image: Blob, signal?: AbortSignal) =>
  postForImage('/transform/section3/rgb', image, {}, signal)

// Resize image using user-defined width and height.
export const section3Resize = (
  image: Blob,
  width: number,
  height: number,
  signal?: AbortSignal,
) =>
  postForImage(
    '/transform/section3/resize',
    image,
    { width, height },
    signal,
  )
// Rotate 90 degrees counterclockwise.
export const section3Rotate = (image: Blob, signal?: AbortSignal) =>
  postForImage('/transform/section3/rotate', image, {}, signal)

// Grayscale image.
export const section3Grayscale: Op = (image, signal) =>
  postForImage('/transform/section3/grayscale', image, {}, signal)

// Binary image using threshold 128.
export const section3Binary = (image: Blob, signal?: AbortSignal) =>
  postForImage('/transform/section3/binary', image, {}, signal)



// Section 4 operations

// Crop using user-selected coordinates.
export const section4Crop = (
  image: Blob,
  x: number,
  y: number,
  width: number,
  height: number,
  signal?: AbortSignal,
) =>
  postForImage(
    '/transform/section4/crop',
    image,
    { x, y, width, height },
    signal,
  )

// Resize using user-defined width and height.
export const section4Resize = (
  image: Blob,
  width: number,
  height: number,
  signal?: AbortSignal,
) =>
  postForImage(
    '/transform/section4/resize',
    image,
    { width, height },
    signal,
  )

// Rescale using 25%, 50% or 75%.
export const section4Rescale = (
  image: Blob,
  scale: number,
  signal?: AbortSignal,
) =>
  postForImage(
    '/transform/section4/rescale',
    image,
    { scale },
    signal,
  )

// Quantization using 32, 16, 8 or 4 levels.
export const section4Quantize = (
  image: Blob,
  levels: number,
  signal?: AbortSignal,
) =>
  postForImage(
    '/transform/section4/quantize',
    image,
    { levels },
    signal,
  )

// Section 5 operations

// Convert BGR to CMY.
export const section5CMY = (image: Blob, signal?: AbortSignal) =>
  postForImage('/transform/section5/cmy', image, {}, signal)

// Convert BGR to CMYK.
export const section5CMYK = (image: Blob, signal?: AbortSignal) =>
  postForImage('/transform/section5/cmyk', image, {}, signal)

// Convert BGR to HSV.
export const section5HSV = (image: Blob, signal?: AbortSignal) =>
  postForImage('/transform/section5/hsv', image, {}, signal)

// Section 6 operations

// Apply block-based DCT transformation.
export const section6DCT = (image: Blob, signal?: AbortSignal) =>
  postForImage('/transform/section6/dct', image, {}, signal)

// Section 7 operations

// Apply 2D Discrete Wavelet Transform using db5.
export const section7DWT = (image: Blob, signal?: AbortSignal) =>
  postForImage('/transform/section7/dwt', image, {}, signal)

// Apply Multi-Level 2D Wavelet Decomposition using db5 at level 3.
export const section7MultiLevel = (image: Blob, signal?: AbortSignal) =>
  postForImage('/transform/section7/multilevel', image, {}, signal)
