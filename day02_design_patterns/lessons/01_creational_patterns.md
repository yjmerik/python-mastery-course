# Day 2 - 第1课：创建型设计模式

创建型模式关注对象的创建机制，帮助我们以更灵活、可复用的方式创建对象。

## 1. 单例模式 (Singleton)

确保一个类只有一个实例，并提供一个全局访问点。

### 1.1 多种实现方式

```python
import threading
from functools import wraps

# 方式1：使用 __new__
class Singleton:
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:  # 双重检查锁定
                    cls._instance = super().__new__(cls)
        return cls._instance

# 方式2：使用元类
class SingletonMeta(type):
    _instances = {}
    _lock = threading.Lock()
    
    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            with cls._lock:
                if cls not in cls._instances:
                    cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]

class Database(metaclass=SingletonMeta):
    def __init__(self, connection_string: str = ""):
        self.connection_string = connection_string
        print(f"Initializing database: {connection_string}")

# 方式3：使用装饰器
def singleton(cls):
    instances = {}
    lock = threading.Lock()
    
    @wraps(cls)
    def wrapper(*args, **kwargs):
        if cls not in instances:
            with lock:
                if cls not in instances:
                    instances[cls] = cls(*args, **kwargs)
        return instances[cls]
    return wrapper

# 方式4：使用模块（Python推荐方式）
# 在 Python 中，模块天然是单例
# config.py
# class _Config:
#     pass
# config = _Config()
```

### 1.2 单例的变体

```python
from typing import Dict, Type

# 多例模式（Multiton）
class MultitonMeta(type):
    """为不同参数创建不同实例"""
    _instances: Dict[Type, Dict] = {}
    _lock = threading.Lock()
    
    def __call__(cls, *args, **kwargs):
        key = (args, tuple(sorted(kwargs.items())))
        
        if cls not in self._instances:
            cls._instances[cls] = {}
        
        if key not in cls._instances[cls]:
            with cls._lock:
                if key not in cls._instances[cls]:
                    cls._instances[cls][key] = super().__call__(*args, **kwargs)
        
        return cls._instances[cls][key]

# 线程本地单例
import threading

class ThreadLocalSingleton:
    _local = threading.local()
    
    def __new__(cls):
        if not hasattr(cls._local, 'instance'):
            cls._local.instance = super().__new__(cls)
        return cls._local.instance
```

## 2. 工厂模式 (Factory)

### 2.1 简单工厂

```python
from typing import Dict, Type
from abc import ABC, abstractmethod

class Notification(ABC):
    @abstractmethod
    def send(self, message: str, recipient: str) -> None:
        pass

class EmailNotification(Notification):
    def send(self, message: str, recipient: str) -> None:
        print(f"Sending email to {recipient}: {message}")

class SMSNotification(Notification):
    def send(self, message: str, recipient: str) -> None:
        print(f"Sending SMS to {recipient}: {message}")

class PushNotification(Notification):
    def send(self, message: str, recipient: str) -> None:
        print(f"Sending push notification to {recipient}: {message}")

# 简单工厂
class NotificationFactory:
    _channels: Dict[str, Type[Notification]] = {
        'email': EmailNotification,
        'sms': SMSNotification,
        'push': PushNotification
    }
    
    @classmethod
    def create(cls, channel: str) -> Notification:
        if channel not in cls._channels:
            raise ValueError(f"Unknown channel: {channel}")
        return cls._channels[channel]()
    
    @classmethod
    def register(cls, channel: str, notification_class: Type[Notification]):
        cls._channels[channel] = notification_class

# 使用
notification = NotificationFactory.create('email')
notification.send("Hello!", "user@example.com")
```

### 2.2 工厂方法

```python
from abc import ABC, abstractmethod

class Logistics(ABC):
    """创建者基类"""
    
    @abstractmethod
    def create_transport(self):
        """工厂方法"""
        pass
    
    def plan_delivery(self):
        transport = self.create_transport()
        transport.deliver()

class RoadLogistics(Logistics):
    def create_transport(self):
        return Truck()

class SeaLogistics(Logistics):
    def create_transport(self):
        return Ship()

class Transport(ABC):
    @abstractmethod
    def deliver(self):
        pass

class Truck(Transport):
    def deliver(self):
        print("Deliver by land in a box")

class Ship(Transport):
    def deliver(self):
        print("Deliver by sea in a container")
```

### 2.3 抽象工厂

```python
from abc import ABC, abstractmethod
from typing import Protocol

# 产品族：UI组件
class Button(ABC):
    @abstractmethod
    def render(self):
        pass
    
    @abstractmethod
    def on_click(self, action):
        pass

class Checkbox(ABC):
    @abstractmethod
    def render(self):
        pass
    
    @abstractmethod
    def toggle(self):
        pass

# Windows UI组件
class WindowsButton(Button):
    def render(self):
        print("Rendering Windows button")
    
    def on_click(self, action):
        print(f"Windows button executing: {action}")

class WindowsCheckbox(Checkbox):
    def render(self):
        print("Rendering Windows checkbox")
    
    def toggle(self):
        print("Windows checkbox toggled")

# Mac UI组件
class MacButton(Button):
    def render(self):
        print("Rendering Mac button")
    
    def on_click(self, action):
        print(f"Mac button executing: {action}")

class MacCheckbox(Checkbox):
    def render(self):
        print("Rendering Mac checkbox")
    
    def toggle(self):
        print("Mac checkbox toggled")

# 抽象工厂
class GUIFactory(ABC):
    @abstractmethod
    def create_button(self) -> Button:
        pass
    
    @abstractmethod
    def create_checkbox(self) -> Checkbox:
        pass

class WindowsFactory(GUIFactory):
    def create_button(self) -> Button:
        return WindowsButton()
    
    def create_checkbox(self) -> Checkbox:
        return WindowsCheckbox()

class MacFactory(GUIFactory):
    def create_button(self) -> Button:
        return MacButton()
    
    def create_checkbox(self) -> Checkbox:
        return MacCheckbox()

# 客户端代码
def create_ui(factory: GUIFactory):
    button = factory.create_button()
    checkbox = factory.create_checkbox()
    
    button.render()
    checkbox.render()
    
    return button, checkbox

# 根据配置选择工厂
import platform
factory = WindowsFactory() if platform.system() == "Windows" else MacFactory()
create_ui(factory)
```

## 3. 建造者模式 (Builder)

### 3.1 经典建造者

```python
from abc import ABC, abstractmethod
from typing import Optional
from dataclasses import dataclass

@dataclass
class Computer:
    cpu: str = ""
    memory: str = ""
    storage: str = ""
    gpu: str = ""
    motherboard: str = ""
    power_supply: str = ""
    case: str = ""

class ComputerBuilder(ABC):
    @abstractmethod
    def reset(self):
        pass
    
    @abstractmethod
    def set_cpu(self, cpu: str):
        pass
    
    @abstractmethod
    def set_memory(self, memory: str):
        pass
    
    @abstractmethod
    def set_storage(self, storage: str):
        pass
    
    @abstractmethod
    def set_gpu(self, gpu: str):
        pass
    
    @abstractmethod
    def get_result(self) -> Computer:
        pass

class GamingComputerBuilder(ComputerBuilder):
    def __init__(self):
        self.reset()
    
    def reset(self):
        self._computer = Computer()
    
    def set_cpu(self, cpu: str):
        self._computer.cpu = cpu
        return self
    
    def set_memory(self, memory: str):
        self._computer.memory = memory
        return self
    
    def set_storage(self, storage: str):
        self._computer.storage = storage
        return self
    
    def set_gpu(self, gpu: str):
        self._computer.gpu = gpu
        return self
    
    def set_motherboard(self, motherboard: str):
        self._computer.motherboard = motherboard
        return self
    
    def get_result(self) -> Computer:
        computer = self._computer
        self.reset()
        return computer

class ComputerDirector:
    """指导器 - 定义常见的配置方案"""
    
    def __init__(self, builder: ComputerBuilder):
        self._builder = builder
    
    def build_budget_gaming_pc(self):
        return (self._builder
            .set_cpu("AMD Ryzen 5 5600X")
            .set_memory("16GB DDR4")
            .set_storage("512GB NVMe SSD")
            .set_gpu("RTX 3060")
            .get_result())
    
    def build_high_end_gaming_pc(self):
        return (self._builder
            .set_cpu("Intel Core i9-12900K")
            .set_memory("32GB DDR5")
            .set_storage("2TB NVMe SSD")
            .set_gpu("RTX 4090")
            .get_result())

# 使用
builder = GamingComputerBuilder()
director = ComputerDirector(builder)

budget_pc = director.build_budget_gaming_pc()
high_end_pc = director.build_high_end_gaming_pc()
```

### 3.2 Pythonic 建造者（链式调用）

```python
from typing import Self

class FluentComputerBuilder:
    """流畅接口风格的建造者"""
    
    def __init__(self):
        self.computer = Computer()
    
    def with_cpu(self, cpu: str) -> Self:
        self.computer.cpu = cpu
        return self
    
    def with_memory(self, memory: str) -> Self:
        self.computer.memory = memory
        return self
    
    def with_storage(self, storage: str) -> Self:
        self.computer.storage = storage
        return self
    
    def with_gpu(self, gpu: str) -> Self:
        self.computer.gpu = gpu
        return self
    
    def build(self) -> Computer:
        return self.computer

# 使用 - 非常Pythonic
computer = (FluentComputerBuilder()
    .with_cpu("AMD Ryzen 9")
    .with_memory("64GB DDR5")
    .with_storage("4TB NVMe SSD")
    .with_gpu("RTX 4090")
    .build())
```

## 4. 原型模式 (Prototype)

```python
import copy
from typing import Dict
from abc import ABC, abstractmethod

class Prototype(ABC):
    @abstractmethod
    def clone(self):
        pass

class Document(Prototype):
    def __init__(self, title: str = "", content: str = "", author: str = ""):
        self.title = title
        self.content = content
        self.author = author
        self.comments = []
    
    def add_comment(self, comment: str):
        self.comments.append(comment)
    
    def clone(self):
        """深拷贝原型"""
        return copy.deepcopy(self)
    
    def __repr__(self):
        return f"Document(title='{self.title}', author='{self.author}')"

class DocumentRegistry:
    """原型注册表"""
    
    def __init__(self):
        self._prototypes: Dict[str, Document] = {}
    
    def register(self, name: str, document: Document):
        self._prototypes[name] = document
    
    def create(self, name: str) -> Document:
        if name not in self._prototypes:
            raise ValueError(f"Unknown prototype: {name}")
        return self._prototypes[name].clone()

# 使用
registry = DocumentRegistry()

# 注册模板
blog_template = Document(
    title="Untitled Blog Post",
    content="# \n\nWrite your content here...",
    author="Guest"
)
registry.register("blog", blog_template)

# 创建新文档
new_post = registry.create("blog")
new_post.title = "My First Post"
new_post.content = "# Hello World\n\nThis is my first blog post."
```

## 5. 对象池模式 (Object Pool)

```python
from typing import Set, List
import queue
import threading
from contextlib import contextmanager

class DatabaseConnection:
    _id_counter = 0
    
    def __init__(self):
        DatabaseConnection._id_counter += 1
        self.id = DatabaseConnection._id_counter
        self.in_use = False
        print(f"Created connection {self.id}")
    
    def query(self, sql: str):
        return f"Result of: {sql}"
    
    def reset(self):
        self.in_use = False
        print(f"Reset connection {self.id}")

class ConnectionPool:
    """数据库连接池"""
    
    def __init__(self, min_connections: int = 2, max_connections: int = 10):
        self.min_connections = min_connections
        self.max_connections = max_connections
        self._pool: queue.Queue[DatabaseConnection] = queue.Queue()
        self._all_connections: Set[DatabaseConnection] = set()
        self._lock = threading.Lock()
        self._condition = threading.Condition(self._lock)
        
        # 初始化最小连接数
        for _ in range(min_connections):
            conn = self._create_connection()
            self._pool.put(conn)
    
    def _create_connection(self) -> DatabaseConnection:
        conn = DatabaseConnection()
        self._all_connections.add(conn)
        return conn
    
    def acquire(self, timeout: float = None) -> DatabaseConnection:
        """获取连接"""
        with self._condition:
            # 如果池为空且未达到最大连接数，创建新连接
            if self._pool.empty() and len(self._all_connections) < self.max_connections:
                conn = self._create_connection()
                conn.in_use = True
                return conn
            
            # 等待可用连接
            if not self._condition.wait_for(
                lambda: not self._pool.empty(), 
                timeout=timeout
            ):
                raise TimeoutError("Could not acquire connection")
            
            conn = self._pool.get()
            conn.in_use = True
            return conn
    
    def release(self, conn: DatabaseConnection):
        """释放连接"""
        with self._condition:
            conn.reset()
            self._pool.put(conn)
            self._condition.notify()
    
    @contextmanager
    def connection(self, timeout: float = None):
        """上下文管理器"""
        conn = self.acquire(timeout)
        try:
            yield conn
        finally:
            self.release(conn)
    
    def close_all(self):
        """关闭所有连接"""
        with self._lock:
            while not self._pool.empty():
                conn = self._pool.get()
                print(f"Closing connection {conn.id}")

# 使用
pool = ConnectionPool(min_connections=2, max_connections=5)

with pool.connection(timeout=5.0) as conn:
    result = conn.query("SELECT * FROM users")
    print(result)
```

## 创建型模式总结

| 模式 | 意图 | Python实现要点 |
|------|------|----------------|
| 单例 | 确保唯一实例 | 元类、`__new__`、模块 |
| 工厂方法 | 让子类决定实例化哪个类 | 抽象基类、类方法 |
| 抽象工厂 | 创建相关的产品族 | 抽象基类、组合 |
| 建造者 | 分步骤构建复杂对象 | 流畅接口、链式调用 |
| 原型 | 复制现有对象 | `copy.deepcopy` |
| 对象池 | 复用昂贵对象 | 队列、上下文管理器 |

---

**下一课**: 结构型设计模式 →
