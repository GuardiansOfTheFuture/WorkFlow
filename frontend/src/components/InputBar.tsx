/**
 * 自然语言输入框组件
 */

import { useState } from 'react'

interface InputBarProps {
  onGenerate: (prompt: string) => void
  loading: boolean
}

export default function InputBar({ onGenerate, loading }: InputBarProps) {
  const [prompt, setPrompt] = useState('')

  const handleSubmit = () => {
    if (prompt.trim() && !loading) {
      onGenerate(prompt.trim())
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }

  const presets = [
    '做一个哆啦A梦3D小人',
    '生成一个红色的球',
    '做一个可爱的机器人',
    '创建一个太阳系模型',
  ]

  return (
    <div style={{ padding: '16px', background: '#16213e', borderRadius: '12px' }}>
      {/* 预设标签 */}
      <div style={{ display: 'flex', gap: '8px', marginBottom: '12px', flexWrap: 'wrap' }}>
        {presets.map((p) => (
          <button
            key={p}
            onClick={() => setPrompt(p)}
            style={{
              padding: '4px 12px',
              background: '#0f3460',
              border: '1px solid #444',
              borderRadius: '16px',
              color: '#aaa',
              fontSize: '12px',
              cursor: 'pointer',
            }}
          >
            {p}
          </button>
        ))}
      </div>

      {/* 输入框 */}
      <div style={{ display: 'flex', gap: '8px' }}>
        <input
          type="text"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="描述你想要的 3D 模型，例如：做一个哆啦A梦3D小人"
          disabled={loading}
          style={{
            flex: 1,
            padding: '12px 16px',
            background: '#0d0d1a',
            border: '1px solid #444',
            borderRadius: '8px',
            color: '#eee',
            fontSize: '14px',
            outline: 'none',
          }}
        />
        <button
          onClick={handleSubmit}
          disabled={loading || !prompt.trim()}
          style={{
            padding: '12px 24px',
            background: loading ? '#555' : '#e94560',
            border: 'none',
            borderRadius: '8px',
            color: '#fff',
            fontSize: '14px',
            fontWeight: 'bold',
            cursor: loading ? 'not-allowed' : 'pointer',
          }}
        >
          {loading ? '生成中...' : '生成'}
        </button>
      </div>
    </div>
  )
}
