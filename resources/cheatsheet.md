# Python 精通速查表

## 生成器与迭代器

```python
# 自定义迭代器
class MyIterator:
    def __iter__(self): return self
    def __next__(self): ...

# 生成器函数
def my_gen():
    yield value

# 生成器表达式
(x**2 for x in range(10))

# yield from
def delegating_gen():
    yield from other_gen()

# 预激协程
def coro():
    value = yield
    ...
c = coro(); next(c)  # 预激
c.send(value)
```

## 装饰器

```python
# 基础装饰器
from functools import wraps

def decorator(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        # 前置处理
        result = func(*args, **kwargs)
        # 后置处理
        return result
    return wrapper

# 带参数的装饰器
def decorator_with_args(arg1, arg2):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 使用 arg1, arg2
            return func(*args, **kwargs)
        return wrapper
    return decorator

# 类装饰器
def class_decorator(cls):
    class Wrapper:
        def __init__(self, *args, **kwargs):
            self._wrapped = cls(*args, **kwargs)
    return Wrapper
```

## 描述符

```python
class Validator:
    def __set_name__(self, owner, name):
        self.name = name
        self.private_name = f"_{name}"
    
    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        return getattr(instance, self.private_name, None)
    
    def __set__(self, instance, value):
        setattr(instance, self.private_name, value)

class MyClass:
    attr = Validator()
```

## 并发编程

```python
# 线程池
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(max_workers=4) as executor:
    results = executor.map(func, items)

# 异步
import asyncio

async def main():
    task = asyncio.create_task(coro())
    await asyncio.gather(task1, task2)

asyncio.run(main())

# 异步上下文管理器
async def __aenter__(self): ...
async def __aexit__(self, ...): ...
```

## 设计模式速查

| 模式 | 用途 | Python实现 |
|------|------|-----------|
| 单例 | 唯一实例 | `__new__` / 元类 / 模块 |
| 工厂 | 创建对象 | 类方法 / 注册表 |
| 建造者 | 分步构建 | 流畅接口 |
| 装饰器 | 动态添加职责 | `@decorator` |
| 观察者 | 事件订阅 | 回调列表 |
| 策略 | 算法互换 | 函数 / 类 |

## FastAPI 速查

```python
from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel

app = FastAPI()

# 路由
@app.get("/items/{item_id}")
async def read_item(item_id: int, q: str = None):
    return {"item_id": item_id, "q": q}

# 请求体验证
class Item(BaseModel):
    name: str
    price: float

@app.post("/items/")
async def create_item(item: Item):
    return item

# 依赖注入
async def get_db():
    db = Session()
    try:
        yield db
    finally:
        db.close()

@app.get("/users/")
async def read_users(db: Session = Depends(get_db)):
    ...
```

## SQLAlchemy 2.0 速查

```python
from sqlalchemy.orm import Mapped, mapped_column, DeclarativeBase

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)

# 异步操作
from sqlalchemy.ext.asyncio import AsyncSession

async def get_user(session: AsyncSession, user_id: int):
    result = await session.execute(
        select(User).where(User.id == user_id)
    )
    return result.scalar_one_or_none()
```

## 常用命令

```bash
# Poetry
poetry init                    # 初始化
poetry add package            # 添加依赖
poetry add --group dev pytest # 添加开发依赖
poetry install                # 安装依赖
poetry shell                  # 进入虚拟环境
poetry run command            # 运行命令

# 代码质量
black src tests               # 格式化
isort src tests               # 导入排序
ruff check src tests          # 代码检查
mypy src                      # 类型检查
pytest                        # 运行测试

# Docker
docker build -t myapp .       # 构建镜像
docker-compose up -d          # 启动服务
docker-compose down           # 停止服务
```

## 性能优化清单

- [ ] 使用 `__slots__` 减少内存占用
- [ ] 使用生成器处理大数据
- [ ] 使用 `lru_cache` 缓存结果
- [ ] 使用 `set/dict` 进行查找
- [ ] 使用 `local` 变量加速循环
- [ ] 选择合适的并发模型
- [ ] 使用 `NumPy` 进行数值计算
