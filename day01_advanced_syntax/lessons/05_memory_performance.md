# Day 1 - 第5课：内存管理与性能优化

## 1. Python 内存模型

### 1.1 对象生命周期

```python
import sys
import gc

# 引用计数
a = []
b = a
print(sys.getrefcount(a))  # 3 (a, b, getrefcount参数)

# 循环引用问题
class Node:
    def __init__(self, name):
        self.name = name
        self.parent = None
        self.children = []
    
    def add_child(self, child):
        child.parent = self
        self.children.append(child)
    
    def __del__(self):
        print(f"Node {self.name} deleted")

# 创建循环引用
parent = Node("parent")
child = Node("child")
parent.add_child(child)

# 即使删除引用，由于循环引用，对象不会被立即回收
del parent
del child

# 强制垃圾回收
gc.collect()

# 使用 weakref 打破循环引用
import weakref

class NodeSafe:
    def __init__(self, name):
        self.name = name
        self._parent = None
        self.children = []
    
    @property
    def parent(self):
        return self._parent() if self._parent else None
    
    @parent.setter
    def parent(self, node):
        self._parent = weakref.ref(node) if node else None
    
    def __del__(self):
        print(f"NodeSafe {self.name} deleted")

# 现在可以正常回收了
parent = NodeSafe("parent")
child = NodeSafe("child")
child.parent = parent
parent.children.append(child)

del parent
del child  # 这次会立即看到删除消息
```

### 1.2 内存分析工具

```python
import tracemalloc
import linecache

# 启动内存跟踪
tracemalloc.start()

# 执行一些操作
data = [i ** 2 for i in range(100000)]
del data
data2 = {i: i ** 2 for i in range(100000)}

# 获取内存快照
snapshot = tracemalloc.take_snapshot()
top_stats = snapshot.statistics('lineno')  # 按行号统计

print("Top 10 memory consumers:")
for stat in top_stats[:10]:
    print(f"{stat.size / 1024:.1f} KiB: {stat.traceback.format()[-1]}")

# 对比两个快照
def analyze_memory_growth():
    tracemalloc.start()
    
    # 第一个快照
    snapshot1 = tracemalloc.take_snapshot()
    
    # 执行操作
    large_list = [0] * 1000000
    
    # 第二个快照
    snapshot2 = tracemalloc.take_snapshot()
    
    # 对比
    top_diff = snapshot2.compare_to(snapshot1, 'lineno')
    
    print("\nMemory growth:")
    for stat in top_diff[:5]:
        if stat.size_diff > 0:
            print(f"+{stat.size_diff / 1024 / 1024:.2f} MiB: {stat.traceback.format()[-1]}")
    
    tracemalloc.stop()

# 使用 pympler 分析对象大小
from pympler import asizeof, tracker

def analyze_object_size():
    # 对比不同数据结构的内存占用
    list_data = list(range(10000))
    tuple_data = tuple(range(10000))
    
    print(f"List size: {asizeof.asizeof(list_data) / 1024:.1f} KiB")
    print(f"Tuple size: {asizeof.asizeof(tuple_data) / 1024:.1f} KiB")
    
    # 对象跟踪器
    tr = tracker.SummaryTracker()
    
    large_dict = {i: i * 2 for i in range(10000)}
    
    print("\nNew objects:")
    tr.print_diff()
```

## 2. 内存优化技巧

### 2.1 __slots__ 优化

```python
class RegularClass:
    """普通类，使用 __dict__"""
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z

class SlottedClass:
    """使用 __slots__ 优化内存"""
    __slots__ = ['x', 'y', 'z']
    
    def __init__(self, x, y, z):
        self.x = x
        self.y = y
        self.z = z

# 内存对比
import sys

regular = RegularClass(1, 2, 3)
slotted = SlottedClass(1, 2, 3)

print(f"Regular instance: {sys.getsizeof(regular)} bytes")
print(f"Slotted instance: {sys.getsizeof(slotted)} bytes")

# 大规模创建时的差异
def memory_usage(cls, n=100000):
    objects = [cls(i, i+1, i+2) for i in range(n)]
    return sum(sys.getsizeof(obj) for obj in objects)

# print(f"100K Regular: {memory_usage(RegularClass) / 1024 / 1024:.1f} MiB")
# print(f"100K Slotted: {memory_usage(SlottedClass) / 1024 / 1024:.1f} MiB")
```

### 2.2 生成器与惰性求值

```python
from typing import Iterator, Iterable
import functools

# 1. 使用生成器代替列表
def process_large_file(filename: str) -> Iterator[dict]:
    """惰性处理大文件"""
    with open(filename, 'r') as f:
        for line in f:
            yield parse_line(line)

def parse_line(line: str) -> dict:
    # 解析逻辑
    return {"data": line.strip()}

# 2. 生成器管道
def read_numbers(filename: str) -> Iterator[int]:
    with open(filename) as f:
        for line in f:
            yield int(line.strip())

def filter_even(numbers: Iterator[int]) -> Iterator[int]:
    for n in numbers:
        if n % 2 == 0:
            yield n

def square(numbers: Iterator[int]) -> Iterator[int]:
    for n in numbers:
        yield n ** 2

def take(n: int, iterable: Iterable) -> Iterator:
    """取前n个元素"""
    for i, item in enumerate(iterable):
        if i >= n:
            break
        yield item

# 组合管道（零中间内存占用）
# result = sum(take(1000, square(filter_even(read_numbers("numbers.txt")))))

# 3. 使用 itertools 优化
import itertools

def efficient_processing(data: list, batch_size: int = 1000):
    """分批处理大数据"""
    iterator = iter(data)
    while True:
        batch = list(itertools.islice(iterator, batch_size))
        if not batch:
            break
        yield batch

# 4. 使用 map/filter 的惰性版本
from functools import reduce

def lazy_pipeline():
    # 这些操作都是惰性的，直到最后求值
    numbers = range(10_000_000)  # 不是列表，是range对象
    evens = filter(lambda x: x % 2 == 0, numbers)
    squares = map(lambda x: x ** 2, evens)
    return sum(itertools.islice(squares, 1000))  # 只计算前1000个
```

### 2.3 对象池模式

```python
from typing import Type, Dict, List, Any
import weakref

class ObjectPool:
    """通用对象池"""
    
    def __init__(self, 
                 factory: callable,
                 max_size: int = 100,
                 reset_func: callable = None):
        self.factory = factory
        self.max_size = max_size
        self.reset_func = reset_func
        self._available: List[Any] = []
        self._in_use: weakref.WeakSet = weakref.WeakSet()
    
    def acquire(self) -> Any:
        """获取对象"""
        if self._available:
            obj = self._available.pop()
        else:
            obj = self.factory()
        
        self._in_use.add(obj)
        return obj
    
    def release(self, obj: Any) -> None:
        """释放对象回池"""
        if obj in self._in_use:
            self._in_use.discard(obj)
            
            if len(self._available) < self.max_size:
                if self.reset_func:
                    self.reset_func(obj)
                self._available.append(obj)
    
    def __enter__(self):
        return self.acquire()
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.release(self._obj)

# 使用示例：数据库连接池
class Connection:
    _id_counter = 0
    
    def __init__(self):
        Connection._id_counter += 1
        self.id = Connection._id_counter
        print(f"Created connection {self.id}")
    
    def execute(self, query: str):
        return f"Executed {query} on {self.id}"
    
    def reset(self):
        print(f"Resetting connection {self.id}")

connection_pool = ObjectPool(
    factory=Connection,
    max_size=5,
    reset_func=lambda c: c.reset()
)

# 使用
conn = connection_pool.acquire()
result = conn.execute("SELECT * FROM users")
connection_pool.release(conn)
```

## 3. 性能优化策略

### 3.1 代码性能分析

```python
import cProfile
import pstats
import io
from functools import wraps
import time

def profile_func(func):
    """函数性能分析装饰器"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        profiler = cProfile.Profile()
        profiler.enable()
        
        result = func(*args, **kwargs)
        
        profiler.disable()
        
        # 输出统计
        s = io.StringIO()
        stats = pstats.Stats(profiler, stream=s).sort_stats('cumulative')
        stats.print_stats(20)  # 打印前20个
        print(s.getvalue())
        
        return result
    return wrapper

def benchmark(iterations: int = 1000):
    """基准测试装饰器"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # 预热
            func(*args, **kwargs)
            
            # 正式测试
            start = time.perf_counter()
            for _ in range(iterations):
                result = func(*args, **kwargs)
            elapsed = time.perf_counter() - start
            
            avg_time = elapsed / iterations * 1000
            print(f"{func.__name__}: {avg_time:.3f} ms/iter (avg of {iterations})")
            return result
        return wrapper
    return decorator

# 使用 line_profiler 进行逐行分析
# 需要: pip install line_profiler

# @profile  # 添加此行使用 line_profiler
@benchmark(iterations=100)
def slow_function(n: int) -> int:
    """示例慢函数"""
    result = 0
    for i in range(n):
        result += sum(range(i))
    return result
```

### 3.2 算法优化

```python
from functools import lru_cache, cache
from typing import List

# 1. 使用缓存
@lru_cache(maxsize=128)
def fibonacci(n: int) -> int:
    """带缓存的斐波那契"""
    if n < 2:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)

# Python 3.9+ 使用无限制缓存
# @cache
def expensive_calculation(x: int, y: int) -> int:
    # 模拟耗时计算
    import time
    time.sleep(0.001)
    return x ** y

# 2. 使用集合进行成员检查
class FastLookup:
    def __init__(self, items: List[str]):
        self.items = items
        self._item_set = set(items)  # O(1) 查找
    
    def contains(self, item: str) -> bool:
        return item in self._item_set  # O(1)
    
    def contains_slow(self, item: str) -> bool:
        return item in self.items  # O(n)

# 3. 使用局部变量加速
class OptimizedLoop:
    def slow_sum(self, data: List[int]) -> int:
        """慢版本：反复解析全局/属性"""
        result = 0
        for i in range(len(data)):
            result = result + data[i]
        return result
    
    def fast_sum(self, data: List[int]) -> int:
        """快版本：使用局部变量"""
        result = 0
        append = result.__add__
        data_local = data
        for item in data_local:
            result = append(item)
        return result
    
    def fastest_sum(self, data: List[int]) -> int:
        """最快版本：使用内置函数"""
        return sum(data)

# 4. 列表推导式 vs 循环
def slow_build_list(n: int) -> List[int]:
    """慢版本"""
    result = []
    for i in range(n):
        if i % 2 == 0:
            result.append(i ** 2)
    return result

def fast_build_list(n: int) -> List[int]:
    """快版本"""
    return [i ** 2 for i in range(n) if i % 2 == 0]

# 5. 使用数组代替列表（数值计算）
import array

def compare_array_list():
    n = 1000000
    
    # 列表
    list_data = list(range(n))
    
    # 数组（更紧凑）
    array_data = array.array('l', range(n))
    
    print(f"List size: {sys.getsizeof(list_data) / 1024 / 1024:.2f} MiB")
    print(f"Array size: {sys.getsizeof(array_data) / 1024 / 1024:.2f} MiB")
```

### 3.3 使用 NumPy 进行数值计算

```python
import numpy as np

def numpy_optimization():
    """NumPy优化示例"""
    n = 1000000
    
    # 纯Python
    py_data = list(range(n))
    
    # NumPy
    np_data = np.arange(n)
    
    # 向量化操作（比循环快100倍）
    # Python方式
    # py_result = [x ** 2 + 2 * x + 1 for x in py_data]
    
    # NumPy方式
    np_result = np_data ** 2 + 2 * np_data + 1
    
    # 广播
    matrix = np.random.rand(1000, 1000)
    vector = np.random.rand(1000)
    result = matrix + vector  # 广播加法
    
    # 使用 Numba 加速（JIT编译）
    # from numba import jit
    # 
    # @jit(nopython=True)
    # def fast_loop(data):
    #     result = np.empty_like(data)
    #     for i in range(len(data)):
    #         result[i] = data[i] ** 2
    #     return result
```

## 4. 性能优化检查清单

```python
"""
Python 性能优化检查清单：

1. 算法层面
   [ ] 选择合适的数据结构（set/dict 用于查找）
   [ ] 使用生成器处理大数据
   [ ] 减少不必要的计算
   [ ] 考虑使用缓存（lru_cache）

2. 代码层面
   [ ] 使用局部变量
   [ ] 使用列表/字典推导式
   [ ] 避免重复的属性查找
   [ ] 使用内置函数（map, filter, sum等）

3. 内存层面
   [ ] 使用 __slots__ 减少内存占用
   [ ] 及时释放不再使用的对象
   [ ] 使用 weakref 打破循环引用
   [ ] 考虑使用对象池

4. 并发层面
   [ ] 使用多线程处理I/O密集型任务
   [ ] 使用多进程处理CPU密集型任务
   [ ] 使用 asyncio 处理高并发I/O

5. 工具层面
   [ ] 使用 cProfile 分析性能瓶颈
   [ ] 使用 line_profiler 逐行分析
   [ ] 使用 memory_profiler 分析内存
   [ ] 使用 tracemalloc 追踪内存分配
"""

# 实用工具函数
class PerformanceUtils:
    @staticmethod
    def compare_implementations(*funcs, args=(), iterations=1000):
        """对比多个实现的性能"""
        results = []
        for func in funcs:
            start = time.perf_counter()
            for _ in range(iterations):
                func(*args)
            elapsed = time.perf_counter() - start
            results.append((func.__name__, elapsed))
        
        # 排序并打印
        results.sort(key=lambda x: x[1])
        fastest = results[0][1]
        
        print(f"Performance comparison ({iterations} iterations):")
        for name, elapsed in results:
            ratio = elapsed / fastest
            print(f"  {name:20s}: {elapsed*1000:.3f}ms ({ratio:.2f}x)")
        
        return results
    
    @staticmethod
    def memory_usage(func, *args, **kwargs):
        """测量函数内存使用"""
        tracemalloc.start()
        
        snapshot1 = tracemalloc.take_snapshot()
        result = func(*args, **kwargs)
        snapshot2 = tracemalloc.take_snapshot()
        
        top_stats = snapshot2.compare_to(snapshot1, 'lineno')
        total_growth = sum(stat.size_diff for stat in top_stats if stat.size_diff > 0)
        
        tracemalloc.stop()
        
        return {
            'result': result,
            'memory_growth_bytes': total_growth,
            'memory_growth_mb': total_growth / 1024 / 1024
        }

# 使用示例
def implementation1():
    return sum([i ** 2 for i in range(10000)])

def implementation2():
    return sum(i ** 2 for i in range(10000))

def implementation3():
    total = 0
    for i in range(10000):
        total += i ** 2
    return total

# PerformanceUtils.compare_implementations(
#     implementation1, 
#     implementation2, 
#     implementation3,
#     iterations=1000
# )
```

## Day 1 小结

今天的内容涵盖了Python高级编程的核心主题：

1. **迭代协议与生成器** - 掌握惰性求值和数据管道
2. **装饰器与描述符** - 理解Python的属性控制机制
3. **元类与元编程** - 学习类和对象的动态创建
4. **并发编程** - 选择合适的并发模型（threading/multiprocessing/asyncio）
5. **内存与性能** - 优化代码性能和内存使用

### 关键要点
- Pythonic 的代码 = 简洁 + 高效 + 可读
- 选择合适的工具和数据结构
- 先写对，再写好，最后优化
- 测量是优化的前提

---

现在进入 **Day 1 练习** 环节！
