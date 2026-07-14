/**
 * 3DForge API 服务
 */

const API_BASE = '/api'

export interface GenerateRequest {
  prompt: string
  user_id?: string
}

export interface GenerateResponse {
  success: boolean
  workflow_id?: string
  model_data?: {
    type: string
    objects: Array<{
      name: string
      type: string
      color: string
      position: number[]
      radius?: number
      height?: number
      width?: number
      depth?: number
      scale?: number[]
      material?: {
        color: string
        metalness: number
        roughness: number
        opacity: number
      }
    }>
    metadata?: {
      object_name: string
      style: string
      parts_count: number
    }
  }
  materials?: Record<string, unknown>
  scene_config?: {
    camera: { position: number[]; lookAt: number[]; fov: number }
    lighting: Record<string, unknown>
    background: string
  }
  diy_params?: Array<{
    name: string
    type: string
    key: string
    default: unknown
  }>
  intent?: {
    object: string
    type: string
    style: string
    color_hint?: string
    features: string[]
    complexity: string
  }
  elapsed_seconds?: number
  message?: string
}

export async function generate3DModel(request: GenerateRequest): Promise<GenerateResponse> {
  const response = await fetch(`${API_BASE}/generate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(request),
  })

  if (!response.ok) {
    const error = await response.json()
    throw new Error(error.detail || '生成失败')
  }

  return response.json()
}
