# Day 1 - 第3课：元类与元编程

## 1. 理解元类（Metaclass）

元类是创建类的类。在Python中，`type` 是所有类的默认元类。

```
实例 ← 类 ← 元类
instance → class → type
```

### 1.1 type 的两种用法

```python
# 用法1：获取对象的类型
print(type(1))        # <class 'int'>
print(type("hello"))  # <class 'str'>
print(type(int))      # <class 'type'>

# 用法2：动态创建类
# type(name, bases, namespace)
Dog = type('Dog', (), {
    'species': 'Canis familiaris',
    'bark': lambda self: "Woof!"
})

dog = Dog()
print(dog.bark())  # Woof!
```

### 1.2 自定义元类

```python
class SingletonMeta(type):
    """单例元类"""
    _instances = {}
    
    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            cls._instances[cls] = super().__call__(*args, **kwargs)
        return cls._instances[cls]

class Database(metaclass=SingletonMeta):
    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        print(f"Initializing database: {connection_string}")

db1 = Database("postgresql://localhost/db1")
db2 = Database("postgresql://localhost/db2")  # 不会创建新实例
print(db1 is db2)  # True
print(db2.connection_string)  # postgresql://localhost/db1
```

### 1.3 元类的完整生命周期

```python
class TracingMeta(type):
    """追踪类创建过程的元类"""
    
    @classmethod
    def __prepare__(mcs, name, bases, **kwargs):
        """
        准备命名空间（类字典）
        在类体执行之前调用
        返回一个字典（或自定义的映射对象）作为类的命名空间
        """
        print(f"  1. __prepare__ 为 {name} 准备命名空间")
        namespace = super().__prepare__(name, bases, **kwargs)
        namespace['_meta_order'] = []
        return namespace
    
    def __new__(mcs, name, bases, namespace, **kwargs):
        """
        创建类对象
        name: 类名
        bases: 基类元组
        namespace: 类命名空间字典
        """
        print(f"  2. __new__ 创建类 {name}")
        print(f"     命名空间内容: {list(namespace.keys())}")
        
        # 可以在这里修改命名空间
        namespace['_class_created_at'] = "2024"
        
        cls = super().__new__(mcs, name, bases, namespace)
        return cls
    
    def __init__(cls, name, bases, namespace, **kwargs):
        """
        初始化类对象
        在 __new__ 之后调用
        """
        print(f"  3. __init__ 初始化类 {name}")
        super().__init__(name, bases, namespace)
    
    def __call__(cls, *args, **kwargs):
        """
        创建实例时调用
        控制实例创建过程
        """
        print(f"  4. __call__ 创建 {cls.__name__} 的实例")
        instance = super().__call__(*args, **kwargs)
        return instance

class MyClass(metaclass=TracingMeta):
    class_var = "I'm a class variable"
    
    def __init__(self, value):
        print(f"    MyClass.__init__ 被调用，value={value}")
        self.value = value
    
    def method(self):
        return self.value

print("\n--- 创建实例 ---")
obj = MyClass("test")
```

### 1.4 元类的实际应用

```python
# 应用1：自动注册子类
class PluginMeta(type):
    """插件系统元类"""
    registry = {}
    
    def __new__(mcs, name, bases, namespace):
        cls = super().__new__(mcs, name, bases, namespace)
        if name != 'Plugin':
            mcs.registry[name] = cls
            cls.plugin_name = name
        return cls

class Plugin(metaclass=PluginMeta):
    """插件基类"""
    def execute(self):
        raise NotImplementedError

class EmailPlugin(Plugin):
    def execute(self):
        return "Sending email"

class SMSPlugin(Plugin):
    def execute(self):
        return "Sending SMS"

print(PluginMeta.registry)  # {'EmailPlugin': <class...>, 'SMSPlugin': <class...>}

# 应用2：接口检查
class InterfaceMeta(type):
    """检查类是否实现了必需的方法"""
    
    required_methods = {'process', 'validate'}
    
    def __new__(mcs, name, bases, namespace):
        if name != 'Processor':
            missing = mcs.required_methods - set(namespace.keys())
            if missing:
                raise TypeError(
                    f"{name} must implement methods: {missing}"
                )
        return super().__new__(mcs, name, bases, namespace)

class Processor(metaclass=InterfaceMeta):
    pass

class ValidProcessor(Processor):
    def process(self): pass
    def validate(self): pass

# class InvalidProcessor(Processor):
#     def process(self): pass
# TypeError: InvalidProcessor must implement methods: {'validate'}

# 应用3：自动转换属性名
class LowerCaseMeta(type):
    """将所有方法名转换为小写"""
    
    def __new__(mcs, name, bases, namespace):
        new_namespace = {}
        for key, value in namespace.items():
            if callable(value) and not key.startswith('_'):
                key = key.lower()
            new_namespace[key] = value
        return super().__new__(mcs, name, bases, new_namespace)

class MyAPI(metaclass=LowerCaseMeta):
    def GetUser(self, id):        # -> getuser
        return f"User {id}"
    
    def POST_DATA(self, data):    # -> post_data
        return f"Posted {data}"

api = MyAPI()
print(api.getuser(1))     # 方法名被转换为小写
print(api.post_data("x"))
```

## 2. 元编程技术

### 2.1 动态属性创建

```python
class DynamicAttributes:
    """动态创建属性的类"""
    
    def __init__(self, **kwargs):
        for key, value in kwargs.items():
            setattr(self, key, value)
    
    @classmethod
    def create_properties(cls, *names):
        """为类批量创建 property"""
        for name in names:
            private_name = f"_{name}"
            
            def make_getter(name):
                return lambda self: getattr(self, f"_{name}", None)
            
            def make_setter(name):
                return lambda self, value: setattr(self, f"_{name}", value)
            
            prop = property(
                make_getter(name),
                make_setter(name)
            )
            setattr(cls, name, prop)
        return cls

# 使用
DynamicAttributes.create_properties('name', 'age', 'email')
obj = DynamicAttributes()
obj.name = "Alice"
obj.age = 30
print(obj.name)  # Alice
```

### 2.2 猴子补丁（Monkey Patching）

```python
# 运行时修改类或模块的行为
import json

# 原始行为
print(json.dumps({'key': 'value'}))  # {"key": "value"}

# 猴子补丁：美化JSON输出
original_dumps = json.dumps

def pretty_dumps(obj, **kwargs):
    kwargs.setdefault('indent', 2)
    kwargs.setdefault('ensure_ascii', False)
    return original_dumps(obj, **kwargs)

json.dumps = pretty_dumps

print(json.dumps({'key': 'value', '中文': '测试'}))
# {
#   "key": "value",
#   "中文": "测试"
# }

# 更安全的补丁方式
from functools import wraps

def patch_method(cls, method_name):
    """装饰器：安全地补丁类方法"""
    def decorator(func):
        original = getattr(cls, method_name)
        
        @wraps(func)
        def wrapper(*args, **kwargs):
            return func(original, *args, **kwargs)
        
        setattr(cls, method_name, wrapper)
        return wrapper
    return decorator

# 示例：为 list 添加类型检查
@patch_method(list, "append")
def type_checked_append(original, self, item):
    if hasattr(self, '_element_type'):
        if not isinstance(item, self._element_type):
            raise TypeError(f"Expected {self._element_type}, got {type(item)}")
    return original(self, item)
```

### 2.3 代码生成与执行

```python
# 1. exec 和 eval

def create_dataclass(class_name: str, fields: dict):
    """动态创建数据类"""
    # 生成 __init__ 方法
    field_names = list(fields.keys())
    params = ', '.join(f"{name}=None" for name in field_names)
    assignments = '\n        '.join(f"self.{name} = {name}" for name in field_names)
    
    init_method = f"""
def __init__(self, {params}):
    {assignments}
"""
    
    # 生成 __repr__ 方法
    repr_fields = ', '.join(f"{name}={{self.{name}!r}}" for name in field_names)
    repr_method = f"""
def __repr__(self):
    return f"{class_name}({repr_fields})"
"""
    
    # 创建类字典
    namespace = {}
    exec(init_method, namespace)
    exec(repr_method, namespace)
    
    # 创建类
    cls = type(class_name, (), {
        '__init__': namespace['__init__'],
        '__repr__': namespace['__repr__'],
        '__annotations__': fields
    })
    
    return cls

# 使用
Person = create_dataclass('Person', {'name': str, 'age': int})
p = Person(name='Alice', age=30)
print(p)  # Person(name='Alice', age=30)

# 2. 更安全的代码生成：使用 ast 模块
import ast
import inspect

def get_source_info(func):
    """获取函数的源代码信息"""
    source = inspect.getsource(func)
    tree = ast.parse(source)
    return tree

# 3. 使用 code 对象
import types

def create_function(name, code_str, globals_dict=None):
    """从代码字符串创建函数"""
    if globals_dict is None:
        globals_dict = {}
    
    locals_dict = {}
    exec(code_str, globals_dict, locals_dict)
    return locals_dict[name]

# 示例
code = """
def calculate(x, y):
    return x ** 2 + y ** 2
"""
calculate = create_function('calculate', code)
print(calculate(3, 4))  # 25
```

## 3. 高级元编程模式

### 3.1 抽象基类（ABC）

```python
from abc import ABC, abstractmethod, abstractproperty
from typing import Protocol, runtime_checkable

# 方式1：使用 ABC 元类
class Shape(ABC):
    @abstractmethod
    def area(self) -> float:
        """计算面积"""
        pass
    
    @abstractmethod
    def perimeter(self) -> float:
        """计算周长"""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """形状名称"""
        pass
    
    def describe(self) -> str:
        """具体方法可以调用抽象方法"""
        return f"{self.name}: area={self.area():.2f}, perimeter={self.perimeter():.2f}"

class Rectangle(Shape):
    def __init__(self, width: float, height: float):
        self.width = width
        self.height = height
    
    @property
    def name(self) -> str:
        return "Rectangle"
    
    def area(self) -> float:
        return self.width * self.height
    
    def perimeter(self) -> float:
        return 2 * (self.width + self.height)

# 方式2：使用 Protocol（Python 3.8+）
@runtime_checkable
class Drawable(Protocol):
    def draw(self) -> None:
        ...
    
    @property
    def color(self) -> str:
        ...

class Circle:
    def __init__(self, radius: float):
        self.radius = radius
        self._color = "black"
    
    def draw(self) -> None:
        print(f"Drawing circle with radius {self.radius}")
    
    @property
    def color(self) -> str:
        return self._color

circle = Circle(5.0)
print(isinstance(circle, Drawable))  # True
```

### 3.2 类工厂模式

```python
from typing import Type, Callable, Any

def make_event_class(name: str, fields: list[str]) -> Type:
    """创建事件类工厂"""
    
    def __init__(self, **kwargs):
        for field in fields:
            setattr(self, field, kwargs.get(field))
        self.event_name = name
    
    def __repr__(self):
        field_values = ', '.join(
            f"{f}={getattr(self, f)!r}" for f in fields
        )
        return f"{name}({field_values})"
    
    def to_dict(self):
        return {field: getattr(self, field) for field in fields}
    
    return type(
        name,
        (),  # bases
        {
            '__init__': __init__,
            '__repr__': __repr__,
            'to_dict': to_dict,
            '_fields': fields
        }
    )

# 使用
UserCreated = make_event_class('UserCreated', ['user_id', 'username', 'email'])
UserDeleted = make_event_class('UserDeleted', ['user_id', 'reason'])

event = UserCreated(user_id=1, username='alice', email='alice@example.com')
print(event)  # UserCreated(user_id=1, username='alice', email='alice@example.com')
print(event.to_dict())  # {'user_id': 1, 'username': 'alice', 'email': 'alice@example.com'}

# 更强大的工厂：支持验证和转换
def make_validated_class(
    name: str,
    fields: dict[str, Callable[[Any], Any]],
    validators: dict[str, Callable[[Any], bool]] = None
) -> Type:
    """创建带验证的数据类"""
    
    validators = validators or {}
    
    def __init__(self, **kwargs):
        for field, converter in fields.items():
            value = kwargs.get(field)
            
            # 验证
            if field in validators and not validators[field](value):
                raise ValueError(f"Invalid value for {field}: {value}")
            
            # 转换
            if value is not None and converter:
                value = converter(value)
            
            setattr(self, f"_{field}", value)
    
    # 创建 property
    properties = {}
    for field in fields:
        def make_getter(field_name):
            return lambda self: getattr(self, f"_{field_name}")
        
        properties[field] = property(make_getter(field))
    
    namespace = {
        '__init__': __init__,
        '__repr__': lambda self: f"{name}({kwargs_repr(self, fields)})",
        **properties
    }
    
    def kwargs_repr(self, fields):
        return ', '.join(
            f"{f}={getattr(self, f)!r}" for f in fields
        )
    
    return type(name, (), namespace)

# 使用
ValidatedUser = make_validated_class(
    'ValidatedUser',
    fields={
        'id': int,
        'name': str,
        'email': str,
        'age': int
    },
    validators={
        'age': lambda x: x is None or (0 <= x <= 150),
        'email': lambda x: '@' in str(x) if x else True
    }
)

user = ValidatedUser(id='123', name='Alice', email='alice@example.com', age='30')
print(user.id)    # 123 (int)
print(user.age)   # 30 (int)
```

## 4. 元编程最佳实践

### 4.1 何时使用元编程

```python
"""
适合使用元编程的场景：
1. 需要创建大量相似的类或方法
2. 需要运行时修改类行为
3. 框架开发（ORM、API、序列化等）
4. 需要强制执行接口契约

不适合的场景：
1. 简单的功能可以用普通函数实现
2. 团队协作中会增加理解成本
3. 调试困难
"""

# 好的实践：使用 __slots__ 优化内存
class OptimizedClass:
    """使用 __slots__ 减少内存占用"""
    __slots__ = ['x', 'y', 'z']  # 固定属性，不创建 __dict__
    
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z

# 对比普通类
class NormalClass:
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z

import sys
o = OptimizedClass(1, 2, 3)
n = NormalClass(1, 2, 3)
print(f"Optimized: {sys.getsizeof(o)} bytes")  # 更小
print(f"Normal: {sys.getsizeof(n)} bytes")

# 好的实践：使用 dataclasses（Python 3.7+）
from dataclasses import dataclass, field
from typing import List

@dataclass(frozen=True, order=True)  # 不可变，可比较
class Point:
    x: float
    y: float = 0.0  # 默认值
    tags: List[str] = field(default_factory=list)
    
    def distance_from_origin(self) -> float:
        return (self.x ** 2 + self.y ** 2) ** 0.5

p1 = Point(3, 4)
p2 = Point(3, 4)
print(p1 == p2)   # True
print(p1 < Point(5, 0))  # True
```

### 4.2 常见陷阱

```python
# 陷阱1：元类冲突
class MetaA(type):
    pass

class MetaB(type):
    pass

class A(metaclass=MetaA):
    pass

class B(metaclass=MetaB):
    pass

# class C(A, B): pass  # TypeError: metaclass conflict
# 解决：创建统一的元类
class MetaAB(MetaA, MetaB):
    pass

class C(A, B, metaclass=MetaAB):
    pass

# 陷阱2：动态创建的类没有正确的模块名
DynamicClass = type('DynamicClass', (), {})
print(DynamicClass.__module__)  # builtins
# 修复
DynamicClass.__module__ = __name__

# 陷阱3：修改内置类型
# 不要这样做！
# list.append = my_custom_append
```

## 小结

本节核心要点：
1. **元类** 控制类的创建过程，是"类的类"
2. **元类协议** 包含 `__prepare__`、`__new__`、`__init__`、`__call__`
3. **元编程** 包括动态属性创建、猴子补丁、代码生成等技术
4. **抽象基类（ABC）** 和 **Protocol** 用于定义接口契约
5. 适度使用元编程，优先考虑 `dataclasses` 等标准解决方案

---

**下一课**: 并发编程模型 →
