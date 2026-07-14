/**
 * 3D 场景组件 v2
 * 支持多种几何体：sphere, ellipsoid, capsule, cylinder, box, torus, lathe
 */

import * as THREE from 'three'

interface SceneObject {
  name: string
  type: string
  color: string
  position: number[]
  radius?: number
  height?: number
  width?: number
  depth?: number
  tube?: number
  scale?: number[]
  profile?: number[][]
  segments?: number
}

interface SceneProps {
  objects: SceneObject[]
}

function Object3D({ obj }: { obj: SceneObject }) {
  const position: [number, number, number] = [
    obj.position[0] || 0,
    obj.position[1] || 0,
    obj.position[2] || 0,
  ]

  const scale: [number, number, number] = [
    obj.scale?.[0] || 1,
    obj.scale?.[1] || 1,
    obj.scale?.[2] || 1,
  ]

  const geometry = createGeometry(obj)

  return (
    <mesh position={position} scale={scale} castShadow receiveShadow>
      <primitive object={geometry} attach="geometry" />
      <meshStandardMaterial
        color={obj.color || '#CCCCCC'}
        metalness={0.05}
        roughness={0.9}
      />
    </mesh>
  )
}

function createGeometry(obj: SceneObject): THREE.BufferGeometry {
  const r = obj.radius || 0.5
  const h = obj.height || 1
  const segments = obj.segments || 32

  switch (obj.type) {
    case 'sphere':
      return new THREE.SphereGeometry(r, segments, segments)

    case 'ellipsoid': {
      // 椭球 = 球 + 非均匀缩放（缩放在 mesh 级别处理）
      return new THREE.SphereGeometry(r, segments, segments)
    }

    case 'capsule': {
      // 胶囊体 = 圆柱 + 两端半球
      const cr = obj.radius || 0.05
      const ch = obj.height || 0.3
      return new THREE.CapsuleGeometry(cr, ch, 8, segments)
    }

    case 'cylinder':
      return new THREE.CylinderGeometry(r, r, h, segments)

    case 'box':
      return new THREE.BoxGeometry(
        obj.width || 1,
        obj.height || 1,
        obj.depth || 1
      )

    case 'torus': {
      const torusR = obj.radius || 0.5
      const tube = obj.tube || 0.1
      return new THREE.TorusGeometry(torusR, tube, 16, segments)
    }

    case 'lathe': {
      // 旋转体：通过轮廓线旋转生成
      const profile = obj.profile || [[0, 0], [r, 0], [r, h], [0, h]]
      const points = profile.map(p => new THREE.Vector2(p[0], p[1]))
      return new THREE.LatheGeometry(points, segments)
    }

    default:
      return new THREE.SphereGeometry(r, segments, segments)
  }
}

export default function Scene({ objects }: SceneProps) {
  return (
    <group>
      {objects.map((obj, index) => (
        <Object3D key={obj.name || index} obj={obj} />
      ))}
    </group>
  )
}
