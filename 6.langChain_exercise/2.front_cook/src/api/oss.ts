import type { OssSignRequest, OssSignResponse } from './oss.type'

const BASE = import.meta.env.VITE_API_BASE || '/api/v1'

export async function signUpload(filename: string): Promise<OssSignResponse> {
  const body: OssSignRequest = { filename }
  const res = await fetch(`${BASE}/oss/sign`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) {
    throw new Error(`signUpload failed: ${res.status}`)
  }
  return (await res.json()) as OssSignResponse
}
