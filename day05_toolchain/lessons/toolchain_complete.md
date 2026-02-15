# Day 5 - Python 开发工具链

## 1. 包管理工具对比

### pip vs Poetry vs PDM

```bash
# ============ pip (传统) ============
# requirements.txt
pip install -r requirements.txt
pip freeze > requirements.txt  # 锁定依赖

# 缺点：
# - 没有 lock 文件，依赖版本可能不一致
# - 没有内置的虚拟环境管理
# - 依赖和开发依赖混在一起

# ============ Poetry (推荐) ============
# 安装
pip install poetry

# 初始化项目
poetry new my-project
cd my-project && poetry init

# 添加依赖
poetry add fastapi sqlalchemy
poetry add --group dev pytest black mypy

# 安装所有依赖
poetry install

# 激活虚拟环境
poetry shell

# 运行命令
poetry run python main.py
poetry run pytest

# 锁定依赖
poetry lock

# 导出 requirements.txt
poetry export -f requirements.txt --output requirements.txt

# ============ PDM (现代替代) ============
# 安装
pip install pdm

# 初始化
pdm init

# 添加依赖
pdm add fastapi
pdm add -dG dev pytest

# 使用
eval $(pdm venv activate)
pdm run python main.py
```

### Poetry 完整配置

```toml
# pyproject.toml
[tool.poetry]
name = "my-project"
version = "0.1.0"
description = ""
authors = ["Your Name <you@example.com>"]
readme = "README.md"
packages = [{include = "my_project", from = "src"}]

[tool.poetry.dependencies]
python = "^3.10"
fastapi = "^0.104.0"
pydantic = "^2.5.0"

[tool.poetry.group.dev.dependencies]
pytest = "^7.4.0"
black = "^23.11.0"

# poetry.lock 文件确保所有环境使用完全相同的依赖版本
```

## 2. 虚拟环境管理

```bash
# ============ venv (标准库) ============
python -m venv .venv

# Linux/Mac
source .venv/bin/activate

# Windows
.venv\Scripts\activate

# 退出
deactivate

# ============ pyenv + pyenv-virtualenv ============
# 安装指定Python版本
pyenv install 3.11.6

# 创建虚拟环境
pyenv virtualenv 3.11.6 my-project

# 激活
pyenv activate my-project

# 项目自动切换
# 在项目根目录创建 .python-version
echo "my-project" > .python-version

# ============ direnv (自动激活) ============
# .envrc
layout_poetry
# 或
layout_python python3
```

## 3. 代码质量保证工具

### Black - 代码格式化

```toml
# pyproject.toml
[tool.black]
line-length = 88
target-version = ['py310', 'py311']
include = '\.pyi?$'
extend-exclude = '''
/(
  # directories
  \.eggs
  | \.git
  | \.hg
  | \.mypy_cache
  | \.tox
  | \.venv
  | build
  | dist
)/
'''
```

```bash
# 格式化
black src tests

# 检查
black --check src tests

# 查看差异
diff -u <(cat src/main.py) <(black - src/main.py)
```

### isort - 导入排序

```toml
# pyproject.toml
[tool.isort]
profile = "black"
multi_line_output = 3
line_length = 88
known_first_party = ["my_project"]
known_third_party = ["fastapi", "pydantic"]
sections = ["FUTURE", "STDLIB", "THIRDPARTY", "FIRSTPARTY", "LOCALFOLDER"]
```

```bash
isort src tests
```

### Ruff (Rust编写，极速替代)

```toml
# pyproject.toml
[tool.ruff]
target-version = "py310"
line-length = 88
select = [
    "E",   # pycodestyle errors
    "F",   # Pyflakes
    "I",   # isort
    "N",   # pep8-naming
    "W",   # pycodestyle warnings
    "UP",  # pyupgrade
    "B",   # flake8-bugbear
    "C4",  # flake8-comprehensions
    "SIM", # flake8-simplify
]
ignore = ["E501"]  # 行长度由black处理

[tool.ruff.pydocstyle]
convention = "google"
```

```bash
# 检查
ruff check src tests

# 自动修复
ruff check --fix src tests

# 导入排序
ruff check --select I --fix src tests
```

### mypy - 类型检查

```toml
# pyproject.toml
[tool.mypy]
python_version = "3.10"
warn_return_any = true
warn_unused_configs = true
disallow_untyped_defs = true
disallow_incomplete_defs = true
check_untyped_defs = true
disallow_untyped_decorators = false
no_implicit_optional = true
warn_redundant_casts = true
warn_unused_ignores = true
warn_no_return = true
warn_unreachable = true
strict_equality = true
show_error_codes = true

[[tool.mypy.overrides]]
module = "tests.*"
disallow_untyped_defs = false
```

### pre-commit 钩子

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
      - id: check-json
      - id: check-toml
      - id: check-merge-conflict

  - repo: https://github.com/psf/black
    rev: 23.11.0
    hooks:
      - id: black
        language_version: python3.10

  - repo: https://github.com/pycqa/isort
    rev: 5.12.0
    hooks:
      - id: isort

  - repo: https://github.com/charliermarsh/ruff-pre-commit
    rev: v0.1.6
    hooks:
      - id: ruff
        args: [--fix, --exit-non-zero-on-fix]

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.7.0
    hooks:
      - id: mypy
        additional_dependencies: [types-all]

  - repo: https://github.com/PyCQA/bandit
    rev: 1.7.5
    hooks:
      - id: bandit
        args: ["-c", "pyproject.toml"]
        additional_dependencies: ["bandit[toml]"]
```

```bash
# 安装钩子
pre-commit install

# 手动运行所有钩子
pre-commit run --all-files

# 运行单个钩子
pre-commit run black --all-files
```

## 4. Git 工作流

### 提交规范 (Conventional Commits)

```bash
# 格式: <type>(<scope>): <subject>

# type 类型
feat:     新功能
fix:      修复
docs:     文档
style:    格式（不影响代码运行）
refactor: 重构
test:     测试
chore:    构建/工具
perf:     性能优化

# 示例
git commit -m "feat(api): add user authentication"
git commit -m "fix(db): resolve connection pool leak"
git commit -m "docs(readme): update installation instructions"
git commit -m "refactor(service): extract validation logic"
```

### commitizen 工具

```toml
# pyproject.toml
[tool.commitizen]
name = "cz_conventional_commits"
version = "0.1.0"
tag_format = "v$version"
```

```bash
# 交互式提交
pip install commitizen
cz commit

# 版本升级
cz bump

# 检查提交历史
cz check --rev-range HEAD~5..HEAD
```

### GitHub Actions CI/CD

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.10", "3.11", "3.12"]

    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_USER: test
          POSTGRES_PASSWORD: test
          POSTGRES_DB: test
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
        ports:
          - 5432:5432

    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: ${{ matrix.python-version }}

      - name: Install Poetry
        uses: snok/install-poetry@v1
        with:
          version: 1.7.0
          virtualenvs-create: true
          virtualenvs-in-project: true

      - name: Load cached venv
        id: cached-poetry-dependencies
        uses: actions/cache@v3
        with:
          path: .venv
          key: venv-${{ runner.os }}-${{ hashFiles('**/poetry.lock') }}

      - name: Install dependencies
        if: steps.cached-poetry-dependencies.outputs.cache-hit != 'true'
        run: poetry install --no-interaction --no-root

      - name: Install project
        run: poetry install --no-interaction

      - name: Run linters
        run: |
          poetry run black --check src tests
          poetry run isort --check-only src tests
          poetry run ruff check src tests

      - name: Type check
        run: poetry run mypy src

      - name: Run tests
        env:
          DATABASE_URL: postgresql://test:test@localhost:5432/test
        run: poetry run pytest tests/ -v --cov=src --cov-report=xml

      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
          fail_ci_if_error: false

  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Run safety check
        uses: pyupio/safety@2.3.5

      - name: Run bandit
        uses: PyCQA/bandit@1.7.5
        with:
          args: "-r src"
```

## 5. Docker 容器化

### Dockerfile

```dockerfile
# 多阶段构建
FROM python:3.11-slim as builder

WORKDIR /app

# 安装构建依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 安装 Poetry
RUN pip install poetry==1.7.0

# 复制依赖定义
COPY pyproject.toml poetry.lock ./

# 安装依赖（不使用虚拟环境）
RUN poetry config virtualenvs.create false \
    && poetry install --only=main --no-interaction --no-ansi

# 生产镜像
FROM python:3.11-slim as production

WORKDIR /app

# 创建非root用户
RUN groupadd -r appgroup && useradd -r -g appgroup appuser

# 从builder复制已安装的包
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# 复制应用代码
COPY --chown=appuser:appgroup src/ ./src/

# 切换到非root用户
USER appuser

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health')" || exit 1

EXPOSE 8000

CMD ["uvicorn", "src.my_project.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### docker-compose.yml

```yaml
version: '3.8'

services:
  app:
    build:
      context: .
      dockerfile: Dockerfile
      target: production
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/app
      - REDIS_URL=redis://redis:6379/0
      - LOG_LEVEL=info
    depends_on:
      - db
      - redis
    networks:
      - app-network
    restart: unless-stopped

  db:
    image: postgres:15-alpine
    volumes:
      - postgres_data:/var/lib/postgresql/data
    environment:
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
      - POSTGRES_DB=app
    ports:
      - "5432:5432"
    networks:
      - app-network
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    networks:
      - app-network
    volumes:
      - redis_data:/data

  test:
    build:
      context: .
      dockerfile: Dockerfile
      target: builder
    command: poetry run pytest tests/ -v
    environment:
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/test
    depends_on:
      - db
    networks:
      - app-network
    profiles:
      - testing

volumes:
  postgres_data:
  redis_data:

networks:
  app-network:
    driver: bridge
```

## 6. 发布到 PyPI

```toml
# pyproject.toml
[build-system]
requires = ["poetry-core>=1.0.0"]
build-backend = "poetry.core.masonry.api"

[tool.poetry]
name = "my-awesome-package"
version = "0.1.0"
description = "A short description"
readme = "README.md"
license = "MIT"
authors = ["Your Name <email@example.com>"]
homepage = "https://github.com/username/repo"
repository = "https://github.com/username/repo"
documentation = "https://github.com/username/repo#readme"
keywords = ["python", "library"]
classifiers = [
    "Development Status :: 4 - Beta",
    "Intended Audience :: Developers",
    "License :: OSI Approved :: MIT License",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
]
packages = [{include = "my_awesome_package", from = "src"}]

[[tool.poetry.source]]
name = "PyPI"
priority = "primary"
```

```bash
# 配置PyPI token
poetry config pypi-token.pypi <your-token>

# 构建
poetry build

# 发布
poetry publish

# 测试发布到 TestPyPI
poetry config repositories.testpypi https://test.pypi.org/legacy/
poetry publish -r testpypi
```

## 7. 完整开发工作流

```bash
# 1. 初始化项目
mkdir my-project && cd my-project
git init
poetry init --no-interaction --name my-project

# 2. 安装依赖
poetry add fastapi uvicorn
poetry add --group dev pytest black isort mypy ruff pre-commit

# 3. 配置工具
echo '[tool.black]' >> pyproject.toml
curl -o .pre-commit-config.yaml https://raw.githubusercontent.com/pre-commit/pre-commit/master/.pre-commit-config.yaml

# 4. 初始化 pre-commit
pre-commit install

# 5. 编写代码...

# 6. 提交前检查
pre-commit run --all-files

# 7. 运行测试
poetry run pytest

# 8. 提交代码
git add .
git commit -m "feat: implement user authentication"

# 9. 推送触发CI
git push origin main

# 10. 构建Docker镜像
docker-compose build
docker-compose up -d
```

---

掌握这些工具链，你就拥有了专业Python开发所需的全部技能！
