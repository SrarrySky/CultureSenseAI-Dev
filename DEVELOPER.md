# CultureSenseAI 开发者文档

## 项目概述

CultureSenseAI 是一个企业文化感知AI平台，提供企业管理和AI分析功能。

## 技术栈

- **后端框架**: FastAPI (Python 3.11+)
- **数据库**: SQLite (开发) / PostgreSQL (生产)
- **ORM**: SQLAlchemy
- **认证**: JWT Token
- **AI服务**: 智谱AI API

## 项目结构

```
CultureSenseAI-Dev/
├── app/
│   ├── api/                 # API 路由
│   │   ├── v1/              # v1 版本 API
│   │   │   ├── endpoints/   # 端点实现
│   │   │   └── api.py       # 路由注册
│   │   ├── deps.py          # 依赖注入
│   │   └── admin_deps.py    # 管理员依赖
│   ├── core/                # 核心配置
│   │   ├── config.py        # 配置管理
│   │   ├── logging.py       # 日志配置
│   │   └── middleware.py    # 中间件
│   ├── db/                  # 数据库
│   │   ├── models.py        # 数据模型
│   │   ├── crud.py          # CRUD 操作
│   │   └── session.py       # 会话管理
│   ├── schemas/             # Pydantic 模型
│   ├── services/            # 业务服务
│   ├── tests/               # 测试用例
│   └── main.py              # 应用入口
├── alembic/                 # 数据库迁移
├── pages/                   # 前端页面
├── static/                  # 静态资源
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

- `/health` - 完整健康检查（含数据库）
- `/health/ready` - 就绪探针（Kubernetes）
- `/health/live` - 存活探针（Kubernetes）

## 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| SECRET_KEY | JWT 密钥 | - |
| DATABASE_URL | 数据库连接 | sqlite:///./test.db |
| ZHIPU_API_KEY | 智谱AI密钥 | - |
| ENVIRONMENT | 运行环境 | development |
| ACCESS_TOKEN_EXPIRE_MINUTES | Token有效期(分钟) | 30 |

## 常见问题

### 1. 数据库连接失败
检查 DATABASE_URL 配置是否正确

### 2. JWT Token 无效
检查 SECRET_KEY 是否配置，确保生产环境使用强密钥

### 3. 智谱AI调用失败
检查 ZHIPU_API_KEY 是否正确配置
