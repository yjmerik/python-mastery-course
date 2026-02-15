# Day 1 - 第1课：迭代协议与生成器深入

## 1. 迭代协议（Iterator Protocol）

Python的迭代协议基于两个核心概念：
- **可迭代对象（Iterable）**: 实现 `__iter__()` 方法
- **迭代器（Iterator）**: 实现 `__iter__()` 和 `__next__()` 方法

### 1.1 深入理解迭代器

```python
class CountDown:
    """自定义迭代器示例"""
    
    def __init__(self, start: int):
        self.start = start
        self.current = start
    
    def __iter__(self):
        # 重置迭代器状态，支持多次迭代
        self.current = self.start
        return self
    
    def __next__(self):
        if self.current <= 0:
            raise StopIteration
        self.current -= 1
        return self.current + 1
    
    def __len__(self):
        return self.start

# 使用示例
countdown = CountDown(5)
print(list(countdown))  # [5, 4, 3, 2, 1]
print(list(countdown))  # [5, 4, 3, 2, 1] - 支持重复迭代
```

### 1.2 迭代器的状态管理

```python
from typing import Iterator, Optional

class PeekableIterator:
    """支持预查看的迭代器 - 常用于解析器"""
    
    def __init__(self, iterable):
        self._iterator = iter(iterable)
        self._peeked: Optional = None
        self._has_peeked = False
    
    def __iter__(self) -> Iterator:
        return self
    
    def __next__(self):
        if self._has_peeked:
            value = self._peeked
            self._has_peeked = False
            self._peeked = None
            return value
        return next(self._iterator)
    
    def peek(self):
        """查看下一个元素但不消耗它"""
        if not self._has_peeked:
            self._peeked = next(self._iterator)
            self._has_peeked = True
        return self._peeked
    
    def has_next(self) -> bool:
        """检查是否还有元素"""
        try:
            self.peek()
            return True
        except StopIteration:
            return False

# 使用示例
it = PeekableIterator([1, 2, 3])
print(it.peek())    # 1
print(it.peek())    # 1 - 多次peek返回相同值
print(next(it))     # 1
print(next(it))     # 2
```

## 2. 生成器（Generators）

生成器是Python中实现惰性求值的核心机制。

### 2.1 生成器函数 vs 生成器表达式

```python
import sys

# 生成器函数
def fibonacci(n: int):
    """生成斐波那契数列"""
    a, b = 0, 1
    count = 0
    while count < n:
        yield a
        a, b = b, a + b
        count += 1

# 生成器表达式
squares = (x**2 for x in range(1000000))

# 内存对比
list_squares = [x**2 for x in range(1000000)]
print(f"列表占用内存: {sys.getsizeof(list_squares)} bytes")
print(f"生成器占用内存: {sys.getsizeof(squares)} bytes")
```

### 2.2 生成器的高级特性

```python
def accumulator():
    """带状态的生成器 - 用于协程模式"""
    total = 0
    while True:
        value = yield total
        if value is None:
            break
        total += value

# 使用示例
acc = accumulator()
next(acc)  # 预激生成器
print(acc.send(10))   # 10
print(acc.send(20))   # 30
print(acc.send(30))   # 60
try:
    acc.send(None)    # 停止生成器
except StopIteration:
    print("生成器已关闭")
```

### 2.3 yield from - 委托子生成器

```python
def sub_generator(prefix: str):
    """子生成器"""
    for i in range(3):
        yield f"{prefix}-{i}"

def main_generator():
    """主生成器使用 yield from 委托"""
    yield from sub_generator("A")
    yield from sub_generator("B")
    yield "Main-End"

# 等价于手动迭代，但更简洁高效
def main_generator_manual():
    for item in sub_generator("A"):
        yield item
    for item in sub_generator("B"):
        yield item
    yield "Main-End"

# yield from 还可用于双向通信
from typing import Generator

def averager() -> Generator[float, float, None]:
    """计算移动平均 - 展示双向通信"""
    total = 0.0
    count = 0
    average = 0.0
    while True:
        term = yield average
        if term is None:
            break
        total += term
        count += 1
        average = total / count

def grouper(results: dict, key: str) -> Generator[None, float, None]:
    """收集每个组的结果"""
    results[key] = yield from averager()

data = {
    'boys_1': [39.0, 40.8, 43.2, 40.8],
    'boys_2': [38.6, 39.6, 42.0, 40.3],
}

results = {}
for key, values in data.items():
    group = grouper(results, key)
    next(group)  # 预激
    for value in values:
        group.send(value)
    group.send(None)  # 终止

print(results)  # {'boys_1': 40.95, 'boys_2': 40.125}
```

### 2.4 生成器作为上下文管理器

```python
from contextlib import contextmanager
from typing import Generator
import time

@contextmanager
def timer(name: str) -> Generator[None, None, None]:
    """计时上下文管理器"""
    start = time.time()
    try:
        yield
    finally:
        elapsed = time.time() - start
        print(f"{name} took {elapsed:.3f}s")

# 使用示例
with timer("数据处理"):
    time.sleep(0.5)
    # 执行耗时操作

@contextmanager
def database_transaction(connection):
    """数据库事务上下文管理器"""
    cursor = connection.cursor()
    try:
        yield cursor
        connection.commit()
    except Exception as e:
        connection.rollback()
        raise e
    finally:
        cursor.close()
```

## 3. itertools 模块精讲

```python
import itertools

# 1. 无限迭代器
counter = itertools.count(start=10, step=2)
print(list(itertools.islice(counter, 5)))  # [10, 12, 14, 16, 18]

cycler = itertools.cycle(["A", "B", "C"])
print(list(itertools.islice(cycler, 7)))   # ['A', 'B', 'C', 'A', 'B', 'C', 'A']

repeater = itertools.repeat(42, 3)
print(list(repeater))  # [42, 42, 42]

# 2. 组合迭代器
items = [1, 2, 3]

# 笛卡尔积
print(list(itertools.product(items, repeat=2)))
# [(1, 1), (1, 2), (1, 3), (2, 1), (2, 2), (2, 3), (3, 1), (3, 2), (3, 3)]

# 排列
print(list(itertools.permutations(items, 2)))
# [(1, 2), (1, 3), (2, 1), (2, 3), (3, 1), (3, 2)]

# 组合（无重复）
print(list(itertools.combinations(items, 2)))
# [(1, 2), (1, 3), (2, 3)]

# 组合（有重复）
print(list(itertools.combinations_with_replacement(items, 2)))
# [(1, 1), (1, 2), (1, 3), (2, 2), (2, 3), (3, 3)]

# 3. 分组和切片
data = [("A", 1), ("A", 2), ("B", 3), ("B", 4), ("C", 5)]
for key, group in itertools.groupby(data, key=lambda x: x[0]):
    print(f"{key}: {list(group)}")
# A: [('A', 1), ('A', 2)]
# B: [('B', 3), ('B', 4)]
# C: [('C', 5)]

# 4. 实际应用：处理大文件的滑动窗口
def sliding_window(iterable, n):
    """滑动窗口迭代器"""
    iterators = itertools.tee(iterable, n)
    for i, it in enumerate(iterators):
        for _ in range(i):
            next(it, None)
    return zip(*iterators)

# 使用示例
numbers = range(10)
for window in sliding_window(numbers, 3):
    print(window)
# (0, 1, 2), (1, 2, 3), (2, 3, 4) ...
```

## 4. 实战模式

### 模式1：数据管道（Pipeline）

```python
from typing import Iterator, Callable, TypeVar

T = TypeVar('T')
U = TypeVar('U')

def pipe(data: Iterator[T], *transforms: Callable[[Iterator], Iterator]) -> Iterator:
    """构建数据转换管道"""
    result = data
    for transform in transforms:
        result = transform(result)
    return result

def read_lines(filename: str) -> Iterator[str]:
    """读取文件行"""
    with open(filename, 'r') as f:
        yield from f

def filter_empty(lines: Iterator[str]) -> Iterator[str]:
    """过滤空行"""
    return (line for line in lines if line.strip())

def strip_lines(lines: Iterator[str]) -> Iterator[str]:
    """去除行首尾空白"""
    return (line.strip() for line in lines)

def filter_comments(lines: Iterator[str], comment_char: str = '#') -> Iterator[str]:
    """过滤注释行"""
    return (line for line in lines if not line.startswith(comment_char))

def extract_values(lines: Iterator[str], delimiter: str = ',') -> Iterator[list[str]]:
    """分割每行数据"""
    return (line.split(delimiter) for line in lines)

# 使用示例（处理CSV文件）
# processed_data = pipe(
#     read_lines('data.csv'),
#     filter_empty,
#     strip_lines,
#     filter_comments,
#     extract_values
# )
```

### 模式2：惰性数据流处理

```python
from dataclasses import dataclass
from typing import Iterator, Callable
import functools

@dataclass
class Stream:
    """函数式数据流 - 类似Java 8 Stream"""
    _iterator: Iterator
    
    @classmethod
    def of(cls, iterable):
        return cls(iter(iterable))
    
    def map(self, func: Callable) -> 'Stream':
        return Stream(map(func, self._iterator))
    
    def filter(self, predicate: Callable) -> 'Stream':
        return Stream(filter(predicate, self._iterator))
    
    def flat_map(self, func: Callable) -> 'Stream':
        return Stream(itertools.chain.from_iterable(map(func, self._iterator)))
    
    def take(self, n: int) -> 'Stream':
        return Stream(itertools.islice(self._iterator, n))
    
    def skip(self, n: int) -> 'Stream':
        return Stream(itertools.islice(self._iterator, n, None))
    
    def peek(self, action: Callable) -> 'Stream':
        """查看元素但不改变流"""
        def _peek(iterator):
            for item in iterator:
                action(item)
                yield item
        return Stream(_peek(self._iterator))
    
    def collect(self, collector: Callable = list):
        return collector(self._iterator)
    
    def reduce(self, func: Callable, initial=None):
        if initial is None:
            return functools.reduce(func, self._iterator)
        return functools.reduce(func, self._iterator, initial)
    
    def for_each(self, action: Callable):
        for item in self._iterator:
            action(item)
    
    def to_list(self) -> list:
        return list(self._iterator)
    
    def to_set(self) -> set:
        return set(self._iterator)
    
    def to_dict(self, key_func: Callable, value_func: Callable = None) -> dict:
        if value_func is None:
            return {key_func(item): item for item in self._iterator}
        return {key_func(item): value_func(item) for item in self._iterator}

# 使用示例
data = [
    {"name": "Alice", "age": 30, "scores": [85, 90, 78]},
    {"name": "Bob", "age": 25, "scores": [92, 88, 95]},
    {"name": "Charlie", "age": 35, "scores": [78, 82, 80]},
]

result = (Stream.of(data)
    .filter(lambda x: x["age"] > 25)
    .peek(lambda x: print(f"Processing: {x['name']}"))
    .flat_map(lambda x: [(x["name"], score) for score in x["scores"]])
    .filter(lambda x: x[1] >= 85)
    .to_list())

print(result)  # [('Alice', 90), ('Bob', 92), ('Bob', 88), ('Bob', 95)]
```

## 5. 性能优化要点

### 生成器 vs 列表推导式的选择

| 场景 | 推荐方案 | 原因 |
|------|----------|------|
| 大数据集 | 生成器 | 节省内存 |
| 需要随机访问 | 列表 | 支持索引 |
| 需要多次遍历 | 列表 | 生成器只能遍历一次 |
| 链式操作 | 生成器 | 惰性求值，避免中间结果 |
| 调试方便 | 列表 | 可查看完整内容 |

### 避免常见陷阱

```python
# 陷阱1：在生成器中使用可变默认参数
def bad_generator(items, cache=[]):
    cache.extend(items)
    yield from cache

def good_generator(items, cache=None):
    if cache is None:
        cache = []
    cache.extend(items)
    yield from cache

# 陷阱2：在生成器中使用列表推导式代替生成器表达式
def inefficient(n):
    # 创建了完整的列表，浪费内存
    return sum([x**2 for x in range(n)])

def efficient(n):
    # 惰性求值，内存友好
    return sum(x**2 for x in range(n))

# 陷阱3：忘记预激协程生成器
def coro():
    value = yield
    print(f"Received: {value}")

c = coro()
c.send("hello")  # 错误！需要先调用 next(c) 或 c.send(None)
```

## 小结

本节核心要点：
1. **迭代协议**是Python的基石，理解 `__iter__` 和 `__next__` 的工作原理
2. **生成器**提供了惰性求值的能力，是处理大数据集的首选
3. **`yield from`** 简化了子生成器的委托，支持双向通信
4. **itertools** 提供了强大的迭代器工具函数
5. **数据管道模式** 可以组合简单的转换，构建复杂的数据处理流程

---

**下一课**: 装饰器与描述符 →
