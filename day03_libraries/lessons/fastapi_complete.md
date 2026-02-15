# Day 3 - FastAPI 完整开发指南

## 1. 项目结构

```
fastapi_project/
├── app/
│   ├── __init__.py
│   ├── main.py              # 应用入口
│   ├── config.py            # 配置管理
│   ├── database.py          # 数据库连接
│   ├── models/              # SQLAlchemy模型
│   │   ├── __init__.py
│   │   └── user.py
│   ├── schemas/             # Pydantic模型
│   │   ├── __init__.py
│   │   └── user.py
│   ├── routers/             # API路由
│   │   ├── __init__.py
│   │   └── users.py
│   ├── services/            # 业务逻辑
│   │   ├── __init__.py
│   │   └── user_service.py
│   └── dependencies.py      # 依赖注入
├── tests/
│   ├── __init__.py
│   └── test_users.py
├── alembic/                 # 数据库迁移
├── requirements.txt
└── docker-compose.yml
```

## 2. 完整代码实现

### app/schemas/user.py
```python
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional

class UserBase(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    is_active: bool = True

class UserCreate(UserBase):
    password: str = Field(..., min_length=8)

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    is_active: Optional[bool] = None

class UserInDB(UserBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

class User(UserInDB):
    """返回给客户端的用户模型（不包含密码）"""
    pass
```

### app/models/user.py
```python
from sqlalchemy import Column, Integer, String, Boolean, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from app.database import Base

class User(Base):
    __tablename__ = "users"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        server_default=func.now(), 
        onupdate=func.now()
    )
```

### app/database.py
```python
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
import os

# 同步数据库（用于Alembic迁移）
SQLALCHEMY_DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql://user:password@localhost/dbname"
)

engine = create_engine(SQLALCHEMY_DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 异步数据库（用于应用）
ASYNC_DATABASE_URL = os.getenv(
    "ASYNC_DATABASE_URL",
    "postgresql+asyncpg://user:password@localhost/dbname"
)

async_engine = create_async_engine(ASYNC_DATABASE_URL, echo=True)
AsyncSessionLocal = async_sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)

Base = declarative_base()

# 依赖注入
async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
```

### app/services/user_service.py
```python
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from passlib.context import CryptContext
from app.models.user import User as UserModel
from app.schemas.user import UserCreate, UserUpdate

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    def _hash_password(self, password: str) -> str:
        return pwd_context.hash(password)
    
    async def create_user(self, user_data: UserCreate) -> UserModel:
        # 检查邮箱是否已存在
        existing = await self.get_user_by_email(user_data.email)
        if existing:
            raise ValueError("Email already registered")
        
        db_user = UserModel(
            email=user_data.email,
            username=user_data.username,
            hashed_password=self._hash_password(user_data.password),
            is_active=user_data.is_active
        )
        
        self.db.add(db_user)
        await self.db.flush()
        await self.db.refresh(db_user)
        return db_user
    
    async def get_user_by_id(self, user_id: int) -> Optional[UserModel]:
        result = await self.db.execute(
            select(UserModel).where(UserModel.id == user_id)
        )
        return result.scalar_one_or_none()
    
    async def get_user_by_email(self, email: str) -> Optional[UserModel]:
        result = await self.db.execute(
            select(UserModel).where(UserModel.email == email)
        )
        return result.scalar_one_or_none()
    
    async def get_users(
        self, 
        skip: int = 0, 
        limit: int = 100,
        is_active: Optional[bool] = None
    ) -> List[UserModel]:
        query = select(UserModel)
        
        if is_active is not None:
            query = query.where(UserModel.is_active == is_active)
        
        query = query.offset(skip).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())
    
    async def update_user(
        self, 
        user_id: int, 
        user_data: UserUpdate
    ) -> Optional[UserModel]:
        db_user = await self.get_user_by_id(user_id)
        if not db_user:
            return None
        
        update_data = user_data.model_dump(exclude_unset=True)
        
        for field, value in update_data.items():
            setattr(db_user, field, value)
        
        await self.db.flush()
        await self.db.refresh(db_user)
        return db_user
    
    async def delete_user(self, user_id: int) -> bool:
        db_user = await self.get_user_by_id(user_id)
        if not db_user:
            return False
        
        await self.db.delete(db_user)
        return True
```

### app/routers/users.py
```python
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.user import User, UserCreate, UserUpdate
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"])

@router.post("/", response_model=User, status_code=status.HTTP_201_CREATED)
async def create_user(
    user: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """创建新用户"""
    service = UserService(db)
    try:
        db_user = await service.create_user(user)
        return db_user
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/", response_model=List[User])
async def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    is_active: bool = None,
    db: AsyncSession = Depends(get_db)
):
    """获取用户列表"""
    service = UserService(db)
    users = await service.get_users(skip=skip, limit=limit, is_active=is_active)
    return users

@router.get("/{user_id}", response_model=User)
async def get_user(
    user_id: int,
    db: AsyncSession = Depends(get_db)
):
    """获取指定用户"""
    service = UserService(db)
    user = await service.get_user_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user

@router.patch("/{user_id}", response_model=User)
async def update_user(
    user_id: int,
    user_update: UserUpdate,
    db: AsyncSession = Depends(get_db)
):
    """更新用户信息"""
    service = UserService(db)
    user = await service.update_user(user_id, user_update)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    db: AsyncSession = Depends(get_db)
):
    """删除用户"""
    service = UserService(db)
    success = await service.delete_user(user_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return None
```

### app/main.py
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.routers import users
from app.database import async_engine, Base

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时创建表（生产环境应使用Alembic）
    async with async_engine.begin() as conn:
        # await conn.run_sync(Base.metadata.create_all)
        pass
    yield
    # 关闭时清理
    await async_engine.dispose()

app = FastAPI(
    title="User Management API",
    description="A complete RESTful API for user management",
    version="1.0.0",
    lifespan=lifespan
)

# CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(users.router)

@app.get("/")
async def root():
    return {"message": "Welcome to User Management API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
```

### tests/test_users.py
```python
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.main import app
from app.database import get_db, Base
from app.models.user import User

# 测试数据库
TEST_DATABASE_URL = "postgresql+asyncpg://user:password@localhost/test_db"

engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
TestingSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def override_get_db():
    async with TestingSessionLocal() as session:
        yield session

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(autouse=True)
async def setup_database():
    """每个测试前创建表，测试后删除"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest.fixture
async def client():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

@pytest.fixture
async def test_user(client):
    """创建测试用户"""
    user_data = {
        "email": "test@example.com",
        "username": "testuser",
        "password": "password123"
    }
    response = await client.post("/users/", json=user_data)
    return response.json()

class TestUserCreation:
    async def test_create_user_success(self, client):
        response = await client.post("/users/", json={
            "email": "new@example.com",
            "username": "newuser",
            "password": "password123"
        })
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "new@example.com"
        assert data["username"] == "newuser"
        assert "password" not in data
    
    async def test_create_user_duplicate_email(self, client, test_user):
        response = await client.post("/users/", json={
            "email": "test@example.com",  # 已存在
            "username": "another",
            "password": "password123"
        })
        assert response.status_code == 400

class TestUserRetrieval:
    async def test_get_user(self, client, test_user):
        user_id = test_user["id"]
        response = await client.get(f"/users/{user_id}")
        assert response.status_code == 200
        assert response.json()["email"] == "test@example.com"
    
    async def test_get_user_not_found(self, client):
        response = await client.get("/users/99999")
        assert response.status_code == 404
    
    async def test_list_users(self, client, test_user):
        response = await client.get("/users/")
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1

class TestUserUpdate:
    async def test_update_user(self, client, test_user):
        user_id = test_user["id"]
        response = await client.patch(f"/users/{user_id}", json={
            "username": "updated_name"
        })
        assert response.status_code == 200
        assert response.json()["username"] == "updated_name"

class TestUserDeletion:
    async def test_delete_user(self, client, test_user):
        user_id = test_user["id"]
        response = await client.delete(f"/users/{user_id}")
        assert response.status_code == 204
        
        # 验证已删除
        response = await client.get(f"/users/{user_id}")
        assert response.status_code == 404
```

### requirements.txt
```
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic[email]==2.5.0
sqlalchemy[asyncio]==2.0.23
asyncpg==0.29.0
alembic==1.12.1
passlib[bcrypt]==1.7.4
python-jose[cryptography]==3.3.0
python-multipart==0.0.6
httpx==0.25.2
pytest==7.4.3
pytest-asyncio==0.21.1
```

## 3. 运行项目

```bash
# 1. 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 运行数据库（Docker）
docker-compose up -d postgres

# 4. 运行迁移
alembic upgrade head

# 5. 启动服务
uvicorn app.main:app --reload

# 6. 运行测试
pytest tests/ -v
```

---

这个完整的FastAPI项目展示了：
- 清晰的MVC分层架构
- 异步数据库操作
- 依赖注入
- 数据验证
- 完整的测试覆盖
- 生产就绪的代码结构
