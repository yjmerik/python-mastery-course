# Day 1 - 第4课：并发编程模型

## 1. Python 并发模型概览

Python提供了多种并发编程方式，选择合适的模型至关重要：

| 模型 | 适用场景 | 特点 |
|------|----------|------|
| threading | I/O密集型 | 受GIL限制，无法真正并行 |
| multiprocessing | CPU密集型 | 真正并行，但开销大 |
| asyncio | 高并发I/O | 单线程异步，协程模型 |
| concurrent.futures | 统一接口 | 简化线程/进程池使用 |

## 2. 深入理解 GIL

```python
import sys

# GIL (Global Interpreter Lock) 是CPython的实现细节
# 它确保同一时刻只有一个线程执行Python字节码

# 检查GIL影响
def cpu_bound_task(n):
    """纯CPU计算任务"""
    count = 0
    for i in range(n):
        count += i ** 2
    return count

# 单线程执行
import time

start = time.time()
cpu_bound_task(10_000_000)
cpu_bound_task(10_000_000)
print(f"单线程: {time.time() - start:.2f}s")

# 多线程执行（受GIL限制，不会更快）
import threading

start = time.time()
t1 = threading.Thread(target=cpu_bound_task, args=(10_000_000,))
t2 = threading.Thread(target=cpu_bound_task, args=(10_000_000,))
t1.start()
t2.start()
t1.join()
t2.join()
print(f"多线程: {time.time() - start:.2f}s")
```

## 3. threading 模块

### 3.1 基础用法

```python
import threading
import queue
import requests
from typing import List

class DownloadWorker(threading.Thread):
    """下载工作线程"""
    
    def __init__(self, task_queue: queue.Queue, result_queue: queue.Queue):
        super().__init__(daemon=True)
        self.task_queue = task_queue
        self.result_queue = result_queue
        self._stop_event = threading.Event()
    
    def run(self):
        while not self._stop_event.is_set():
            try:
                url = self.task_queue.get(timeout=1)
                if url is None:  # 毒丸信号
                    break
                
                result = self.download(url)
                self.result_queue.put(('success', url, result))
                
            except queue.Empty:
                continue
            except Exception as e:
                self.result_queue.put(('error', url, str(e)))
            finally:
                self.task_queue.task_done()
    
    def download(self, url: str) -> dict:
        # 模拟下载
        import random
        time.sleep(random.uniform(0.1, 0.5))
        return {'url': url, 'size': len(url)}
    
    def stop(self):
        self._stop_event.set()

# 使用线程池下载
def download_urls(urls: List[str], num_workers: int = 4) -> List[dict]:
    task_queue = queue.Queue()
    result_queue = queue.Queue()
    
    # 创建工作者线程
    workers = []
    for _ in range(num_workers):
        worker = DownloadWorker(task_queue, result_queue)
        worker.start()
        workers.append(worker)
    
    # 添加任务
    for url in urls:
        task_queue.put(url)
    
    # 等待所有任务完成
    task_queue.join()
    
    # 发送毒丸信号
    for _ in range(num_workers):
        task_queue.put(None)
    
    # 收集结果
    results = []
    for _ in urls:
        status, url, data = result_queue.get()
        results.append({'status': status, 'url': url, 'data': data})
    
    return results
```

### 3.2 线程同步机制

```python
import threading
from typing import Optional

# 1. Lock - 互斥锁
class Counter:
    def __init__(self):
        self.value = 0
        self._lock = threading.Lock()
    
    def increment(self):
        with self._lock:  # 上下文管理器语法
            self.value += 1
            return self.value

# 2. RLock - 可重入锁
class RecursiveCounter:
    """支持递归调用的计数器"""
    def __init__(self):
        self.value = 0
        self._lock = threading.RLock()
    
    def increment(self):
        with self._lock:
            self.value += 1
            self._notify()  # 在同一线程中可以再次获取锁
    
    def _notify(self):
        with self._lock:
            print(f"Value changed to {self.value}")

# 3. Condition - 条件变量
class BoundedBuffer:
    """有界缓冲区 - 生产者消费者模型"""
    
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.buffer = []
        self.lock = threading.Lock()
        self.not_full = threading.Condition(self.lock)
        self.not_empty = threading.Condition(self.lock)
    
    def put(self, item):
        with self.not_full:
            while len(self.buffer) >= self.capacity:
                self.not_full.wait()  # 缓冲区满，等待
            
            self.buffer.append(item)
            self.not_empty.notify()  # 通知消费者
    
    def get(self):
        with self.not_empty:
            while len(self.buffer) == 0:
                self.not_empty.wait()  # 缓冲区空，等待
            
            item = self.buffer.pop(0)
            self.not_full.notify()  # 通知生产者
            return item

# 4. Semaphore - 信号量
class ConnectionPool:
    """连接池 - 限制并发连接数"""
    
    def __init__(self, max_connections: int):
        self.semaphore = threading.Semaphore(max_connections)
        self.connections = []
    
    def acquire(self):
        self.semaphore.acquire()
        # 获取连接
        return self._create_connection()
    
    def release(self, conn):
        # 释放连接
        self.semaphore.release()
    
    def _create_connection(self):
        return {"id": id(object())}
    
    def __enter__(self):
        self._conn = self.acquire()
        return self._conn
    
    def __exit__(self, *args):
        self.release(self._conn)

# 5. Event - 事件通知
class Service:
    def __init__(self):
        self._ready = threading.Event()
        self._shutdown = threading.Event()
    
    def start(self):
        threading.Thread(target=self._run).start()
    
    def _run(self):
        # 初始化
        time.sleep(1)
        self._ready.set()  # 通知已就绪
        
        while not self._shutdown.is_set():
            # 服务工作
            time.sleep(0.1)
    
    def wait_for_ready(self, timeout: Optional[float] = None):
        return self._ready.wait(timeout)
    
    def shutdown(self):
        self._shutdown.set()
```

### 3.3 Thread-Local 存储

```python
import threading

class DatabaseConnection:
    """线程本地存储示例"""
    
    _local = threading.local()
    
    @classmethod
    def get_connection(cls):
        """每个线程获取自己的连接"""
        if not hasattr(cls._local, 'connection'):
            cls._local.connection = cls._create_connection()
        return cls._local.connection
    
    @classmethod
    def _create_connection(cls):
        print(f"Creating connection for thread {threading.current_thread().name}")
        return {"thread": threading.current_thread().name}

def worker():
    conn = DatabaseConnection.get_connection()
    print(f"Using connection: {conn}")

# 每个线程有自己的连接
threads = [threading.Thread(target=worker) for _ in range(3)]
for t in threads:
    t.start()
for t in threads:
    t.join()
```

## 4. multiprocessing 模块

### 4.1 基础用法

```python
import multiprocessing as mp
from typing import List
import os

def cpu_task(data: List[int]) -> int:
    """CPU密集型任务 - 在独立进程中运行，不受GIL限制"""
    print(f"Processing in process {os.getpid()}")
    return sum(x ** 2 for x in data)

# 使用进程池
def parallel_process(data: List[List[int]], num_processes: int = None) -> List[int]:
    with mp.Pool(processes=num_processes) as pool:
        results = pool.map(cpu_task, data)
    return results

# 使用示例
if __name__ == '__main__':
    data_chunks = [
        list(range(1000000)),
        list(range(1000000, 2000000)),
        list(range(2000000, 3000000)),
        list(range(3000000, 4000000)),
    ]
    
    start = time.time()
    results = parallel_process(data_chunks)
    print(f"并行处理结果: {results[:3]}...")
    print(f"耗时: {time.time() - start:.2f}s")
```

### 4.2 进程间通信

```python
import multiprocessing as mp
from multiprocessing import Queue, Pipe, Manager, Value, Array

# 1. Queue - 进程间队列
def producer(queue: Queue, items: List[int]):
    for item in items:
        queue.put(item)
        print(f"Produced: {item}")
    queue.put(None)  # 结束信号

def consumer(queue: Queue):
    while True:
        item = queue.get()
        if item is None:
            break
        print(f"Consumed: {item}")

# 2. Pipe - 双向通信
def worker_pipe(conn):
    conn.send("Hello from worker")
    response = conn.recv()
    print(f"Worker received: {response}")
    conn.close()

# 3. Manager - 共享对象
class SharedState:
    def __init__(self):
        self.manager = Manager()
        self.counter = self.manager.Value('i', 0)  # 整数
        self.data = self.manager.list()  # 列表
        self.dict_data = self.manager.dict()  # 字典
        self.lock = self.manager.Lock()
    
    def increment(self):
        with self.lock:
            self.counter.value += 1
    
    def add_data(self, item):
        with self.lock:
            self.data.append(item)

# 4. Value/Array - 共享内存
from ctypes import c_double

def compute_shared(counter: Value, arr: Array, index: int):
    """使用共享内存"""
    # 计算结果写入共享数组
    arr[index] = index ** 2
    
    # 使用锁更新计数器
    with counter.get_lock():
        counter.value += 1

# 使用示例
if __name__ == '__main__':
    # Value/Array 示例
    counter = Value('i', 0)
    arr = Array(c_double, 10)
    
    processes = [
        mp.Process(target=compute_shared, args=(counter, arr, i))
        for i in range(10)
    ]
    
    for p in processes:
        p.start()
    for p in processes:
        p.join()
    
    print(f"Counter: {counter.value}")
    print(f"Array: {list(arr)}")
```

## 5. asyncio - 异步编程

### 5.1 核心概念

```python
import asyncio
from typing import AsyncGenerator, AsyncIterator

# 1. async/await 基础
async def say_after(delay: float, what: str):
    await asyncio.sleep(delay)
    print(what)

async def main():
    print(f"started at {time.strftime('%X')}")
    
    # 顺序执行
    await say_after(1, 'hello')
    await say_after(2, 'world')
    
    print(f"finished at {time.strftime('%X')}")

# 并发执行
async def main_concurrent():
    print(f"started at {time.strftime('%X')}")
    
    task1 = asyncio.create_task(say_after(1, 'hello'))
    task2 = asyncio.create_task(say_after(2, 'world'))
    
    await task1
    await task2
    
    print(f"finished at {time.strftime('%X')}")

# 使用 gather 简化
async def main_gather():
    await asyncio.gather(
        say_after(1, 'hello'),
        say_after(2, 'world'),
        say_after(1, '!!!')
    )

# 2. 异步上下文管理器
class AsyncDatabase:
    def __init__(self, dsn: str):
        self.dsn = dsn
    
    async def __aenter__(self):
        print(f"Connecting to {self.dsn}")
        await asyncio.sleep(0.1)  # 模拟连接
        self.connection = {"dsn": self.dsn, "id": id(self)}
        return self.connection
    
    async def __aexit__(self, exc_type, exc, tb):
        print(f"Closing connection {self.connection['id']}")
        await asyncio.sleep(0.05)  # 模拟关闭

# 3. 异步迭代器
class AsyncDataSource:
    def __init__(self, data: list):
        self.data = data
        self.index = 0
    
    def __aiter__(self):
        return self
    
    async def __anext__(self):
        if self.index >= len(self.data):
            raise StopAsyncIteration
        
        # 模拟异步获取数据
        await asyncio.sleep(0.01)
        value = self.data[self.index]
        self.index += 1
        return value

# 使用异步迭代器
async def process_data():
    source = AsyncDataSource(range(5))
    async for item in source:
        print(f"Processing: {item}")

# 4. 异步生成器
async def async_range(n: int) -> AsyncGenerator[int, None]:
    for i in range(n):
        await asyncio.sleep(0.01)
        yield i

async def use_async_generator():
    async for i in async_range(5):
        print(f"Got: {i}")
```

### 5.2 实际应用：异步 HTTP 客户端

```python
import asyncio
import aiohttp
from typing import List, Dict
from dataclasses import dataclass

@dataclass
class FetchResult:
    url: str
    status: int
    content_length: int
    elapsed: float

class AsyncHTTPClient:
    """异步HTTP客户端"""
    
    def __init__(self, max_concurrent: int = 10, timeout: float = 30.0):
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self.session: aiohttp.ClientSession = None
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(timeout=self.timeout)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.session.close()
    
    async def fetch(self, url: str) -> FetchResult:
        """获取单个URL"""
        async with self.semaphore:  # 限制并发数
            start = time.time()
            try:
                async with self.session.get(url) as response:
                    content = await response.read()
                    return FetchResult(
                        url=url,
                        status=response.status,
                        content_length=len(content),
                        elapsed=time.time() - start
                    )
            except Exception as e:
                return FetchResult(
                    url=url,
                    status=0,
                    content_length=0,
                    elapsed=time.time() - start
                )
    
    async def fetch_many(self, urls: List[str]) -> List[FetchResult]:
        """并发获取多个URL"""
        tasks = [self.fetch(url) for url in urls]
        return await asyncio.gather(*tasks, return_exceptions=True)

# 使用示例
async def demo():
    urls = [
        "https://httpbin.org/get",
        "https://httpbin.org/delay/1",
        "https://httpbin.org/delay/2",
    ] * 10
    
    async with AsyncHTTPClient(max_concurrent=5) as client:
        results = await client.fetch_many(urls)
        
        for r in results:
            if isinstance(r, Exception):
                print(f"Error: {r}")
            else:
                print(f"{r.url}: {r.status}, {r.content_length} bytes, {r.elapsed:.2f}s")

# asyncio.run(demo())
```

### 5.3 asyncio 设计模式

```python
import asyncio
from asyncio import Queue, Task
from typing import Callable, Set

class WorkerPool:
    """异步工作线程池"""
    
    def __init__(self, num_workers: int, handler: Callable):
        self.num_workers = num_workers
        self.handler = handler
        self.queue: Queue = Queue()
        self.workers: Set[Task] = set()
        self._shutdown = False
    
    async def start(self):
        """启动工作线程"""
        for i in range(self.num_workers):
            task = asyncio.create_task(self._worker(f"worker-{i}"))
            self.workers.add(task)
    
    async def _worker(self, name: str):
        """工作线程主循环"""
        print(f"{name} started")
        while not self._shutdown:
            try:
                item = await asyncio.wait_for(self.queue.get(), timeout=1.0)
                if item is None:  # 毒丸
                    break
                
                await self.handler(item)
                self.queue.task_done()
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                print(f"{name} error: {e}")
        
        print(f"{name} stopped")
    
    async def submit(self, item):
        """提交任务"""
        await self.queue.put(item)
    
    async def shutdown(self):
        """优雅关闭"""
        self._shutdown = True
        
        # 发送毒丸
        for _ in self.workers:
            await self.queue.put(None)
        
        # 等待所有任务完成
        await asyncio.gather(*self.workers, return_exceptions=True)

# 使用示例
async def process_item(item: dict):
    print(f"Processing: {item}")
    await asyncio.sleep(0.5)

async def main():
    pool = WorkerPool(num_workers=3, handler=process_item)
    await pool.start()
    
    # 提交任务
    for i in range(10):
        await pool.submit({"id": i, "data": f"task-{i}"})
    
    await asyncio.sleep(2)
    await pool.shutdown()

# asyncio.run(main())
```

## 6. concurrent.futures - 统一接口

```python
from concurrent.futures import (
    ThreadPoolExecutor, 
    ProcessPoolExecutor,
    as_completed,
    wait
)
from typing import List, Callable
import time

def fetch_url(url: str) -> dict:
    """模拟网络请求"""
    time.sleep(0.5)
    return {"url": url, "status": 200}

def process_data(data: List[int]) -> int:
    """CPU密集型处理"""
    return sum(x ** 2 for x in data)

class TaskExecutor:
    """统一的任务执行器"""
    
    def __init__(self, max_workers: int = 4):
        self.max_workers = max_workers
    
    def map_thread(self, func: Callable, items: List, timeout: float = None):
        """使用线程池并发执行I/O密集型任务"""
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            return list(executor.map(func, items, timeout=timeout))
    
    def map_process(self, func: Callable, items: List, timeout: float = None):
        """使用进程池并发执行CPU密集型任务"""
        with ProcessPoolExecutor(max_workers=self.max_workers) as executor:
            return list(executor.map(func, items, timeout=timeout))
    
    def submit_with_callback(self, func: Callable, callback: Callable = None):
        """提交单个任务，支持回调"""
        with ThreadPoolExecutor() as executor:
            future = executor.submit(func)
            if callback:
                future.add_done_callback(
                    lambda f: callback(f.result())
                )
            return future.result()
    
    def execute_with_progress(self, func: Callable, items: List):
        """执行并显示进度"""
        results = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_item = {
                executor.submit(func, item): item 
                for item in items
            }
            
            for future in as_completed(future_to_item):
                item = future_to_item[future]
                try:
                    result = future.result()
                    results.append((item, result, None))
                except Exception as e:
                    results.append((item, None, e))
        
        return results

# 使用示例
if __name__ == '__main__':
    executor = TaskExecutor(max_workers=4)
    
    # I/O密集型任务
    urls = [f"https://example.com/{i}" for i in range(10)]
    results = executor.map_thread(fetch_url, urls)
    
    # CPU密集型任务
    data_chunks = [list(range(i * 100000, (i + 1) * 100000)) for i in range(4)]
    results = executor.map_process(process_data, data_chunks)
```

## 7. 并发模型选择决策树

```python
"""
选择并发模型的决策流程：

1. 任务是I/O密集型还是CPU密集型？
   
   I/O密集型（网络、文件、数据库）：
   ├── 需要极高并发（>1000）？
   │   └── 使用 asyncio
   ├── 需要与同步代码兼容？
   │   └── 使用 threading + ThreadPoolExecutor
   └── 需要简单实现？
       └── 使用 threading

   CPU密集型（计算、数据处理）：
   ├── 需要共享大量数据？
   │   └── 考虑使用 numpy/多进程共享内存
   └── 标准选择
       └── 使用 multiprocessing / ProcessPoolExecutor

2. 混合场景：
   └── 使用 asyncio 为主，通过 run_in_executor 调用同步代码
"""

# 混合使用示例：asyncio + 线程池
async def hybrid_example():
    """混合使用 asyncio 和线程池"""
    loop = asyncio.get_event_loop()
    
    # 在 asyncio 中运行同步I/O操作
    def sync_io_operation():
        time.sleep(1)  # 模拟同步I/O
        return "sync result"
    
    # 在线程池中执行
    result = await loop.run_in_executor(None, sync_io_operation)
    
    # 继续执行异步代码
    async with aiohttp.ClientSession() as session:
        async with session.get("https://example.com") as resp:
            data = await resp.text()
    
    return result, data[:100]

# 使用 asyncio.to_thread (Python 3.9+)
async def modern_hybrid():
    def blocking_call():
        time.sleep(1)
        return "done"
    
    # 自动在线程池中运行
    result = await asyncio.to_thread(blocking_call)
    return result
```

## 小结

本节核心要点：
1. **GIL** 限制线程的真正并行，但I/O操作会释放GIL
2. **threading** 适合I/O密集型，**multiprocessing** 适合CPU密集型
3. **asyncio** 提供最高效的I/O并发，但需要异步代码
4. **concurrent.futures** 提供统一的线程/进程池接口
5. 根据任务特性选择合适的并发模型，可以混合使用

---

**下一课**: 内存管理与性能优化 →
