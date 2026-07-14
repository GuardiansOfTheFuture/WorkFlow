/**
 * 3D 画布组件
 * 使用 Three.js 渲染 3D 模型
 */

import { Canvas } from '@react-three/fiber'
import { OrbitControls, Grid } from '@react-three/drei'
import Scene from './Scene'

interface Canvas3DProps {
  modelData?: {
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
    }>
  }
  sceneConfig?: {
    background?: string
  }
}

export default function Canvas3D({ modelData, sceneConfig }: Canvas3DProps) {
  return (
    <div style={{ width: '100%', height: '100%', background: '#0d0d1a' }}>
      <Canvas
        camera={{ position: [0, 2, 5], fov: 50 }}
        shadows
      >
        <color attach="background" args={[sceneConfig?.background || '#1a1a2e']} />

        {/* 灯光 */}
        <ambientLight intensity={0.4} />
        <directionalLight
          position={[5, 10, 5]}
          intensity={0.8}
          castShadow
          shadow-mapSize-width={2048}
          shadow-mapSize-height={2048}
        />

        {/* 网格地面 */}
        <Grid
          args={[10, 10]}
          cellSize={0.5}
          cellThickness={0.5}
          cellColor="#444"
          sectionSize={2}
          sectionThickness={1}
          sectionColor="#666"
          fadeDistance={15}
          position={[0, -0.7, 0]}
        />

        {/* 3D 模型 */}
        {modelData && <Scene objects={modelData.objects} />}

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
