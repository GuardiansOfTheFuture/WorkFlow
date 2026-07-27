/**
 * 3D 画布组件
 * 使用 Three.js 渲染 3D 模型
 */

import { Canvas, useFrame } from '@react-three/fiber'
import { OrbitControls, Grid, Stars, useGLTF, Center } from '@react-three/drei'
import { Suspense, useRef } from 'react'
import * as THREE from 'three'
import Scene from './Scene'

interface Canvas3DProps {
  modelData?: {
    type?: string
    asset?: { url: string; format: string; provider: string; pbr: boolean }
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
      rotation?: number[]
    }>
  }
  selectedName?: string | null
  hiddenNames?: Set<string>
  onSelect?: (name: string) => void
  sceneConfig?: {
    background?: string
  }
}

function AssetModel({ url }: { url: string }) {
  const { scene } = useGLTF(url)
  return <Center><primitive object={scene.clone()} castShadow receiveShadow /></Center>
}

function DefaultModel() {
  const { scene } = useGLTF('/models/default.glb')
  return (
    <Center>
      <primitive object={scene.clone()} castShadow receiveShadow scale={0.8} />
    </Center>
  )
}

function ParticleHalo() {
  const group = useRef<THREE.Group>(null)
  useFrame((_, delta) => { if (group.current) group.current.rotation.y += delta * 0.025 })
  return <group ref={group}>
    <Stars radius={13} depth={9} count={650} factor={1.4} saturation={0.35} fade speed={0.18} />
  </group>
}

export default function Canvas3D({ modelData, selectedName, hiddenNames, onSelect }: Canvas3DProps) {
  return (
    <div style={{ width: '100%', height: '100%', background: '#030712' }}>
      <Canvas
        camera={{ position: [0, 2, 5], fov: 50 }}
        shadows
      >
        <color attach="background" args={['#030712']} />
        <fog attach="fog" args={['#030712', 7, 18]} />
        <ParticleHalo />

        {/* 灯光 */}
        <ambientLight intensity={0.7} color="#8bbcff" />
        <directionalLight
          position={[5, 10, 5]}
          intensity={1.8}
          color="#d8f5ff"
          castShadow
          shadow-mapSize-width={2048}
          shadow-mapSize-height={2048}
        />
        <pointLight position={[-4, 2, -3]} intensity={18} distance={8} color="#365dff" />
        <pointLight position={[3, 1, 2]} intensity={12} distance={7} color="#5fffe0" />

        {/* 网格地面 */}
        <Grid
          args={[10, 10]}
          cellSize={0.5}
          cellThickness={0.5}
          cellColor="#17334c"
          sectionSize={2}
          sectionThickness={1}
          sectionColor="#276f91"
          fadeDistance={15}
          position={[0, -0.01, 0]}
        />

        {/* 3D 模型 */}
        <Suspense fallback={null}>
          {modelData?.asset?.url
            ? <AssetModel url={modelData.asset.url} />
            : modelData
              ? <Scene objects={modelData.objects} selectedName={selectedName} hiddenNames={hiddenNames} onSelect={onSelect} />
              : <DefaultModel />}
        </Suspense>

        {/* 相机控制 */}
        <OrbitControls
          enableDamping
          dampingFactor={0.05}
          minDistance={1}
          maxDistance={20}
        />
      </Canvas>
    </div>
  )
}
