# CultureSenseAI 开发者文档

## 项目概述

CultureSenseAI 是一个企业文化感知AI平台，提供企业管理、AI分析和工单服务功能。

## 技术栈

- **后端框架**: FastAPI (Python 3.11+)
- **数据库**: SQLite (开发) / PostgreSQL (生产)
- **ORM**: SQLAlchemy
- **认证**: JWT Token
- **AI服务**: 智谱AI API
- **数据库迁移**: Alembic
- **容器化**: Docker / Docker Compose
- **CI/CD**: GitHub Actions

## 项目结构

```
CultureSenseAI-Dev/
├── app/
│   ├── api/                 # API 路由
│   │   ├── v1/              # v1 版本 API
│   │   │   ├── endpoints/   # 端点实现
│   │   │   │   ├── admin.py       # 管理员接口
│   │   │   │   ├── ai.py          # AI服务接口
│   │   │   │   ├── enterprises.py # 企业管理接口
│   │   │   │   ├── experts.py     # 专家管理接口
│   │   │   │   ├── health.py      # 健康检查接口
│   │   │   │   ├── live-support.py # 实时支持接口
│   │   │   │   ├── media.py       # 媒体文件接口 (视频上传/分析)
│   │   │   │   ├── pairings.py    # 专家-企业配对接口
│   │   │   │   ├── roi.py         # ROI模拟计算接口
│   │   │   │   ├── tickets.py     # 工单管理接口
│   │   │   │   └── users.py       # 用户认证接口
│   │   │   └── api.py       # 路由注册
│   │   ├── deps.py          # 依赖注入
│   │   └── admin_deps.py    # 管理员依赖
│   ├── core/                # 核心配置
│   │   ├── config.py        # 配置管理
│   │   ├── logging.py       # 日志配置 (JSON格式)
│   │   └── middleware.py    # 中间件 (登录限流等)
│   ├── db/                  # 数据库
│   │   ├── models.py        # 数据模型
│   │   ├── crud.py          # CRUD 操作
│   │   └── session.py       # 会话管理
│   ├── schemas/             # Pydantic 模型
│   │   ├── enterprise.py    # 企业相关模型
│   │   ├── support.py       # 实时支持模型
│   │   ├── ticket.py        # 工单相关模型
│   │   └── user.py          # 用户相关模型
│   ├── services/            # 业务服务
│   │   └── zhipu.py         # 智谱AI服务
│   ├── tests/               # 测试用例
│   │   ├── conftest.py      # 测试配置
│   │   ├── test_api.py      # API测试
│   │   └── test_health.py   # 健康检查测试
│   └── main.py              # 应用入口
├── alembic/                 # 数据库迁移
├── pages/                   # 前端页面
│   ├── CultureSenseAI.html  # 主控制台
│   ├── admin.html           # 管理员页面
│   ├── admin_dashboard.html # 管理仪表盘
│   ├── api_test.html        # API测试页面
│   ├── expert-service.html  # 专家服务页面
│   ├── live-support.html    # 实时支持页面
│   ├── login.html           # 登录页面
│   └── tickets.html         # 工单管理页面
├── static/                  # 静态资源
├── uploads/                 # 上传文件存储
│   └── videos/              # 视频文件存储
├── .github/workflows/       # GitHub Actions CI/CD
├── Dockerfile               # Docker 配置
├── docker-compose.yml       # Docker Compose 配置
└── requirements.txt         # Python 依赖
```

## 快速开始

### 环境要求

- Python 3.11+
- pip 或 uv

### 本地开发

1. 克隆项目
```bash
git clone <repository-url>
cd CultureSenseAI-Dev
```

2. 创建虚拟环境
```bash
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate     # Windows
```

3. 安装依赖
```bash
pip install -r requirements.txt
```

4. 配置环境变量
```bash
cp .env.example .env
# 编辑 .env 文件，配置必要的环境变量
```

5. 初始化数据库
```bash
python init_db.py
```

6. 运行开发服务器
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Docker 部署

1. 构建并启动
```bash
docker-compose up -d
```

2. 查看日志
```bash
docker-compose logs -f
```

3. 停止服务
```bash
docker-compose down
```

## API 文档

启动服务后访问:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### API 端点概览

| 模块 | 路径 | 说明 |
|------|------|------|
| 认证 | `/api/v1/auth` | 用户登录、注册、密码管理 |
| 企业 | `/api/v1/enterprises` | 企业管理 |
| 管理 | `/api/v1/admin` | 平台管理功能 |
| AI | `/api/v1/ai` | AI分析服务 |
| 工单 | `/api/v1/tickets` | 工单管理 |
| 专家 | `/api/v1/experts` | 专家管理 |
| 实时支持 | `/api/v1/live-support` | 在线客服 |
| 媒体 | `/api/v1/media` | 视频上传与分析 |
| 专家-企业配对 | `/api/v1/expert-enterprise-pairings` | 专家与企业配对管理 |
| ROI模拟 | `/api/v1/roi` | ROI模拟计算 |

## 认证机制

### JWT Token

系统使用 JWT Token 进行认证:

1. 用户登录获取 Token
2. 在请求头中携带 Token: `Authorization: Bearer <token>`
3. Token 默认有效期: 30分钟

### 权限级别

- **普通用户**: 只能访问自己所属企业的数据
- **企业管理员**: 可以管理本企业的用户和数据
- **平台管理员**: 可以管理所有企业和用户

### 登录限流

系统实现了登录速率限制，防止暴力破解:
- 默认每个IP每分钟最多5次登录尝试
- 超过限制将返回429错误

## 数据库模型

### 核心模型

| 模型 | 说明 |
|------|------|
| User | 用户信息 |
| Enterprise | 企业信息 |
| AuditLog | 审计日志 |
| SystemConfig | 系统配置 |
| ZhipuApiLog | AI调用日志 |
| EnterpriseDashboard | 企业仪表盘 |

### 工单服务模型

| 模型 | 说明 |
|------|------|
| Ticket | 工单信息 |
| TicketMessage | 工单消息 |
| Expert | 专家信息 |
| LiveSupportSession | 实时支持会话 |
| LiveSupportMessage | 实时支持消息 |
| ExpertEnterprisePairing | 专家-企业配对 |

### 软删除

以下模型支持软删除:
- User
- Enterprise
- Ticket

软删除的数据不会真正从数据库删除，而是标记 `is_deleted=True`。

## 工单服务系统

### 功能概述

工单服务系统提供完整的客户支持解决方案:

1. **工单管理**: 创建、跟踪、处理工单
2. **专家分配**: 将工单分配给合适的专家
3. **实时支持**: 在线客服实时聊天
4. **满意度评价**: 服务质量反馈

### 工单状态流转

```
open (待处理) → in_progress (处理中) → waiting (等待回复) → resolved (已解决) → closed (已关闭)
```

### 工单优先级

- `low`: 低优先级
- `medium`: 中优先级 (默认)
- `high`: 高优先级
- `urgent`: 紧急

### 工单类别

- `technical`: 技术问题
- `business`: 业务咨询
- `feature`: 功能建议
- `complaint`: 投诉反馈
- `consultation`: 咨询服务
- `other`: 其他

### 实时支持流程

1. 用户发起实时支持请求
2. 进入等待队列
3. 专家接入会话
4. 实时聊天沟通
5. 会话结束
6. 用户提交满意度评价

### 数据库模型关系

```
Enterprise (企业)
    ├── User (用户) [一对多]
    │       ├── Expert (专家档案) [一对一]
    │       ├── Ticket (工单) [一对多]
    │       ├── TicketMessage (工单消息) [一对多]
    │       └── LiveSupportSession (实时会话) [一对多]
    │
    ├── Ticket (工单) [一对多]
    │       └── TicketMessage (消息) [一对多]
    │
    └── LiveSupportSession (实时会话) [一对多]
            └── LiveSupportMessage (消息) [一对多]

Expert (专家)
    ├── assigned_tickets (指派的工单) [一对多]
    └── live_sessions (实时会话) [一对多]
```

### 统计指标

工单系统提供以下统计指标:

- **基础统计**: 总数、各状态数量、按优先级/类别分布
- **响应时间**: 平均首次响应时间 (小时)
- **解决时间**: 平均工单解决时间 (小时)
- **满意度**: 平均评分、评价数量

## 媒体服务系统

### 功能概述

媒体服务系统提供视频/图片文件的上传、存储、访问和分析功能，主要用于文化风险监测模块。

### API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/v1/media/upload` | POST | 上传视频/图片文件 |
| `/api/v1/media/video/{file_id}` | GET | 通过唯一识别码访问文件 |
| `/api/v1/media/analyze/{file_id}` | POST | 分析上传的视频内容 |
| `/api/v1/media/video/{file_id}` | DELETE | 删除上传的文件 |

### 支持的文件类型

**视频格式**:
- MP4 (video/mp4)
- MOV (video/quicktime)
- AVI (video/x-msvideo)
- WebM (video/webm)

**图片格式**:
- JPEG (image/jpeg)
- PNG (image/png)
- WebP (image/webp)

### 文件大小限制

- 默认最大文件大小: 500MB
- 可通过 `MAX_VIDEO_SIZE_MB` 环境变量配置

### 视频分析流程

1. 用户通过前端上传视频文件
2. 后端保存文件并生成唯一 `file_id`
3. 返回可访问的 URL 给前端
4. 前端调用分析 API，后端将视频 URL 发送给智谱AI
5. 智谱AI 使用 `glm-4.1v-thinking` 模型分析视频内容
6. 返回文化风险评估结果

### 分析结果结构

```json
{
  "riskLevel": "low|medium|high",
  "riskType": "cultural_conflict|religious_sensitivity|...",
  "description": "详细描述",
  "severity": 0-100,
  "suggestions": ["建议1", "建议2"],
  "affectedRegions": ["Indonesia", "Malaysia"]
}
```

### 错误处理

如果智谱AI调用失败，系统会返回模拟数据以保证用户体验，前端会显示 "(MOCK)" 标识。

### 配置项

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| UPLOAD_DIR | 上传文件根目录 | ./uploads |
| VIDEO_DIR | 视频文件目录 | ./uploads/videos |
| MAX_VIDEO_SIZE_MB | 最大文件大小(MB) | 500 |
| ALLOWED_VIDEO_TYPES | 允许的视频类型 | mp4, mov, avi, webm |
| ALLOWED_IMAGE_TYPES | 允许的图片类型 | jpeg, png, webp |

## 数据库迁移

### 创建迁移
```bash
alembic revision --autogenerate -m "描述信息"
```

### 执行迁移
```bash
alembic upgrade head
```

### 回滚迁移
```bash
alembic downgrade -1
```

## 测试

### 运行测试
```bash
pytest app/tests/ -v
```

### 测试覆盖率
```bash
pytest app/tests/ -v --cov=app --cov-report=html
```

## 日志

日志文件位于 `logs/app.log`，采用 JSON 格式:

```json
{
    "timestamp": "2024-01-01T00:00:00Z",
    "level": "INFO",
    "logger": "app.main",
    "message": "Application started",
    "module": "main",
    "function": "startup",
    "line": 50
}
```

## 健康检查

- `/health` - 完整健康检查（含数据库连接检查）
- `/health/ready` - 就绪探针（Kubernetes）
- `/health/live` - 存活探针（Kubernetes）

健康检查响应示例:
```json
{
    "status": "healthy",
    "database": "connected",
    "timestamp": "2024-01-01T00:00:00Z"
}
```

## 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| SECRET_KEY | JWT 密钥 (生产环境必填) | - |
| DATABASE_URL | 数据库连接 | sqlite:///./test.db |
| ZHIPU_API_KEY | 智谱AI密钥 | - |
| ENVIRONMENT | 运行环境 | development |
| ACCESS_TOKEN_EXPIRE_MINUTES | Token有效期(分钟) | 30 |
| LOGIN_RATE_LIMIT_PER_MINUTE | 登录限流次数 | 5 |
| MAX_VIDEO_SIZE_MB | 视频文件最大大小(MB) | 500 |

## CI/CD

项目使用 GitHub Actions 进行持续集成:

- **触发条件**: push 到 main 分支，或 Pull Request
- **测试**: 自动运行 pytest
- **构建**: 构建 Docker 镜像
- **部署**: 自动部署到生产环境

配置文件: `.github/workflows/ci.yml`

## 前端页面

| 页面 | 文件 | 说明 |
|------|------|------|
| 主控制台 | CultureSenseAI.html | AI决策参谋、数据看板、ROI模拟 |
| 登录 | login.html | 用户登录 |
| 专家登录 | expert-login.html | 专家专用登录入口 |
| 管理员 | admin.html | 管理员入口 |
| 管理仪表盘 | admin_dashboard.html | 管理员仪表盘、专家-企业配对管理 |
| 工单管理 | tickets.html | 工单提交和管理 |
| 专家服务 | expert-service.html | 专家工作台 |
| 实时支持 | live-support.html | 在线客服聊天 |
| API测试 | api_test.html | API测试工具 |

## 常见问题

### 1. 数据库连接失败
检查 DATABASE_URL 配置是否正确

### 2. JWT Token 无效
检查 SECRET_KEY 是否配置，确保生产环境使用强密钥

### 3. 智谱AI调用失败
检查 ZHIPU_API_KEY 是否正确配置

### 4. 登录频繁失败
检查是否触发了登录限流，等待一分钟后重试

### 5. 数据库迁移失败
确保数据库文件有写入权限，检查迁移脚本是否正确

### 6. 视频上传失败
检查文件大小是否超过限制 (默认500MB)，确认文件类型是否支持

### 7. 视频分析返回模拟数据
检查 ZHIPU_API_KEY 是否正确配置，智谱AI视频分析服务是否可用

## 开发规范

### 代码风格

- 使用 Python 类型注解
- 遵循 PEP 8 规范
- 函数和类添加文档字符串

### 提交规范

- `feat`: 新功能
- `fix`: 修复bug
- `docs`: 文档更新
- `refactor`: 代码重构
- `test`: 测试相关

### 分支管理

- `main`: 生产分支
- `develop`: 开发分支
- `feature/*`: 功能分支
- `hotfix/*`: 热修复分支

## 专家-企业配对系统

### 功能概述

专家-企业配对系统允许平台管理员为企业和专家建立服务关系，实现工单的精准分配。

### 数据模型

```python
class ExpertEnterprisePairing(Base):
    id: int                    # 配对ID
    expert_id: int             # 专家ID
    enterprise_id: int         # 企业ID
    status: str                # 配对状态 (active/inactive)
    notes: str                 # 备注信息
    created_at: datetime       # 创建时间
    updated_at: datetime       # 更新时间
```

### API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/v1/expert-enterprise-pairings` | GET | 获取配对列表 |
| `/api/v1/expert-enterprise-pairings` | POST | 创建新配对 |
| `/api/v1/expert-enterprise-pairings/{id}` | GET | 获取配对详情 |
| `/api/v1/expert-enterprise-pairings/{id}` | PUT | 更新配对信息 |
| `/api/v1/expert-enterprise-pairings/{id}` | DELETE | 删除配对 |

### 使用场景

1. **工单分配优化**: 企业的工单优先分配给配对的专家
2. **服务关系管理**: 管理专家与企业的长期服务关系
3. **专业领域匹配**: 根据专家专长和企业需求进行配对

### 前端管理

管理员可通过 `admin_dashboard.html` 页面的"专家-企业配对"模块进行可视化管理：
- 查看所有配对关系
- 创建新的配对
- 编辑配对状态和备注
- 删除配对关系

## ROI模拟计算系统

### 功能概述

ROI模拟计算系统提供多平台广告投放的ROI预测和优化建议，支持TikTok、Shopee、Lazada、Instagram等平台。

### API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/v1/roi/simulate` | POST | 执行ROI模拟计算 |

### 请求参数

```json
{
  "budget": 50000,        // 总预算 (1000-1000000)
  "tiktok": 60,           // TikTok占比百分比
  "shopee": 20,           // Shopee占比百分比
  "lazada": 10,           // Lazada占比百分比
  "instagram": 10         // Instagram占比百分比
}
```

### 响应结构

```json
{
  "total_budget": 50000,
  "roas": 3.85,
  "estimated_revenue": 192500,
  "platforms": [
    {
      "platform": "TikTok",
      "percentage": 60,
      "budget_allocation": 30000,
      "estimated_revenue": 120000,
      "roas": 4.0,
      "conversion_rate": 3.5,
      "ctr": 2.5
    }
  ],
  "attribution_breakdown": {
    "first_touch": {"tiktok": 0.24, "shopee": 0.08},
    "last_touch": {"tiktok": 0.21, "shopee": 0.07},
    "multi_touch": {"tiktok": 0.15, "shopee": 0.05}
  },
  "recommendations": [
    "当前ROAS(3.85)表现优秀，建议保持当前投放策略"
  ],
  "confidence_score": 0.88
}
```

### 计算逻辑

1. **基础ROAS**: 根据各平台历史数据设定基础ROAS值
   - TikTok: 3.5
   - Shopee: 2.8
   - Lazada: 2.5
   - Instagram: 3.2

2. **优化因子**: 根据平台占比调整ROAS
   - TikTok最佳占比: 50-70%
   - Shopee最佳占比: 20-35%
   - Lazada最佳占比: 10-25%
   - Instagram最佳占比: 10-20%

3. **预算因子**: 预算越高，规模效应越明显

4. **归因分析**: 提供首次触点、最后触点、多触点归因

### 前端集成

在 `CultureSenseAI.html` 的"因果归因 ROI"模块中：
- 多平台占比滑块控制
- 实时ROAS计算
- 平台占比总和验证 (必须为100%)
- 后端API调用获取精确计算结果

## 专家登录入口

### 功能概述

为专家客服提供独立的登录入口，与普通用户登录分离。

### 访问路径

- 专家登录页面: `/expert/login`
- 专家服务页面: `/expert/service`

### 认证流程

1. 专家访问 `/expert/login` 页面
2. 输入用户名和密码
3. 后端验证用户是否为专家
4. 验证通过后重定向到专家服务页面
5. 设置专家身份标识的JWT Token

### 权限验证

```python
# 验证用户是否为专家
expert_profile = crud_expert.get_by_user_id(db, user.id)
if not expert_profile:
    return HTMLResponse(content="该用户不是专家，请使用普通用户登录入口")
```
