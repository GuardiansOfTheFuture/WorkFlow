import { useEffect, useState } from 'react'
import Canvas3D from '../components/Canvas3D/Canvas3D'
import InputBar from '../components/InputBar'
import { generate3DModel, GenerateResponse, getConversation } from '../services/api'

const EXAMPLE_MODELS = [
  { name: '人', file: '/models/default.glb', icon: '🧑' },
  { name: '布偶猫', file: '/models/cat.glb', icon: '🐱' },
  { name: '铠甲勇士', file: '/models/space.glb', icon: '⚔️' },
  { name: '哆啦A梦', file: '/models/doraemon.glb', icon: '🤖' },
]

export default function GeneratePage() {
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState<GenerateResponse | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [selectedName, setSelectedName] = useState<string | null>(null)
  const [hiddenNames, setHiddenNames] = useState<Set<string>>(new Set())
  const [conversationId, setConversationId] = useState(() => localStorage.getItem('3dforge-conversation-id') || '')
  const [generationMode, setGenerationMode] = useState<'draft' | 'studio'>('studio')

  const loadExampleModel = (item: typeof EXAMPLE_MODELS[number]) => {
    setResult({
      success: true,
      model_data: {
        type: 'scene',
        asset: { url: item.file, format: 'glb', provider: 'example', pbr: true },
        objects: [],
        metadata: {
          object_name: item.name,
          style: '高保真 PBR',
          parts_count: 1,
          generation_mode: 'studio',
          quality: { score: 8, status: 'asset', issues: [], geometry: 8, realism: 8 },
        },
      },
      intent: { object: item.name, type: 'object', style: '高保真', features: [], complexity: 'medium' },
      message: `示例：${item.name}`,
    })
    setSelectedName(null)
    setHiddenNames(new Set())
    setError(null)
  }

  useEffect(() => {
    if (!conversationId || result) return
    getConversation(conversationId).then(snapshot => {
      if (!snapshot.model_data) return
      setResult({
        success: true,
        conversation_id: snapshot.conversation_id,
        revision: snapshot.revision,
        intent: snapshot.intent,
        model_data: snapshot.model_data,
        message: '已恢复上次项目',
      })
      setSelectedName(snapshot.selected_object || snapshot.model_data.objects[0]?.name || null)
    }).catch(() => {
      localStorage.removeItem('3dforge-conversation-id')
      setConversationId('')
    })
  }, [conversationId, result])

  const startNewProject = () => {
    localStorage.removeItem('3dforge-conversation-id')
    setConversationId('')
    setResult(null)
    setSelectedName(null)
    setHiddenNames(new Set())
    setError(null)
  }

  const handleGenerate = async (prompt: string) => {
    setLoading(true); setError(null)
    try {
      const generated = await generate3DModel({
        prompt,
        conversation_id: conversationId || undefined,
        client_model_data: result?.model_data,
        selected_object: selectedName,
        generation_mode: generationMode,
      })
      if (generated.conversation_id) {
        setConversationId(generated.conversation_id)
        localStorage.setItem('3dforge-conversation-id', generated.conversation_id)
      }
      setResult(generated)
      setSelectedName(generated.model_data?.objects?.[0]?.name || null)
      setHiddenNames(new Set())
    }
    catch (err) { setError(err instanceof Error ? err.message : '生成失败') }
    finally { setLoading(false) }
  }

  const objects = result?.model_data?.objects || []
  const selectedObject = objects.find(obj => obj.name === selectedName)
  const setSelectedColor = (color: string) => {
    if (!selectedName) return
    setResult(current => current ? {
      ...current,
      model_data: current.model_data ? {
        ...current.model_data,
        objects: current.model_data.objects.map(obj => obj.name === selectedName ? {
          ...obj, color, material: { ...obj.material, color },
        } : obj),
      } : current.model_data,
    } : current)
  }
  const applyStyle = (preset: 'polished' | 'glow') => {
    if (!selectedName) return
    const material = preset === 'polished'
      ? { metalness: 0.75, roughness: 0.22, emissive: '#000000', emissiveIntensity: 0 }
      : { metalness: 0.25, roughness: 0.35, emissive: '#1c9ecc', emissiveIntensity: 0.35 }
    setResult(current => current ? {
      ...current,
      model_data: current.model_data ? {
        ...current.model_data,
        objects: current.model_data.objects.map(obj => obj.name === selectedName ? { ...obj, material: { ...obj.material, ...material } } : obj),
      } : current.model_data,
    } : current)
  }
  const toggleVisibility = (name: string) => setHiddenNames(current => {
    const next = new Set(current); next.has(name) ? next.delete(name) : next.add(name); return next
  })
  return (
    <main className="forge-shell editor-shell">
      <div className="ambient-orb ambient-orb-a" />
      <div className="ambient-orb ambient-orb-b" />
      <header className="topbar editor-topbar">
        <div className="brand-mark"><i /><i /><i /></div>
        <div className="brand-copy"><strong>3D Object Model⌄</strong><span>Object Creation Project</span></div>
        <div className="editor-toolbar"><button>↖</button><button>⌗</button><button>◌</button><button>▷</button><button>T</button><button>▦</button><span>100%⌄</span><button>←</button><button>→</button></div>
        <div className="system-state"><span className="pulse-dot" />LIVE</div>
        <button className="share-button secondary" onClick={startNewProject}>New project</button>
      </header>

      <section className="workspace">
        <div className="viewport-panel editor-viewport">
          <div className="panel-label"><span>SCENE VIEW</span><b>LIVE / PERSPECTIVE</b></div>
          <Canvas3D modelData={result?.model_data} sceneConfig={result?.scene_config} selectedName={selectedName} hiddenNames={hiddenNames} onSelect={setSelectedName} />
          <div className={`scan-line ${loading ? 'active' : ''}`} />
          <div className="reticle"><span /><span /><span /><span /></div>

          {!result && !loading && (
            <div className="empty-state">
              <div className="core-glyph"><span /><span /><b>+</b></div>
              <p>READY FOR SYNTHESIS</p>
              <h2>描述一个物体<br />开始构筑新世界</h2>
              <small>支持角色、载具、建筑、场景与参数化物体</small>
              <div className="example-models">
                <span>示例模型</span>
                <div className="example-model-list">
                  {EXAMPLE_MODELS.map(item => (
                    <button key={item.name} className="example-model-card" onClick={() => loadExampleModel(item)}>
                      <b>{item.icon}</b>
                      <span>{item.name}</span>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}
          {loading && <div className="loading-state"><b>GEOMETRY SYNTHESIS</b><span>正在解析语义与构造空间拓扑...</span></div>}
          {result?.model_data?.metadata?.asset_job?.status === 'processing' && <div className="asset-job-notice"><b>HY-3D-EXPRESS</b><span>腾讯混元仍在生成：{result.model_data.metadata.asset_job.job_id}</span></div>}
          {result && (
            <div className="telemetry">
              <div><span>TARGET</span><b>{result.intent?.object}</b></div>
              <div><span>CLASS</span><b>{result.intent?.type}</b></div>
              <div><span>PARTS</span><b>{objects.length.toString().padStart(2, '0')}</b></div>
              <div><span>LATENCY</span><b>{result.elapsed_seconds}s</b></div>
              <div><span>REALISM</span><b>{result.model_data?.metadata?.quality?.realism ?? result.model_data?.metadata?.quality?.score ?? '--'}/10</b></div>
              <div><span>GEOMETRY</span><b>{result.model_data?.metadata?.quality?.geometry ?? '--'}/10</b></div>
              <div><span>REVISION</span><b>R{result.revision ?? 0}</b></div>
            </div>
          )}
        </div>

        <aside className="scene-sidebar">
          <div className="sidebar-tabs"><button className="active">Scene View</button><button>Library</button></div>
          <div className="scene-tree">
            <div className="tree-group">SCENE</div>
            {['Main Camera', 'Ambient Light', 'Fill Light'].map((item, i) => <div className="tree-row static" key={item}><span>{['◉','✣','◌'][i]}</span><b>{item}</b></div>)}
            <div className="tree-group">MODEL OBJECTS</div>
            {objects.length ? objects.map((obj) => <button className={`tree-row ${selectedName === obj.name ? 'selected' : ''}`} onClick={() => setSelectedName(obj.name)} key={obj.name}><span>◌</span><b>{obj.name}</b><em className={hiddenNames.has(obj.name) ? 'hidden' : ''} onClick={(event) => { event.stopPropagation(); toggleVisibility(obj.name) }}>◉</em></button>) : <div className="tree-empty">生成后显示模型层级</div>}
          </div>
          <div className="sidebar-search">⌕ <span>Search...</span></div>
        </aside>
        <aside className="inspector material-inspector">
          <div className="avatar-stack"><i>✦</i><i>◉</i><span className="memory-state"><b>{conversationId ? `R${result?.revision ?? 0}` : 'NEW'}</b> CONTEXT</span></div>
          <div className="inspector-tabs"><button className="active">Design</button><button>Animation</button></div>
          <div className="inspector-head"><span>SURFACE MATERIALS</span><b>＋</b></div>
          <div className="material-grid" aria-label="选中对象颜色">
            {['#E9EDF3', '#B6C5D4', '#E8D6BA', '#17283D'].map(color => <button key={color} onClick={() => setSelectedColor(color)} style={{ background: color }} aria-label={`设置颜色 ${color}`} />)}
          </div>
          <div className="inspector-head"><span>VISUAL STYLES</span><b>＋</b></div>
          <div className="style-grid"><button onClick={() => applyStyle('polished')}>◈<span>POLISHED</span></button><button onClick={() => applyStyle('glow')}>◌<span>EMISSIVE</span></button></div>
          <div className="inspector-head"><span>CANVAS COLOR</span><b>＋</b></div>
          <label className="color-control"><input type="color" value={selectedObject?.color || '#8AA4C8'} onChange={event => setSelectedColor(event.target.value)} /><span>{selectedObject?.color || '#8AA4C8'}</span><b>OBJECT</b></label>
          <div className="inspector-head"><span>WARP AMOUNT</span><b>＋</b></div>
          <div className="warp-control"><i/><b>8s</b></div>
          <div className="inspector-head"><span>OBJECT MATRIX</span><b>{objects.length.toString().padStart(2, '0')}</b></div>
          {error && <div className="error-card"><b>PROCESS INTERRUPTED</b><span>{error}</span></div>}
          {!objects.length && !error && <div className="inspector-empty"><span>NO OBJECT DATA</span><i /></div>}
          <div className="object-list">
            {objects.map((obj, index) => (
              <div className="object-row" key={`${obj.name}-${index}`}>
                <span className="object-index">{String(index + 1).padStart(2, '0')}</span>
                <i style={{ background: obj.color, boxShadow: `0 0 14px ${obj.color}` }} />
                <div><b>{obj.name}</b><span>{obj.type} / ACTIVE</span></div>
              </div>
            ))}
          </div>
          {result && <div className="spec-grid">
            <div><span>STYLE</span><b>{result.intent?.style}</b></div>
            <div><span>COMPLEXITY</span><b>{result.intent?.complexity}</b></div>
            <div className="wide"><span>WORKFLOW ID</span><b>{result.workflow_id}</b></div>
          </div>}
          <div className="inspector-foot"><span>RENDER ENGINE</span><b>THREE / WEBGL</b></div>
        </aside>
      </section>

      <section className="command-deck">
        <div className="command-label"><span>NEURAL COMMAND</span><b>NL → 3D</b></div>
        <InputBar onGenerate={handleGenerate} loading={loading} mode={generationMode} onModeChange={setGenerationMode} />
      </section>
    </main>
  )
}
