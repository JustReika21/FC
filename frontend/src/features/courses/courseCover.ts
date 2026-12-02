export type CourseCoverCrop = {
  image: HTMLImageElement
  zoom: number
  x: number
  y: number
}

export function coverBounds({ image, zoom, x, y }: CourseCoverCrop) {
  const scale = Math.min(image.naturalWidth / 3, image.naturalHeight / 2) / zoom
  const width = 3 * scale
  const height = 2 * scale
  const overflowX = image.naturalWidth - width
  const overflowY = image.naturalHeight - height
  return { width, height, left: overflowX * x, top: overflowY * y, overflowX, overflowY, scale }
}

export async function makeCoverFile(crop: CourseCoverCrop, mimeType: string): Promise<File> {
  const { width, height, left, top, scale } = coverBounds(crop)
  const canvas = document.createElement('canvas')
  const outputScale = Math.max(1, Math.min(240, Math.floor(scale)))
  canvas.width = 3 * outputScale
  canvas.height = 2 * outputScale

  const context = canvas.getContext('2d')
  if (!context) throw new Error('Не удалось подготовить обложку.')
  context.imageSmoothingQuality = 'high'
  context.drawImage(crop.image, left, top, width, height, 0, 0, canvas.width, canvas.height)

  const blob = await new Promise<Blob | null>(resolve => canvas.toBlob(resolve, mimeType, 0.9))
  if (!blob) throw new Error('Не удалось подготовить обложку.')
  return new File([blob], blob.type === 'image/png' ? 'cover.png' : 'cover.jpg', { type: blob.type })
}

export function coverCropStyle(crop: CourseCoverCrop) {
  const { width, height, left, top } = coverBounds(crop)
  return {
    width: `${crop.image.naturalWidth / width * 100}%`,
    left: `${-left / width * 100}%`,
    top: `${-top / height * 100}%`,
  }
}
