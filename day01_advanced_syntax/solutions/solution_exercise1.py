"""
Day 1 Exercise 1 Solution: Data Pipeline
"""
from typing import Callable, Iterator, TypeVar, List

T = TypeVar('T')
U = TypeVar('U')

class DataPipeline:
    """
    通用数据管道类，支持惰性求值和链式调用
    """
    
    def __init__(self, data: Iterator[T]):
        self._data = iter(data)
    
    def filter(self, predicate: Callable[[T], bool]) -> 'DataPipeline[T]':
        """过滤数据"""
        return DataPipeline(item for item in self._data if predicate(item))
    
    def map(self, transform: Callable[[T], U]) -> 'DataPipeline[U]':
        """转换数据"""
        return DataPipeline(transform(item) for item in self._data)
    
    def take(self, n: int) -> 'DataPipeline[T]':
        """取前n个元素"""
        def generator():
            for i, item in enumerate(self._data):
                if i >= n:
                    break
                yield item
        return DataPipeline(generator())
    
    def skip(self, n: int) -> 'DataPipeline[T]':
        """跳过前n个元素"""
        def generator():
            for i, item in enumerate(self._data):
                if i >= n:
                    yield item
        return DataPipeline(generator())
    
    def collect(self, collector: Callable[[Iterator[T]], U] = list) -> U:
        """收集结果"""
        return collector(self._data)
    
    def __iter__(self) -> Iterator[T]:
        return self._data


# 测试
if __name__ == "__main__":
    # 基本测试
    pipeline = DataPipeline(range(1000))
    result = (pipeline
        .filter(lambda x: x % 2 == 0)
        .map(lambda x: x ** 2)
        .skip(10)
        .take(5)
        .collect(list))
    
    print(f"Result: {result}")
    # Expected: [400, 484, 576, 676, 784]
    
    # 惰性求值测试
    def infinite_counter():
        i = 0
        while True:
            yield i
            i += 1
    
    # 可以处理无限序列
    result = (DataPipeline(infinite_counter())
        .filter(lambda x: x % 2 == 0)
        .take(5)
        .collect(list))
    
    print(f"Infinite result: {result}")
    # Expected: [0, 2, 4, 6, 8]
