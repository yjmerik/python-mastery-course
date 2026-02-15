# Day 1 课后练习 - Python高级语法

## 练习目标
通过实践掌握Python高级特性，构建一个高性能的日志处理管道系统。

---

## 练习 1：迭代器与生成器 (20分)

### 题目
实现一个支持过滤、转换和限制的通用数据管道类 `DataPipeline`。

### 要求
1. 实现 `DataPipeline` 类，支持链式调用
2. 支持以下操作：
   - `filter(predicate)`: 根据条件过滤数据
   - `map(transform)`: 转换数据
   - `take(n)`: 只取前n个元素
   - `skip(n)`: 跳过前n个元素
3. 所有操作必须惰性执行

### 示例
```python
pipeline = DataPipeline(range(1000))
result = (pipeline
    .filter(lambda x: x % 2 == 0)
    .map(lambda x: x ** 2)
    .skip(10)
    .take(5)
    .collect(list))

# result 应该是 [400, 484, 576, 676, 784]
```

---

## 练习 2：装饰器设计 (20分)

### 题目
实现以下三个装饰器：

1. **`@retry(max_attempts=3, delay=1.0)`**: 失败时重试
2. **`@cache_result(ttl=60)`**: 带过期时间的缓存
3. **`@validate_types`**: 自动验证函数参数类型

### 要求
- `retry`: 捕获指定异常，延迟后重试
- `cache_result`: 使用内存缓存，支持TTL（生存时间）
- `validate_types`: 读取函数注解，自动验证参数类型

### 示例
```python
@retry(max_attempts=3, delay=0.5, exceptions=(ConnectionError,))
def fetch_data(url: str) -> dict:
    # 可能抛出 ConnectionError
    pass

@cache_result(ttl=10)
def expensive_calculation(n: int) -> int:
    time.sleep(1)
    return n ** 2

@validate_types
def add(x: int, y: int) -> int:
    return x + y

add(1, "2")  # 应该抛出 TypeError
```

---

## 练习 3：描述符实现 (20分)

### 题目
实现一个 `TypedModel` 基类，支持自动类型检查和默认值。

### 要求
1. 创建 `TypedModel` 元类或基类
2. 支持字段类型注解
3. 自动进行类型验证
4. 支持字段默认值
5. 支持可选字段

### 示例
```python
class User(TypedModel):
    name: str
    age: int
    email: str = ""
    is_active: bool = True
    optional_field: Optional[str] = None

user = User(name="Alice", age=30)
user.age = "thirty"  # 应该抛出 TypeError
```

---

## 练习 4：并发编程 (20分)

### 题目
实现一个并发文件下载器 `ConcurrentDownloader`。

### 要求
1. 支持多种并发模式：threading / asyncio / multiprocessing
2. 支持限制并发数
3. 支持进度报告
4. 支持失败重试
5. 提供统一的接口

### 示例
```python
downloader = ConcurrentDownloader(
    mode='asyncio',  # 或 'threading', 'multiprocessing'
    max_concurrent=10,
    retry=3
)

urls = ["http://example.com/file1", "http://example.com/file2", ...]
results = downloader.download_all(urls)

for result in results:
    print(f"{result.url}: {result.status}, {result.size} bytes")
```

---

## 练习 5：综合项目 - 日志处理管道 (20分)

### 题目
结合前面所有知识点，实现一个高性能的日志处理系统。

### 要求

#### 5.1 日志解析器 (LogParser)
```python
class LogParser:
    """解析各种格式的日志文件"""
    
    def parse_apache_log(self, line: str) -> dict:
        # 解析Apache日志格式
        pass
    
    def parse_json_log(self, line: str) -> dict:
        # 解析JSON格式日志
        pass
    
    def parse_csv_log(self, line: str) -> dict:
        # 解析CSV格式日志
        pass
```

#### 5.2 日志过滤器 (LogFilter)
```python
class LogFilter:
    """支持多种过滤条件的日志过滤器"""
    
    @staticmethod
    def by_level(level: str):
        """按日志级别过滤"""
        pass
    
    @staticmethod
    def by_time_range(start: datetime, end: datetime):
        """按时间范围过滤"""
        pass
    
    @staticmethod
    def by_keyword(keyword: str):
        """按关键词过滤"""
        pass
    
    @staticmethod
    def compose(*filters):
        """组合多个过滤器"""
        pass
```

#### 5.3 日志处理器 (LogProcessor)
```python
class LogProcessor:
    """高性能日志处理器"""
    
    def __init__(self, parser: LogParser, filters: List[callable] = None):
        self.parser = parser
        self.filters = filters or []
    
    def process_file(self, filepath: str) -> Iterator[dict]:
        """惰性处理日志文件"""
        pass
    
    def process_files(self, filepaths: List[str], mode: str = 'threading'):
        """并发处理多个文件"""
        pass
    
    def aggregate(self, field: str) -> dict:
        """按字段聚合统计"""
        pass
```

#### 5.4 使用示例
```python
# 创建处理器
parser = LogParser()
processor = LogProcessor(
    parser=parser,
    filters=[
        LogFilter.by_level('ERROR'),
        LogFilter.by_time_range(yesterday, now)
    ]
)

# 处理单个文件
for log_entry in processor.process_file('app.log'):
    print(log_entry)

# 并发处理多个文件
results = processor.process_files(
    ['app1.log', 'app2.log', 'app3.log'],
    mode='asyncio'
)

# 统计
stats = processor.aggregate('level')
print(f"ERROR: {stats.get('ERROR', 0)}")
```

---

## 评分标准

| 项目 | 分值 | 评分要点 |
|------|------|----------|
| 练习1 | 20分 | 惰性执行、链式调用、功能完整 |
| 练习2 | 20分 | 装饰器实现正确、参数处理完善 |
| 练习3 | 20分 | 类型检查、默认值、可选字段 |
| 练习4 | 20分 | 多模式支持、并发控制、错误处理 |
| 练习5 | 20分 | 代码结构、性能优化、功能完整 |

---

## 提交要求

1. 代码文件：`exercises/day01/solutions/`
2. 每个练习单独一个Python文件
3. 包含测试用例
4. 编写 README 说明如何运行

## 参考完成时间

- 练习1-4：各30分钟
- 练习5：2-3小时
- 总计：4-5小时

---

祝你学习愉快！遇到问题请参考 `solutions/` 目录中的参考答案。
