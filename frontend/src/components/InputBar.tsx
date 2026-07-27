import { useState } from 'react'

interface InputBarProps { onGenerate: (prompt: string) => void; loading: boolean; mode: 'draft' | 'studio'; onModeChange: (mode: 'draft' | 'studio') => void }

export default function InputBar({ onGenerate, loading, mode, onModeChange }: InputBarProps) {
  const [prompt, setPrompt] = useState('')
  const submit = () => { if (prompt.trim() && !loading) onGenerate(prompt.trim()) }
  const presets = ['流线型火星探测车', '漂浮的未来城市', '机械蜂鸟', '极简月球基地']
  return <div className="input-module">
    <div className="preset-row">
      <span>QUICK SEEDS</span>
      {presets.map(p => <button key={p} onClick={() => setPrompt(p)}>{p}</button>)}
      <div className="quality-switch"><button className={mode === 'draft' ? 'active' : ''} onClick={() => onModeChange('draft')}>DRAFT 草模</button><button className={mode === 'studio' ? 'active' : ''} onClick={() => onModeChange('studio')}>STUDIO 高保真</button></div>
    </div>
    <div className="prompt-row">
      <span className="prompt-caret">›</span>
      <input value={prompt} onChange={e => setPrompt(e.target.value)}
        onKeyDown={e => { if (e.key === 'Enter') submit() }}
        placeholder="继续描述：例如“把刚才那个车头降低一点”..." disabled={loading} aria-label="3D 模型描述" />
      <button className="generate-button" onClick={submit} disabled={loading || !prompt.trim()}>
        <span>{loading ? 'SYNTHESIZING' : mode === 'studio' ? 'GENERATE PBR ASSET' : 'INITIATE FORGE'}</span><i>↗</i>
      </button>
    </div>
  </div>
}
