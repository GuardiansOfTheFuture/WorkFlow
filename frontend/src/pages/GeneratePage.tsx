/**
 * 3D 生成页面
 * 主入口：输入 → 生成 → 3D 展示
 */

import { useState } from 'react'
import Canvas3D from '../components/Canvas3D/Canvas3D'
import InputBar from '../components/InputBar'
import { generate3DModel, GenerateResponse } from '../services/api'

export default function GeneratePage() {
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<GenerateResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  const handleGenerate = async (prompt: string) => {
    setLoading(true)
    setError(null)
    setResult(null)

    try {
      const res = await generate3DModel({ prompt })
      setResult(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : '生成失败')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh' }}>
      {/* 顶部标题 */}
      <header style={{
        padding: '12px 24px',
        background: '#16213e',
        borderBottom: '1px solid #333',
        display: 'flex',
        alignItems: 'center',
        gap: '12px',
      }}>
        <h1 style={{ fontSize: '20px', fontWeight: 'bold', color: '#e94560' }}>
          🎨 3DForge
        </h1>
        <span style={{ fontSize: '14px', color: '#888' }}>
          AI 驱动的 3D 内容生成平台
        </span>
      </header>

      {/* 主体区域 */}
      <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
        {/* 左侧：3D 画布 */}
        <div style={{ flex: 1, position: 'relative' }}>
          <Canvas3D
            modelData={result?.model_data}
            sceneConfig={result?.scene_config}
          />

          {/* 空状态提示 */}
          {!result && !loading && (
            <div style={{
              position: 'absolute',
              top: '50%',
              left: '50%',
              transform: 'translate(-50%, -50%)',
              textAlign: 'center',
              color: '#666',
            }}>
              <div style={{ fontSize: '48px', marginBottom: '16px' }}>🎯</div>
              <div style={{ fontSize: '18px' }}>输入描述，生成你的 3D 模型</div>
            </div>
          )}

          {/* 生成信息 */}
          {result && (
            <div style={{
              position: 'absolute',
              top: '12px',
              left: '12px',
              background: 'rgba(0,0,0,0.7)',
              padding: '12px',
              borderRadius: '8px',
              fontSize: '12px',
              color: '#aaa',
            }}>
              <div>意图: {result.intent?.object} ({result.intent?.type})</div>
              <div>风格: {result.intent?.style}</div>
              <div>部件数: {result.model_data?.objects?.length}</div>
              <div>耗时: {result.elapsed_seconds}s</div>
            </div>
          )}
        </div>

        {/* 右侧：信息面板 */}
        <div style={{
          width: '300px',
          background: '#16213e',
          borderLeft: '1px solid #333',
          padding: '16px',
          overflowY: 'auto',
        }}>
          <h3 style={{ fontSize: '14px', color: '#888', marginBottom: '12px' }}>
            模型信息
          </h3>

          {error && (
            <div style={{
              padding: '12px',
              background: '#3d1111',
              borderRadius: '8px',
              color: '#ff6b6b',
              fontSize: '13px',
            }}>
              ❌ {error}
            </div>
          )}

          {result?.model_data?.objects && (
            <div>
              {result.model_data.objects.map((obj) => (
                <div key={obj.name} style={{
                  padding: '8px 12px',
                  background: '#0d0d1a',
                  borderRadius: '6px',
                  marginBottom: '8px',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                }}>
                  <div style={{
                    width: '16px',
                    height: '16px',
                    borderRadius: '50%',
                    background: obj.color,
                    border: '1px solid #555',
                  }} />
                  <div>
                    <div style={{ fontSize: '13px', color: '#eee' }}>{obj.name}</div>
                    <div style={{ fontSize: '11px', color: '#666' }}>{obj.type}</div>
                  </div>
                </div>
              ))}
            </div>
          )}

          {result?.diy_params && (
            <div style={{ marginTop: '16px' }}>
              <h3 style={{ fontSize: '14px', color: '#888', marginBottom: '8px' }}>
                可调参数
              </h3>
              {result.diy_params.slice(0, 5).map((param) => (
                <div key={param.key} style={{
                  padding: '6px 0',
                  fontSize: '12px',
                  color: '#aaa',
                  borderBottom: '1px solid #222',
                }}>
                  {param.name}: {String(param.default)}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* 底部输入 */}
      <div style={{ padding: '12px 24px' }}>
        <InputBar onGenerate={handleGenerate} loading={loading} />
      </div>
    </div>
  )
}
