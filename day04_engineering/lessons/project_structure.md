# Day 4 - Python工程实践与项目结构

## 1. 项目目录结构最佳实践

### 标准Python项目结构

```
my_project/
├── src/                          # 源代码目录
│   └── my_project/
│       ├── __init__.py
│       ├── __main__.py          # python -m my_project 入口
│       ├── api/                 # API接口层
│       │   ├── __init__.py
│       │   └── routes.py
│       ├── core/                # 核心业务逻辑
│       │   ├── __init__.py
│       │   └── domain.py
│       ├── infrastructure/      # 基础设施
│       │   ├── __init__.py
│       │   ├── database.py
│       │   └── cache.py
│       └── utils/               # 工具函数
│           ├── __init__.py
│           └── helpers.py
├── tests/                        # 测试目录
│   ├── __init__.py
│   ├── conftest.py              # pytest fixtures
│   ├── unit/                    # 单元测试
│   ├── integration/             # 集成测试
│   └── e2e/                     # 端到端测试
├── docs/                         # 文档
│   ├── architecture.md
│   └── api.md
├── scripts/                      # 脚本
│   ├── setup.sh
│   └── deploy.sh
├── .github/                      # GitHub配置
│   └── workflows/
│       └── ci.yml
├── .gitignore
├── .dockerignore
├── Dockerfile
├── docker-compose.yml
├── Makefile                      # 常用命令
├── pyproject.toml               # 现代Python项目配置
├── README.md
└── LICENSE
```

### pyproject.toml 完整配置

```toml
[build-system]
requires = ["poetry-core>=1.0.0"]
build-backend = "poetry.core.masonry.api"

[tool.poetry]
name = "my-project"
version = "0.1.0"
description = "A production-ready Python project"
authors = ["Your Name <email@example.com>"]
readme = "README.md"
license = "MIT"
packages = [{include = "my_project", from = "src"}]

[tool.poetry.dependencies]
python = "^3.10"
pydantic = "^2.5.0"
pydantic-settings = "^2.1.0"
structlog = "^23.2.0"

[tool.poetry.group.dev.dependencies]
pytest = "^7.4.0"
pytest-asyncio = "^0.21.0"
pytest-cov = "^4.1.0"
black = "^23.11.0"
isort = "^5.12.0"
flake8 = "^6.1.0"
mypy = "^1.7.0"
pre-commit = "^3.6.0"

[tool.poetry.group.test.dependencies]
httpx = "^0.25.0"
faker = "^20.1.0"

[tool.black]
line-length = 88
target-version = ['py310']
include = '\.pyi?$'

[tool.isort]
profile = "black"
multi_line_output = 3
line_length = 88

[tool.mypy]
python_version = "3.10"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
disallow_incomplete_defs = true
check_untyped_defs = true
no_implicit_optional = true
warn_redundant_casts = true
warn_unused_ignores = true
show_error_codes = true

[tool.pytest.ini_options]
minversion = "7.0"
testpaths = ["tests"]
asyncio_mode = "auto"
addopts = "-v --tb=short --strict-markers"
markers = [
    "slow: marks tests as slow",
    "integration: marks tests as integration tests",
]

[tool.coverage.run]
source = ["src"]
omit = ["*/tests/*", "*/test_*"]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "def __repr__",
    "raise AssertionError",
    "raise NotImplementedError",
]
```

## 2. 配置管理

### Pydantic Settings

```python
# src/my_project/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, validator
from functools import lru_cache
from typing import Literal

class DatabaseSettings(BaseSettings):
    """数据库配置"""
    url: str = Field(default="postgresql://localhost/db", alias="DATABASE_URL")
    pool_size: int = Field(default=5, alias="DB_POOL_SIZE")
    max_overflow: int = Field(default=10, alias="DB_MAX_OVERFLOW")
    echo: bool = Field(default=False, alias="DB_ECHO")

class CacheSettings(BaseSettings):
    """缓存配置"""
    type: Literal["redis", "memory"] = Field(default="memory", alias="CACHE_TYPE")
    url: str = Field(default="redis://localhost:6379", alias="CACHE_URL")
    ttl: int = Field(default=3600, alias="CACHE_TTL")

class LoggingSettings(BaseSettings):
    """日志配置"""
    level: str = Field(default="INFO", alias="LOG_LEVEL")
    format: str = Field(
        default="json", 
        alias="LOG_FORMAT",
        description="json or console"
    )

class Settings(BaseSettings):
    """应用主配置"""
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    app_name: str = Field(default="My Project", alias="APP_NAME")
    debug: bool = Field(default=False, alias="DEBUG")
    env: Literal["development", "staging", "production"] = "development"
    
    database: DatabaseSettings = DatabaseSettings()
    cache: CacheSettings = CacheSettings()
    logging: LoggingSettings = LoggingSettings()
    
    @validator("debug", pre=True)
    def parse_debug(cls, v):
        if isinstance(v, str):
            return v.lower() in ("true", "1", "yes")
        return bool(v)

@lru_cache()
def get_settings() -> Settings:
    """获取配置单例"""
    return Settings()

# 使用
# from my_project.config import get_settings
# settings = get_settings()
# db_url = settings.database.url
```

### 环境配置示例

```bash
# .env.development
APP_NAME="My Project (Dev)"
DEBUG=true
ENV=development
DATABASE_URL=postgresql://dev_user:dev_pass@localhost:5432/dev_db
LOG_LEVEL=DEBUG
LOG_FORMAT=console

# .env.production
APP_NAME="My Project"
DEBUG=false
ENV=production
DATABASE_URL=postgresql://prod_user:${DB_PASSWORD}@db.internal:5432/prod_db
LOG_LEVEL=WARNING
LOG_FORMAT=json
CACHE_TYPE=redis
CACHE_URL=redis://redis.internal:6379
```

## 3. 日志系统

### 结构化日志配置

```python
# src/my_project/logging_config.py
import logging
import sys
from typing import Any

import structlog
from pythonjsonlogger import jsonlogger

def configure_logging(log_level: str = "INFO", log_format: str = "console"):
    """配置结构化日志"""
    
    shared_processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.stdlib.ExtraAdder(),
    ]
    
    if log_format == "json":
        # JSON格式（生产环境）
        structlog.configure(
            processors=shared_processors + [
                structlog.processors.dict_tracebacks,
                structlog.processors.JSONRenderer()
            ],
            wrapper_class=structlog.make_filtering_bound_logger(
                getattr(logging, log_level)
            ),
            context_class=dict,
            logger_factory=structlog.PrintLoggerFactory(),
            cache_logger_on_first_use=True,
        )
    else:
        # 控制台格式（开发环境）
        structlog.configure(
            processors=shared_processors + [
                structlog.dev.ConsoleRenderer(colors=True)
            ],
            wrapper_class=structlog.make_filtering_bound_logger(
                getattr(logging, log_level)
            ),
            context_class=dict,
            logger_factory=structlog.PrintLoggerFactory(),
            cache_logger_on_first_use=True,
        )
    
    # 配置标准库日志
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level),
    )

# 使用示例
logger = structlog.get_logger()

# 简单日志
logger.info("user_logged_in", user_id=123)

# 绑定上下文
bound_logger = logger.bind(request_id="abc-123")
bound_logger.info("processing_request", path="/api/users")

# 使用上下文变量
import structlog.contextvars

structlog.contextvars.bind_contextvars(request_id="xyz-789")
logger.info("handling_request")  # 自动包含 request_id
```

## 4. 异常处理

### 自定义异常体系

```python
# src/my_project/exceptions.py
class AppException(Exception):
    """应用基础异常"""
    
    def __init__(self, message: str, code: str = None, details: dict = None):
        super().__init__(message)
        self.message = message
        self.code = code or "INTERNAL_ERROR"
        self.details = details or {}

class ValidationError(AppException):
    """验证错误"""
    def __init__(self, message: str, details: dict = None):
        super().__init__(message, code="VALIDATION_ERROR", details=details)

class NotFoundError(AppException):
    """资源不存在"""
    def __init__(self, resource: str, identifier: str):
        super().__init__(
            message=f"{resource} not found: {identifier}",
            code="NOT_FOUND",
            details={"resource": resource, "id": identifier}
        )

class AuthenticationError(AppException):
    """认证失败"""
    def __init__(self, message: str = "Authentication failed"):
        super().__init__(message, code="UNAUTHORIZED")

# 全局异常处理（FastAPI示例）
from fastapi import Request, FastAPI
from fastapi.responses import JSONResponse

app = FastAPI()

@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    status_code = 500
    if isinstance(exc, ValidationError):
        status_code = 400
    elif isinstance(exc, NotFoundError):
        status_code = 404
    elif isinstance(exc, AuthenticationError):
        status_code = 401
    
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details
            }
        }
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    # 记录未处理异常
    logger = structlog.get_logger()
    logger.error(
        "unhandled_exception",
        error=str(exc),
        exc_info=True
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred"
            }
        }
    )
```

## 5. Makefile 常用命令

```makefile
.PHONY: install test lint format clean docker-build docker-run

PYTHON = python
PIP = pip
POETRY = poetry

install:
	$(POETRY) install

test:
	$(POETRY) run pytest tests/ -v --cov=src --cov-report=term-missing

test-unit:
	$(POETRY) run pytest tests/unit/ -v

test-integration:
	$(POETRY) run pytest tests/integration/ -v -m integration

lint:
	$(POETRY) run flake8 src tests
	$(POETRY) run mypy src

format:
	$(POETRY) run black src tests
	$(POETRY) run isort src tests

format-check:
	$(POETRY) run black --check src tests
	$(POETRY) run isort --check-only src tests

type-check:
	$(POETRY) run mypy src

security-check:
	$(POETRY) run bandit -r src

pre-commit:
	$(POETRY) run pre-commit run --all-files

clean:
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name ".pytest_cache" -delete
	find . -type d -name ".mypy_cache" -delete
	find . -type d -name "*.egg-info" -delete

docker-build:
	docker build -t my-project:latest .

docker-run:
	docker-compose up -d

docker-stop:
	docker-compose down

migration:
	$(POETRY) run alembic revision --autogenerate -m "$(message)"

migrate:
	$(POETRY) run alembic upgrade head

run:
	$(POETRY) run uvicorn src.my_project.main:app --reload

all: install lint type-check test
```

---

这些实践将帮助你构建专业、可维护的Python项目。
