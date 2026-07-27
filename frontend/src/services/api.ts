/**
 * 3DForge API 服务
 */

const API_BASE = '/api'

export interface GenerateRequest {
  prompt: string
  user_id?: string
  conversation_id?: string
  client_model_data?: GenerateResponse['model_data']
  selected_object?: string | null
  generation_mode?: 'draft' | 'studio'
}

export interface GenerateResponse {
  success: boolean
  workflow_id?: string
  conversation_id?: string
  revision?: number
  model_data?: {
    type: string
    asset?: { url: string; format: string; provider: string; pbr: boolean }
    objects: Array<{
      name: string
      type: string
      color: string
      position: number[]
      rotation?: number[]
      radius?: number
      height?: number
      width?: number
      depth?: number
      scale?: number[]
      material?: {
        color?: string
        metalness?: number
        roughness?: number
        opacity?: number
        emissive?: string
        emissiveIntensity?: number
      }
    }>
    metadata?: {
      object_name: string
      style: string
      parts_count: number
      quality?: { score: number; status: string; issues: string[]; geometry?: number; realism?: number }
      generation_mode?: string
      requested_mode?: string
      asset_job?: { status: string; job_id?: string; provider: string; message: string }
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

export async function getConversation(conversationId: string): Promise<{
  conversation_id: string
  revision: number
  intent?: GenerateResponse['intent']
  model_data?: GenerateResponse['model_data']
  selected_object?: string
}> {
  const response = await fetch(`${API_BASE}/conversations/${encodeURIComponent(conversationId)}`)
  if (!response.ok) throw new Error('无法恢复上次项目')
  return response.json()
}
