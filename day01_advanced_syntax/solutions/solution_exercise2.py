"""
Day 1 Exercise 2 Solution: Decorators
"""
import time
import functools
from typing import Callable, Type, Any, get_type_hints
from inspect import signature

# 1. Retry Decorator
def retry(max_attempts: int = 3, delay: float = 1.0, exceptions: tuple = (Exception,)):
    """失败时重试的装饰器"""
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_attempts:
                        print(f"Attempt {attempt} failed: {e}. Retrying in {delay}s...")
                        time.sleep(delay)
            raise last_exception
        return wrapper
    return decorator


# 2. Cache Decorator with TTL
class TTLCache:
    """带TTL的缓存"""
    def __init__(self):
        self._cache = {}
    
    def get(self, key):
        if key in self._cache:
            value, expiry = self._cache[key]
            if time.time() < expiry:
                return value
            del self._cache[key]
        return None
    
    def set(self, key, value, ttl):
        self._cache[key] = (value, time.time() + ttl)
    
    def clear(self):
        self._cache.clear()

def cache_result(ttl: float = 60):
    """带过期时间的缓存装饰器"""
    cache = TTLCache()
    
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # 创建缓存键
            key = (args, tuple(sorted(kwargs.items())))
            
            # 尝试从缓存获取
            cached = cache.get(key)
            if cached is not None:
                print(f"Cache hit for {func.__name__}")
                return cached
            
            # 计算并缓存
            result = func(*args, **kwargs)
            cache.set(key, result, ttl)
            print(f"Cached result for {func.__name__}")
            return result
        
        # 附加清理方法
        wrapper.cache_clear = cache.clear
        return wrapper
    return decorator


# 3. Type Validation Decorator
def validate_types(func: Callable) -> Callable:
    """自动验证函数参数类型"""
    hints = get_type_hints(func)
    sig = signature(func)
    
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        # 绑定参数
        bound = sig.bind(*args, **kwargs)
        bound.apply_defaults()
        
        # 验证每个参数
        for name, value in bound.arguments.items():
            if name in hints:
                expected_type = hints[name]
                if not isinstance(value, expected_type):
                    raise TypeError(
                        f"Argument '{name}' must be {expected_type.__name__}, "
                        f"got {type(value).__name__}"
                    )
        
        return func(*args, **kwargs)
    return wrapper


# 测试
if __name__ == "__main__":
    # 测试 retry
    attempt_count = 0
    
    @retry(max_attempts=3, delay=0.1, exceptions=(ConnectionError,))
    def unreliable_function():
        global attempt_count
        attempt_count += 1
        if attempt_count < 3:
            raise ConnectionError("Network error")
        return "Success!"
    
    result = unreliable_function()
    print(f"Retry test: {result}")
    
    # 测试 cache
    call_count = 0
    
    @cache_result(ttl=2)
    def expensive_calculation(n: int) -> int:
        global call_count
        call_count += 1
        time.sleep(0.1)
        return n ** 2
    
    print(expensive_calculation(5))  # 计算
    print(expensive_calculation(5))  # 缓存命中
    print(f"Call count: {call_count}")  # 应该是1
    
    # 测试 validate_types
    @validate_types
    def add(x: int, y: int) -> int:
        return x + y
    
    print(add(1, 2))  # OK
    try:
        print(add(1, "2"))  # TypeError
    except TypeError as e:
        print(f"Validation caught: {e}")
