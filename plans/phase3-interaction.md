# 第三期：交互体验

## 基本信息

| 项目 | 内容 |
|------|------|
| **阶段** | 第三期 |
| **主题** | 交互体验 |
| **目标** | 用户能在浏览器里直接编辑 3D 模型 |
| **工期** | 4 周 |
| **里程碑** | 拖拽部件 → 拼接组合 → 对话修改 → 姿态控制 → 属性编辑 |

---

## 本期目标

将 3D 展示升级为可交互的 3D 编辑器：

1. 拖拉拽：鼠标拖拽移动/旋转/缩放部件
2. 拼接组合：多个模型拖到同一场景，自动吸附
3. 对话式 AI 多轮修改：自然语言持续修改模型
4. 姿态控制：关节旋转、动画播放
5. 属性面板：精确修改几何体/材质/变换参数
6. 撤销重做：操作历史管理

**不做的事**：插件系统、监控、安全加固、性能优化

---

## 周计划

### 第 1 周：拖拽与选中

| 天 | 任务 | 产出 |
|----|------|------|
| 1 | Raycaster 选中检测 | 点击 3D 模型选中部件 |
| 2 | 选中高亮效果 | OutlinePass 边缘高亮 |
| 3 | TransformControls 集成 | 位移/旋转/缩放手柄 |
| 4 | 自由拖拽模式 | 鼠标拖拽移动部件 |
| 5 | 网格吸附模式 | 拖拽时自动吸附到网格 |

**产出物**：
- `frontend/src/components/Canvas3D/TransformGizmo.tsx`
- `frontend/src/components/Canvas3D/HighlightPass.tsx`
- `frontend/src/components/Editor3D/HistoryManager.tsx`

### 第 2 周：拼接与模型库

| 天 | 任务 | 产出 |
|----|------|------|
| 1 | 模型库组件 | 左侧面板展示已生成模型列表 |
| 2 | 拖拽到画布 | 从模型库拖拽模型到 3D 画布 |
| 3 | 自动吸附对齐 | 两个模型靠近时自动对齐 |
| 4 | 编组管理 | 多个模型组合成一个整体 |
| 5 | 场景保存/加载 | 导出为 JSON，可恢复 |

**产出物**：
- `frontend/src/components/Editor3D/ModelLibrary.tsx`
- `frontend/src/components/Canvas3D/SnapSystem.tsx`
- 后端：场景保存/加载 API

### 第 3 周：对话式 AI 修改

| 天 | 任务 | 产出 |
|----|------|------|
| 1 | 对话面板 UI | 右侧聊天界面 |
| 2 | 修改意图解析 | 解析"把颜色改成红色"等指令 |
| 3 | 局部修改生成 | 只修改变化部分，不重建整个模型 |
| 4 | WebSocket 实时通信 | 修改后实时推送到前端 |
| 5 | 多轮上下文 | 记住当前模型状态，支持无限轮次 |

**产出物**：
- `frontend/src/components/ChatPanel/ChatPanel.tsx`
- `backend/app/api/websocket.py`（增强）
- 后端：对话修改工作流

### 第 4 周：姿态控制与属性面板

| 天 | 任务 | 产出 |
|----|------|------|
| 1 | 骨骼系统 | 为角色模型添加骨骼 |
| 2 | 姿态编辑器 | 关节旋转滑块控制 |
| 3 | 动画系统 | 预设动画（走路、挥手）播放 |
| 4 | 属性面板 | 几何体/材质/变换参数编辑 |
| 5 | 联调测试 | 完整交互流程测试 |

**产出物**：
- `frontend/src/components/Editor3D/PoseEditor.tsx`
- `frontend/src/components/Editor3D/AnimationControls.tsx`
- `frontend/src/components/Editor3D/PropertyPanel.tsx`

---

## 技术要点

### 拖拽系统

- Three.js TransformControls：位移(W)、旋转(E)、缩放(R) 快捷键切换
- Raycaster 射线检测：鼠标点击 → 检测命中了哪个 Mesh
- OutlinePass：选中部件边缘高亮

### 拼接系统

- AABB 碰撞检测：判断两个模型是否靠近
- 磁性吸附：靠近时自动对齐到最近的接触面
- Three.js Group：多个 Mesh 编组，整体移动

### 对话修改

- WebSocket 双向通信：用户输入 → 后端解析 → 局部修改 → 实时推送
- 增量更新：只发送变化的部分，前端只更新变化的 Three.js 对象
- 修改历史栈：支持撤销/重做

### 姿态控制

- Skeleton 骨骼系统：为参数化模型自动绑定骨骼
- 关节旋转约束：限制旋转角度，防止不自然的姿态
- AnimationMixer：播放预设动画

---

## 验收标准

| 功能 | 验收标准 |
|------|---------|
| 拖拽 | 能用鼠标拖拽模型部件移动位置 |
| 选中高亮 | 点击部件时显示高亮效果 |
| 拼接 | 能把两个模型拖到同一场景中组合 |
| 对话修改 | 说"把颜色改成红色"，模型实时变色 |
| 多轮对话 | 连续修改 5 次以上，每次都能正确理解 |
| 姿态控制 | 能通过滑块调整手臂角度 |
| 属性面板 | 能精确修改颜色的 HEX 值 |
| 撤销重做 | Ctrl+Z 能撤销上一步操作 |

---

## 本期新增 API

| 方法 | 路径 | 说明 |
|------|------|------|
| WS | /ws/chat | 对话式修改 WebSocket |
| POST | /api/scene/save | 保存场景 |
| GET | /api/scene/{id} | 加载场景 |
| GET | /api/models/{user_id} | 获取用户模型库 |

---

## 依赖新增

### 前端
- three/examples/jsm/controls/TransformControls（拖拽手柄）
- three/examples/jsm/postprocessing/OutlinePass（高亮）
- WebSocket API（对话通信）
