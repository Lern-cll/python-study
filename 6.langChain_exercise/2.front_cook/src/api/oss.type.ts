export interface OssSignRequest {
  filename: string
}

export interface OssSignResponse {
  upload_url: string
  file_url: string
  expire_at: number
}
