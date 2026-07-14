# 第四期：生产就绪

## 基本信息

| 项目 | 内容 |
|------|------|
| **阶段** | 第四期 |
| **主题** | 生产就绪 |
| **目标** | 系统可部署上线，具备扩展性和运维能力 |
| **工期** | 4 周 |
| **里程碑** | 插件系统 → 监控告警 → 安全加固 → 性能优化 → 部署上线 |

---

## 本期目标

从"能用"升级到"好用、安全、可运维"：

1. 插件系统：用户可自定义节点、生成器、提供商
2. 监控与可观测：日志、指标、追踪、告警
3. 安全加固：输入校验、速率限制、认证鉴权
4. 性能优化：缓存、并发、异步
5. 部署方案：Docker、CI/CD、环境配置

---

## 周计划

### 第 1 周：插件系统

| 天 | 任务 | 产出 |
|----|------|------|
| 1 | 接口定义 | NodeInterface、GeneratorInterface、SearchProvider 等 |
| 2 | 注册表机制 | NodeRegistry、GeneratorRegistry、ProviderRegistry |
| 3 | 插件加载器 | 自动扫描 plugins/ 目录，注册插件 |
| 4 | 配置驱动 | YAML 配置文件控制节点参数 |
| 5 | 示例插件 | 编写自定义节点示例 |

**产出物**：
- `backend/app/interfaces/` — 所有接口定义
- `backend/app/registry/` — 注册表实现
- `plugins/` — 示例插件
- `config/default.yaml` — 默认配置

### 第 2 周：健壮性与容错

| 天 | 任务 | 产出 |
|----|------|------|
| 1 | 重试机制 | 指数退避重试 |
| 2 | 熔断器 | 连续失败自动熔断 |
| 3 | 降级策略 | 多级降级链路 |
| 4 | 缓存系统 | 多级缓存（内存/Redis） |
| 5 | 成本控制 | Token 预算、用量统计 |

**产出物**：
- `backend/app/resilience/retry.py`
- `backend/app/resilience/circuit_breaker.py`
- `backend/app/resilience/fallback.py`
- `backend/app/resilience/cache.py`
- `backend/app/resilience/cost_tracker.py`

### 第 3 周：监控与安全

| 天 | 任务 | 产出 |
|----|------|------|
| 1 | 结构化日志 | structlog 日志规范 |
| 2 | 性能指标 | Prometheus 指标收集 |
| 3 | 全链路追踪 | 请求 ID 贯穿所有节点 |
| 4 | 输入校验 | XSS/注入防护、内容过滤 |
| 5 | 速率限制 | 单用户请求频率限制 |

**产出物**：
- `backend/app/monitoring/logger.py`
- `backend/app/monitoring/metrics.py`
- `backend/app/monitoring/tracer.py`
- `backend/app/monitoring/alerts.py`
- `backend/app/resilience/input_validator.py`
- `backend/app/resilience/rate_limiter.py`

### 第 4 周：部署与优化

| 天 | 任务 | 产出 |
|----|------|------|
| 1 | Docker 化 | Dockerfile（前后端） |
| 2 | Docker Compose | 一键启动所有服务 |
| 3 | 前端性能优化 | 懒加载、模型压缩、LOD |
| 4 | 后端性能优化 | 异步并发、连接池 |
| 5 | CI/CD | GitHub Actions 自动测试 + 部署 |

**产出物**：
- `docker/Dockerfile.backend`
- `docker/Dockerfile.frontend`
- `docker-compose.yml`
- `.github/workflows/ci.yml`
- 部署文档

---

## 技术要点

### 插件系统

- 接口抽象：所有可扩展组件定义统一接口
- 注册表模式：运行时动态注册和发现
- 插件目录：自动扫描 plugins/ 目录
- 配置驱动：YAML 配置控制行为

### 容错系统

- 重试：指数退避（1s → 2s → 4s），最多 3 次
- 熔断：连续失败 5 次 → 熔断 60 秒
- 降级：主方案 → 备用方案 → 兜底方案
- 缓存：L1 内存 → L2 Redis → L3 CDN

### 监控系统

- 日志：JSON 格式结构化日志，包含请求 ID
- 指标：QPS、延迟、错误率、Token 消耗
- 追踪：请求 ID 贯穿前端 → API → 工作流 → 各节点
- 告警：错误率 > 10%、延迟 > 30s、成本超预算

### 安全防护

- 输入净化：去除特殊字符、XSS 代码
- 内容过滤：违规内容不传给 LLM
- 速率限制：每用户每分钟 10 次
- 认证鉴权：JWT Token（可选）

---

## 验收标准

| 功能 | 验收标准 |
|------|---------|
| 插件注册 | 放一个 .py 到 plugins/ 目录，自动注册为节点 |
| 配置切换 | 修改 YAML 配置，切换搜索提供商生效 |
| 重试机制 | 模拟 API 超时，自动重试 3 次 |
| 熔断 | 连续失败 5 次后，自动走降级路径 |
| 日志 | 每个请求有唯一 ID，可追踪完整链路 |
| 速率限制 | 超过限制返回 429 状态码 |
| Docker | docker-compose up 一键启动 |
| 性能 | 单次生成端到端 < 30 秒（含搜索） |

---

## 本期新增 API

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/health | 增强：包含各组件健康状态 |
| GET | /api/metrics | Prometheus 指标端点 |
| GET | /api/nodes | 获取所有可用节点（含插件） |

---

## 依赖新增

### 后端
- structlog（结构化日志）
- prometheus-client（指标）
- redis（缓存）
- PyJWT（认证，可选）

### 运维
- Docker
- Docker Compose
- GitHub Actions
