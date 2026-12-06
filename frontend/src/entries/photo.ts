// Shrinks a meal photo in the browser before it is sent (PRD section 7). Drawing it on a
// canvas also drops the location data. The photo is only ever held in memory.
const MAX_EDGE = 1600
const MAX_BYTES = 2 * 1024 * 1024

const toJpeg = (canvas: HTMLCanvasElement, quality: number) =>
  new Promise<Blob | null>((done) => canvas.toBlob(done, 'image/jpeg', quality))

export async function shrinkPhoto(file: File): Promise<Blob> {
  const bitmap = await createImageBitmap(file, {
    imageOrientation: 'from-image',
  })
  const scale = Math.min(1, MAX_EDGE / Math.max(bitmap.width, bitmap.height))
  const canvas = document.createElement('canvas')
  canvas.width = Math.round(bitmap.width * scale)
  canvas.height = Math.round(bitmap.height * scale)
  canvas.getContext('2d')?.drawImage(bitmap, 0, 0, canvas.width, canvas.height)
  bitmap.close()
  for (const quality of [0.85, 0.6]) {
    const blob = await toJpeg(canvas, quality)
    if (blob && blob.size <= MAX_BYTES) return blob
  }
  throw new Error('photo too large')
}
