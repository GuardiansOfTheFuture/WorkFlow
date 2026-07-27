# 审计发现

## 已确认

- 原意图类型仅允许 character/object/scene/data_viz，导致已有 vehicle/building/food 拼装规则永远无法命中。
- 知识库使用 wheels/windows/ears 等语义复数名，生成器缺少对应几何定义；旧逻辑会将未知部件静默退化成 main_body 球体并重叠在原点。
- 旧 Prompt 只能从少量固定部件中选择，无法表达位置、旋转、尺寸和多个实例，建模上限很低。
- 前端原本没有 cone 与 rotation 支持，即使后端生成屋顶、车轮旋转也无法正确显示。
- 当前编辑器右侧材质和左侧场景树大部分仍是展示性 UI，尚未绑定真实模型状态。
- 场景配置中的背景与材质数据没有完整传入/应用到 Three.js 对象。
- 前端生产构建通过，但主包较大。
- 左场景树当前使用固定示例名称，没有根据生成对象更新，也不能选择/隐藏对象。
- 右侧材质球、视觉样式、画布颜色和 Warp 控件均为静态装饰。
- Three.js 材质固定为 metalness=0.05 / roughness=0.9，后端材质节点输出没有真正影响渲染。
- 工具栏按钮与 Share 按钮没有行为，容易给用户造成“功能已存在”的误导。
- `backend/app/memory` 为空；工作流每次创建随机 workflow_id，没有稳定 conversation/project 身份。
- API 仅接收 prompt/user_id，不携带当前模型、选中对象或前序消息，因此无法理解“它”“再大一点”。
- 当前 LangGraph 未配置 checkpointer，也没有项目快照存储；短期 State 在请求结束后即丢失。

## 上下文架构决策

- 使用三层记忆：请求内工作状态、会话级项目快照、用户级偏好（先预留）。
- 会话存储独立于 LangGraph 执行图，避免绑定特定 agent 框架；未来可平滑迁移到 Deep Agents/checkpointer。
- 注入模型的是压缩后的结构化上下文，不是无限增长的原始聊天全文。
- 前端每轮提交当前模型与 selected object，保证手工编辑和 AI 编辑使用同一事实来源。

## 高保真建模结论

- 当前参数化系统只使用 sphere/box/cylinder 等基础体，适合草模与交互原型，不适合逼真成品。
- 灯光和 metalness/roughness 只能改善表面表现，无法弥补轮廓、拓扑、倒角、细节和 UV 的缺失。
- 当前质量分只检查空模型、重叠和部件数量，不能代表视觉写实度；截图中的方块车因此被错误标为 10/10。
- 高保真策略应产出 mesh/GLB + PBR 纹理（base color、normal、roughness、metallic），再由编辑器加载与二次编辑。
- 采用 provider abstraction：可接商业 text/image-to-3D 服务或自建模型服务，前端协议保持统一。
- 已接入的统一协议：`POST {HIGH_FIDELITY_3D_ENDPOINT}/generate`，请求包含 prompt、quality=studio、output_format=glb、pbr=true、texture_resolution=2048；返回 asset_url/job_id/status/provider。
- Studio 模式目前无 Provider 时会明确回退至 Draft，metadata 同时保留 requested_mode=studio，避免伪装为高保真成功。

## 用户确认的设计方向

- 功能布局参考成熟 3D 编辑器：左侧场景树、中间主画布、顶部悬浮工具栏、右侧材质/样式、底部 AI 输入。
- 科幻感应来自高级材质、空间背景、微光和粒子，不应变成抢层级的 HUD 堆叠。
