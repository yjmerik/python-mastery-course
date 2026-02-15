# Day 1 - 第2课：装饰器与描述符

## 1. 装饰器深入理解

装饰器是Python中用于修改或增强函数/类的语法糖，本质是返回可调用对象的高阶函数。

### 1.1 装饰器的本质

```python
import functools
import time
from typing import Callable, Any

# 基础装饰器
def my_decorator(func: Callable) -> Callable:
    @functools.wraps(func)  # 保留原函数元数据
    def wrapper(*args, **kwargs) -> Any:
        print(f"调用函数: {func.__name__}")
        result = func(*args, **kwargs)
        print(f"函数 {func.__name__} 执行完成")
        return result
    return wrapper

@my_decorator
def greet(name: str) -> str:
    """问候函数"""
    return f"Hello, {name}!"

# 等价于: greet = my_decorator(greet)

# 不使用语法糖的等价写法
def greet_manual(name: str) -> str:
    return f"Hello, {name}!"
greet_manual = my_decorator(greet_manual)
```

### 1.2 带参数的装饰器

```python
from functools import wraps
from typing import Callable

def retry(max_attempts: int = 3, delay: float = 1.0):
    """带参数的重试装饰器"""
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_attempts:
                        raise
                    print(f"Attempt {attempt} failed: {e}. Retrying...")
                    time.sleep(delay)
            return None
        return wrapper
    return decorator

@retry(max_attempts=3, delay=0.5)
def fetch_data(url: str) -> dict:
    """模拟获取数据，可能失败"""
    import random
    if random.random() < 0.7:
        raise ConnectionError("Network error")
    return {"data": "success", "url": url}

# 尝试调用
# result = fetch_data("https://api.example.com/data")
```

### 1.3 类装饰器

```python
from typing import Type, Callable
import inspect

def singleton(cls: Type) -> Type:
    """单例模式装饰器（类装饰器）"""
    instances = {}
    
    def get_instance(*args, **kwargs):
        if cls not in instances:
            instances[cls] = cls(*args, **kwargs)
        return instances[cls]
    
    return get_instance

@singleton
class Database:
    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        print(f"Initializing database: {connection_string}")
    
    def query(self, sql: str):
        return f"Query result for: {sql}"

# 使用
db1 = Database("postgresql://localhost/db")
db2 = Database("postgresql://localhost/db")
print(db1 is db2)  # True - 同一实例

# 更强大的类装饰器：自动注册
def register_component(category: str):
    """组件自动注册装饰器"""
    registry = {}
    
    def decorator(cls: Type) -> Type:
        registry[cls.__name__] = cls
        cls._category = category
        cls._registry = registry
        return cls
    
    return decorator

@register_component("processor")
class ImageProcessor:
    pass

@register_component("processor")
class VideoProcessor:
    pass

print(ImageProcessor._registry)  # {'ImageProcessor': <class...>, 'VideoProcessor': <class...>}
```

### 1.4 方法装饰器

```python
class cached_property:
    """惰性计算属性 - 只计算一次后缓存"""
    
    def __init__(self, func):
        self.func = func
        self.name = func.__name__
        self.__doc__ = func.__doc__
    
    def __set_name__(self, owner, name):
        self.name = name
    
    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        value = self.func(instance)
        setattr(instance, self.name, value)
        return value

class Circle:
    def __init__(self, radius: float):
        self.radius = radius
    
    @cached_property
    def area(self) -> float:
        print("计算面积...")
        import math
        return math.pi * self.radius ** 2
    
    @cached_property
    def circumference(self) -> float:
        print("计算周长...")
        import math
        return 2 * math.pi * self.radius

# 使用
c = Circle(5.0)
print(c.area)      # 计算面积... 78.54...
print(c.area)      # 78.54... (直接使用缓存值)
print(c.area)      # 78.54... (不再计算)
```

### 1.5 装饰器的执行顺序

```python
@decorator_a
@decorator_b
@decorator_c
def func():
    pass

# 等价于: func = decorator_a(decorator_b(decorator_c(func)))
# 执行顺序: 从内到外装饰，从外到内执行

# 实际演示
def make_decorator(name: str):
    def decorator(func):
        print(f"{name}: 装饰阶段")
        def wrapper(*args, **kwargs):
            print(f"{name}: 前置操作")
            result = func(*args, **kwargs)
            print(f"{name}: 后置操作")
            return result
        return wrapper
    return decorator

@make_decorator("A")
@make_decorator("B")
@make_decorator("C")
def example():
    print("函数执行")

# 输出:
# C: 装饰阶段
# B: 装饰阶段  
# A: 装饰阶段
# 调用时:
# A: 前置操作
# B: 前置操作
# C: 前置操作
# 函数执行
# C: 后置操作
# B: 后置操作
# A: 后置操作
```

## 2. 描述符（Descriptors）

描述符是实现了 `__get__`、`__set__` 或 `__delete__` 方法的类，是Python属性访问机制的核心。

### 2.1 描述符协议

```python
from typing import Any, Optional

class Validator:
    """基础验证描述符"""
    
    def __set_name__(self, owner, name):
        self.name = name
        self.private_name = f"_{name}"
    
    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        return getattr(instance, self.private_name, None)
    
    def __set__(self, instance, value):
        self.validate(value)
        setattr(instance, self.private_name, value)
    
    def validate(self, value):
        raise NotImplementedError

class String(Validator):
    """字符串验证"""
    
    def __init__(self, min_len: int = 0, max_len: int = 100):
        self.min_len = min_len
        self.max_len = max_len
    
    def validate(self, value):
        if not isinstance(value, str):
            raise TypeError(f"Expected str, got {type(value)}")
        if not (self.min_len <= len(value) <= self.max_len):
            raise ValueError(
                f"String length must be between {self.min_len} and {self.max_len}"
            )

class Integer(Validator):
    """整数验证"""
    
    def __init__(self, min_val: Optional[int] = None, max_val: Optional[int] = None):
        self.min_val = min_val
        self.max_val = max_val
    
    def validate(self, value):
        if not isinstance(value, int):
            raise TypeError(f"Expected int, got {type(value)}")
        if self.min_val is not None and value < self.min_val:
            raise ValueError(f"Value must be >= {self.min_val}")
        if self.max_val is not None and value > self.max_val:
            raise ValueError(f"Value must be <= {self.max_val}")

class Person:
    name = String(min_len=1, max_len=50)
    age = Integer(min_val=0, max_val=150)
    
    def __init__(self, name: str, age: int):
        self.name = name
        self.age = age

# 使用
p = Person("Alice", 30)
# p.age = -5  # ValueError: Value must be >= 0
# p.name = ""  # ValueError: String length must be between 1 and 50
```

### 2.2 属性类型对比

```python
# 1. 非数据描述符（只有 __get__）
class NonDataDescriptor:
    def __get__(self, instance, owner=None):
        return "Non-data descriptor value"

# 2. 数据描述符（有 __set__ 或 __delete__）
class DataDescriptor:
    def __get__(self, instance, owner=None):
        return "Data descriptor value"
    
    def __set__(self, instance, value):
        print(f"Setting value: {value}")

class Example:
    non_data = NonDataDescriptor()
    data = DataDescriptor()
    
    def __init__(self):
        self.non_data = "Instance attribute"
        # self.data = "Instance attribute"  # 会被数据描述符拦截

e = Example()
print(e.non_data)  # "Instance attribute" - 实例属性覆盖了非数据描述符
print(e.data)      # "Data descriptor value" - 数据描述符优先级更高

# 属性查找优先级（从高到低）：
# 1. 数据描述符 (data descriptor)
# 2. 实例属性 (instance attribute)
# 3. 非数据描述符 (non-data descriptor)
# 4. 类属性 (class attribute)
# 5. __getattr__
```

### 2.3 实际应用：类型系统

```python
from typing import Any, Type, get_type_hints
import inspect

class TypedAttribute:
    """类型检查描述符"""
    
    def __init__(self, name: str, expected_type: Type):
        self.name = name
        self.expected_type = expected_type
        self.private_name = f"_{name}"
    
    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        return getattr(instance, self.private_name, None)
    
    def __set__(self, instance, value):
        if not isinstance(value, self.expected_type):
            raise TypeError(
                f"{self.name} expects {self.expected_type.__name__}, "
                f"got {type(value).__name__}"
            )
        setattr(instance, self.private_name, value)

def typed(cls):
    """类装饰器：为类添加类型检查"""
    hints = get_type_hints(cls)
    for name, type_hint in hints.items():
        if not name.startswith('_'):
            setattr(cls, name, TypedAttribute(name, type_hint))
    return cls

@typed
class Product:
    name: str
    price: float
    quantity: int
    
    def __init__(self, name: str, price: float, quantity: int):
        self.name = name
        self.price = price
        self.quantity = quantity
    
    def total_value(self) -> float:
        return self.price * self.quantity

# 使用
product = Product("Laptop", 999.99, 10)
# product.price = "expensive"  # TypeError: price expects float, got str
```

## 3. 装饰器与描述符的结合

### 3.1 属性监控

```python
class Observable:
    """可观察对象基类"""
    
    def __init__(self):
        self._observers = []
    
    def add_observer(self, observer):
        self._observers.append(observer)
    
    def notify(self, property_name, old_value, new_value):
        for observer in self._observers:
            observer(property_name, old_value, new_value)

class ObservableProperty:
    """可观察属性描述符"""
    
    def __set_name__(self, owner, name):
        self.name = name
        self.private_name = f"_{name}"
    
    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        return getattr(instance, self.private_name, None)
    
    def __set__(self, instance, value):
        old_value = getattr(instance, self.private_name, None)
        setattr(instance, self.private_name, value)
        if old_value != value and hasattr(instance, 'notify'):
            instance.notify(self.name, old_value, value)

def observable(cls):
    """将类转换为可观察类"""
    original_init = cls.__init__
    
    def new_init(self, *args, **kwargs):
        Observable.__init__(self)
        original_init(self, *args, **kwargs)
    
    cls.__init__ = new_init
    cls.__bases__ = (Observable,) + cls.__bases__
    
    # 将所有属性转换为可观察属性
    for name in cls.__annotations__:
        if not name.startswith('_'):
            setattr(cls, name, ObservableProperty())
    
    return cls

@observable
class Stock:
    symbol: str
    price: float
    
    def __init__(self, symbol: str, price: float):
        self.symbol = symbol
        self.price = price

# 使用
def on_price_change(prop, old, new):
    print(f"Price changed from {old} to {new}")

stock = Stock("AAPL", 150.0)
stock.add_observer(on_price_change)
stock.price = 155.0  # 触发通知
```

### 3.2 方法链式调用

```python
class Fluent:
    """流畅接口装饰器"""
    
    def __init__(self, func):
        self.func = func
        functools.update_wrapper(self, func)
    
    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        
        def wrapper(*args, **kwargs):
            result = self.func(instance, *args, **kwargs)
            # 如果返回None，返回self以支持链式调用
            return instance if result is None else result
        
        return wrapper

def fluent(cls):
    """为类的方法添加流畅接口支持"""
    for name, method in inspect.getmembers(cls, inspect.isfunction):
        if not name.startswith('_'):
            setattr(cls, name, Fluent(method))
    return cls

@fluent
class QueryBuilder:
    def __init__(self):
        self._table = None
        self._where = []
        self._order = None
        self._limit = None
    
    def table(self, name: str):
        self._table = name
    
    def where(self, condition: str):
        self._where.append(condition)
    
    def order_by(self, field: str, direction: str = "ASC"):
        self._order = f"{field} {direction}"
    
    def limit(self, n: int):
        self._limit = n
    
    def build(self) -> str:
        query = f"SELECT * FROM {self._table}"
        if self._where:
            query += f" WHERE {' AND '.join(self._where)}"
        if self._order:
            query += f" ORDER BY {self._order}"
        if self._limit:
            query += f" LIMIT {self._limit}"
        return query

# 使用
query = (QueryBuilder()
    .table("users")
    .where("age > 18")
    .where("status = 'active'")
    .order_by("created_at", "DESC")
    .limit(10)
    .build())

print(query)
# SELECT * FROM users WHERE age > 18 AND status = 'active' ORDER BY created_at DESC LIMIT 10
```

## 4. 实战案例：ORM字段系统

```python
from typing import Any, Optional, Type
from datetime import datetime
import copy

class Field:
    """ORM字段基类"""
    
    def __init__(self, 
                 default: Any = None,
                 nullable: bool = True,
                 primary_key: bool = False):
        self.default = default
        self.nullable = nullable
        self.primary_key = primary_key
        self.name = None
        self.model = None
    
    def __set_name__(self, model, name):
        self.name = name
        self.model = model
        self.column_name = name.lower()
    
    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        return instance.__dict__.get(self.name, self.default)
    
    def __set__(self, instance, value):
        if value is None and not self.nullable and self.default is None:
            raise ValueError(f"{self.name} cannot be null")
        instance.__dict__[self.name] = value
    
    def to_db(self, value):
        """转换为数据库格式"""
        return value
    
    def from_db(self, value):
        """从数据库格式转换"""
        return value

class IntegerField(Field):
    def __set__(self, instance, value):
        if value is not None and not isinstance(value, int):
            raise TypeError(f"{self.name} must be an integer")
        super().__set__(instance, value)

class StringField(Field):
    def __init__(self, max_length: int = 255, **kwargs):
        super().__init__(**kwargs)
        self.max_length = max_length
    
    def __set__(self, instance, value):
        if value is not None:
            if not isinstance(value, str):
                raise TypeError(f"{self.name} must be a string")
            if len(value) > self.max_length:
                raise ValueError(f"{self.name} exceeds max length {self.max_length}")
        super().__set__(instance, value)

class DateTimeField(Field):
    def __init__(self, auto_now: bool = False, auto_now_add: bool = False, **kwargs):
        super().__init__(**kwargs)
        self.auto_now = auto_now
        self.auto_now_add = auto_now_add
    
    def __set__(self, instance, value):
        if value is not None and not isinstance(value, datetime):
            raise TypeError(f"{self.name} must be a datetime")
        super().__set__(instance, value)
    
    def to_db(self, value):
        return value.isoformat() if value else None
    
    def from_db(self, value):
        return datetime.fromisoformat(value) if value else None

class ModelMeta(type):
    """模型元类 - 收集字段信息"""
    
    def __new__(mcs, name, bases, namespace):
        if name == 'Model':
            return super().__new__(mcs, name, bases, namespace)
        
        # 收集字段
        fields = {}
        for base in bases:
            if hasattr(base, '_fields'):
                fields.update(base._fields)
        
        for key, value in list(namespace.items()):
            if isinstance(value, Field):
                fields[key] = value
        
        namespace['_fields'] = fields
        return super().__new__(mcs, name, bases, namespace)

class Model(metaclass=ModelMeta):
    """ORM模型基类"""
    
    id = IntegerField(primary_key=True)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)
    
    def __init__(self, **kwargs):
        for name, field in self._fields.items():
            value = kwargs.get(name, field.default)
            setattr(self, name, value)
    
    def to_dict(self) -> dict:
        return {
            name: field.to_db(getattr(self, name))
            for name, field in self._fields.items()
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Model':
        instance = cls.__new__(cls)
        for name, field in cls._fields.items():
            value = field.from_db(data.get(name))
            setattr(instance, name, value)
        return instance
    
    def __repr__(self):
        fields_str = ', '.join(
            f"{name}={getattr(self, name)!r}"
            for name in self._fields
        )
        return f"{self.__class__.__name__}({fields_str})"

class User(Model):
    username = StringField(max_length=50, nullable=False)
    email = StringField(max_length=100, nullable=False)
    age = IntegerField(nullable=True, default=0)
    is_active = IntegerField(default=1)

# 使用
user = User(username="alice", email="alice@example.com", age=30)
print(user)
print(user.to_dict())
```

## 小结

本节核心要点：
1. **装饰器** 是函数/类的修饰器，可用于日志、缓存、验证、重试等场景
2. **描述符** 是属性访问的控制器，是 `@property`、`@classmethod` 等的实现基础
3. **数据描述符** 优先级高于实例属性，**非数据描述符** 优先级低于实例属性
4. 装饰器与描述符结合可实现强大的框架功能（ORM、类型系统等）

---

**下一课**: 元类与元编程 →
