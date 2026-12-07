/** 把 File 对象读成 base64 dataURL。 */
export function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onerror = () => reject(reader.error || new Error('FileReader error'))
    reader.onload = () => {
      const result = reader.result
      if (typeof result !== 'string') {
        reject(new Error('FileReader returned non-string'))
        return
      }
      resolve(result)
    }
    reader.readAsDataURL(file)
  })
}

/** dataURL → { mediaType, data }。 */
export function parseDataUrl(
  dataUrl: string,
): { mediaType: string; data: string } | null {
  const m = /^data:(?<media>[^;]+);base64,(?<data>.+)$/s.exec(dataUrl)
  if (!m || !m.groups) return null
  return { mediaType: m.groups.media, data: m.groups.data }
}
