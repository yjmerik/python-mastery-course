# Day 2 - 第2课：结构型设计模式

结构型模式关注如何组合类和对象以形成更大的结构。

## 1. 适配器模式 (Adapter)

将不兼容的接口转换为可兼容的接口。

```python
from abc import ABC, abstractmethod
from typing import Dict

# 目标接口
class MediaPlayer(ABC):
    @abstractmethod
    def play(self, filename: str) -> None:
        pass

# 被适配的类
class AdvancedMediaPlayer(ABC):
    @abstractmethod
    def play_mp4(self, filename: str) -> None:
        pass
    
    @abstractmethod
    def play_vlc(self, filename: str) -> None:
        pass

class Mp4Player(AdvancedMediaPlayer):
    def play_mp4(self, filename: str) -> None:
        print(f"Playing mp4 file: {filename}")
    
    def play_vlc(self, filename: str) -> None:
        pass

class VlcPlayer(AdvancedMediaPlayer):
    def play_mp4(self, filename: str) -> None:
        pass
    
    def play_vlc(self, filename: str) -> None:
        print(f"Playing vlc file: {filename}")

# 适配器
class MediaAdapter(MediaPlayer):
    def __init__(self, audio_type: str):
        self.audio_type = audio_type
        if audio_type == "vlc":
            self.advanced_player = VlcPlayer()
        elif audio_type == "mp4":
            self.advanced_player = Mp4Player()
    
    def play(self, filename: str) -> None:
        if self.audio_type == "vlc":
            self.advanced_player.play_vlc(filename)
        elif self.audio_type == "mp4":
            self.advanced_player.play_mp4(filename)

# 使用适配器的客户端
class AudioPlayer(MediaPlayer):
    def __init__(self):
        self.adapters: Dict[str, MediaAdapter] = {}
    
    def play(self, filename: str) -> None:
        audio_type = filename.split(".")[-1].lower()
        
        if audio_type == "mp3":
            print(f"Playing mp3 file: {filename}")
        elif audio_type in ["vlc", "mp4"]:
            if audio_type not in self.adapters:
                self.adapters[audio_type] = MediaAdapter(audio_type)
            self.adapters[audio_type].play(filename)
        else:
            print(f"Invalid media. {audio_type} format not supported")

# 使用
player = AudioPlayer()
player.play("song.mp3")
player.play("movie.mp4")
player.play("video.vlc")
```

### Pythonic 适配器（使用函数）

```python
from typing import Callable, Dict

class ModernPaymentGateway:
    """现代支付接口"""
    def process_payment(self, amount: float, currency: str) -> bool:
        print(f"Processing {amount} {currency}")
        return True

class LegacyPaymentGateway:
    """遗留支付接口"""
    def make_payment(self, amount_in_cents: int, currency_code: str) -> int:
        print(f"Making payment: {amount_in_cents} cents in {currency_code}")
        return 1  # 1 = success

# 函数式适配器
PaymentAdapter = Callable[[float, str], bool]

def create_legacy_adapter(legacy: LegacyPaymentGateway) -> PaymentAdapter:
    """创建遗留系统的适配器"""
    def adapter(amount: float, currency: str) -> bool:
        amount_in_cents = int(amount * 100)
        result = legacy.make_payment(amount_in_cents, currency)
        return result == 1
    return adapter

# 统一的支付处理
def process_payment(adapter: PaymentAdapter, amount: float, currency: str):
    success = adapter(amount, currency)
    print(f"Payment {'succeeded' if success else 'failed'}")

# 使用
legacy = LegacyPaymentGateway()
legacy_adapter = create_legacy_adapter(legacy)
process_payment(legacy_adapter, 100.50, "USD")
```

## 2. 桥接模式 (Bridge)

将抽象部分与实现部分分离，使它们可以独立变化。

```python
from abc import ABC, abstractmethod

# 实现接口
class DrawingAPI(ABC):
    @abstractmethod
    def draw_circle(self, x: float, y: float, radius: float) -> None:
        pass
    
    @abstractmethod
    def draw_rectangle(self, x: float, y: float, width: float, height: float) -> None:
        pass

# 具体实现
class SVGDrawingAPI(DrawingAPI):
    def draw_circle(self, x: float, y: float, radius: float) -> None:
        print(f'<circle cx="{x}" cy="{y}" r="{radius}" />')
    
    def draw_rectangle(self, x: float, y: float, width: float, height: float) -> None:
        print(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" />')

class CanvasDrawingAPI(DrawingAPI):
    def draw_circle(self, x: float, y: float, radius: float) -> None:
        print(f'Canvas: draw circle at ({x}, {y}) with radius {radius}')
    
    def draw_rectangle(self, x: float, y: float, width: float, height: float) -> None:
        print(f'Canvas: draw rect at ({x}, {y}) size {width}x{height}')

# 抽象
class Shape(ABC):
    def __init__(self, drawing_api: DrawingAPI):
        self.drawing_api = drawing_api
    
    @abstractmethod
    def draw(self) -> None:
        pass
    
    @abstractmethod
    def resize(self, factor: float) -> None:
        pass

# 扩充抽象
class CircleShape(Shape):
    def __init__(self, x: float, y: float, radius: float, drawing_api: DrawingAPI):
        super().__init__(drawing_api)
        self.x = x
        self.y = y
        self.radius = radius
    
    def draw(self) -> None:
        self.drawing_api.draw_circle(self.x, self.y, self.radius)
    
    def resize(self, factor: float) -> None:
        self.radius *= factor

class RectangleShape(Shape):
    def __init__(self, x: float, y: float, width: float, height: float, drawing_api: DrawingAPI):
        super().__init__(drawing_api)
        self.x = x
        self.y = y
        self.width = width
        self.height = height
    
    def draw(self) -> None:
        self.drawing_api.draw_rectangle(self.x, self.y, self.width, self.height)
    
    def resize(self, factor: float) -> None:
        self.width *= factor
        self.height *= factor

# 使用 - 形状和绘制方式可以独立变化
shapes = [
    CircleShape(1, 2, 3, SVGDrawingAPI()),
    CircleShape(5, 7, 11, CanvasDrawingAPI()),
    RectangleShape(0, 0, 100, 50, SVGDrawingAPI()),
]

for shape in shapes:
    shape.draw()
```

## 3. 组合模式 (Composite)

将对象组合成树形结构以表示"部分-整体"的层次结构。

```python
from abc import ABC, abstractmethod
from typing import List

class FileSystemComponent(ABC):
    """组件接口"""
    
    @property
    @abstractmethod
    def size(self) -> int:
        pass
    
    @abstractmethod
    def display(self, indent: int = 0) -> None:
        pass

class File(FileSystemComponent):
    """叶节点"""
    
    def __init__(self, name: str, size: int):
        self.name = name
        self._size = size
    
    @property
    def size(self) -> int:
        return self._size
    
    def display(self, indent: int = 0) -> None:
        print("  " * indent + f"📄 {self.name} ({self._size} bytes)")

class Directory(FileSystemComponent):
    """组合节点"""
    
    def __init__(self, name: str):
        self.name = name
        self._children: List[FileSystemComponent] = []
    
    def add(self, component: FileSystemComponent) -> 'Directory':
        self._children.append(component)
        return self
    
    def remove(self, component: FileSystemComponent) -> None:
        self._children.remove(component)
    
    @property
    def size(self) -> int:
        return sum(child.size for child in self._children)
    
    def display(self, indent: int = 0) -> None:
        print("  " * indent + f"📁 {self.name}/")
        for child in self._children:
            child.display(indent + 1)

# 使用 - 统一处理文件和目录
root = Directory("root")
root.add(File("readme.txt", 100))

src = Directory("src")
src.add(File("main.py", 500))
src.add(File("utils.py", 300))

root.add(src)
root.add(File("config.json", 200))

root.display()
print(f"Total size: {root.size} bytes")
```

### Pythonic 组合模式（使用 @dataclass）

```python
from dataclasses import dataclass, field
from typing import List, Union

@dataclass
class SimpleFile:
    name: str
    size: int

@dataclass
class SimpleDirectory:
    name: str
    children: List[Union['SimpleFile', 'SimpleDirectory']] = field(default_factory=list)
    
    @property
    def size(self) -> int:
        return sum(
            child.size if isinstance(child, SimpleFile) else child.size
            for child in self.children
        )
    
    def add(self, child):
        self.children.append(child)
        return self
```

## 4. 装饰器模式 (Decorator)

动态地给对象添加额外的职责。

```python
from abc import ABC, abstractmethod

class Coffee(ABC):
    @abstractmethod
    def cost(self) -> float:
        pass
    
    @abstractmethod
    def description(self) -> str:
        pass

class SimpleCoffee(Coffee):
    def cost(self) -> float:
        return 2.0
    
    def description(self) -> str:
        return "Simple coffee"

class CoffeeDecorator(Coffee, ABC):
    """装饰器基类"""
    def __init__(self, coffee: Coffee):
        self._coffee = coffee

class MilkDecorator(CoffeeDecorator):
    def cost(self) -> float:
        return self._coffee.cost() + 0.5
    
    def description(self) -> str:
        return self._coffee.description() + ", milk"

class VanillaDecorator(CoffeeDecorator):
    def cost(self) -> float:
        return self._coffee.cost() + 0.7
    
    def description(self) -> str:
        return self._coffee.description() + ", vanilla"

class WhipDecorator(CoffeeDecorator):
    def cost(self) -> float:
        return self._coffee.cost() + 0.4
    
    def description(self) -> str:
        return self._coffee.description() + ", whip"

# 使用 - 动态组合
coffee = SimpleCoffee()
coffee = MilkDecorator(coffee)
coffee = VanillaDecorator(coffee)
coffee = WhipDecorator(coffee)

print(f"{coffee.description()} = ${coffee.cost()}")
# Simple coffee, milk, vanilla, whip = $3.6
```

### Pythonic 装饰器（使用函数装饰器）

```python
from functools import wraps
from typing import Callable

# 使用函数装饰器实现类似功能
def with_milk(func: Callable) -> Callable:
    @wraps(func)
    def wrapper(*args, **kwargs):
        result = func(*args, **kwargs)
        result['cost'] += 0.5
        result['description'] += ", milk"
        return result
    return wrapper

def with_vanilla(func: Callable) -> Callable:
    @wraps(func)
    def wrapper(*args, **kwargs):
        result = func(*args, **kwargs)
        result['cost'] += 0.7
        result['description'] += ", vanilla"
        return result
    return wrapper

@with_vanilla
@with_milk
def make_coffee():
    return {'cost': 2.0, 'description': 'Simple coffee'}

coffee = make_coffee()
print(f"{coffee['description']} = ${coffee['cost']}")
```

## 5. 外观模式 (Facade)

为子系统中的一组接口提供一个统一的高层接口。

```python
from typing import List

# 复杂的子系统
class CPU:
    def freeze(self) -> None:
        print("CPU: freeze")
    
    def jump(self, position: int) -> None:
        print(f"CPU: jump to {position}")
    
    def execute(self) -> None:
        print("CPU: execute")

class Memory:
    def load(self, position: int, data: str) -> None:
        print(f"Memory: load '{data}' at {position}")

class HardDrive:
    def read(self, lba: int, size: int) -> str:
        data = f"data from sector {lba}"
        print(f"HardDrive: read {size} bytes from LBA {lba}")
        return data

# 外观
class ComputerFacade:
    def __init__(self):
        self.cpu = CPU()
        self.memory = Memory()
        self.hard_drive = HardDrive()
    
    def start(self) -> None:
        """简化的启动流程"""
        print("=== Starting Computer ===")
        self.cpu.freeze()
        boot_data = self.hard_drive.read(0, 1024)
        self.memory.load(0, boot_data)
        self.cpu.jump(0)
        self.cpu.execute()
        print("=== Computer Ready ===")
    
    def shutdown(self) -> None:
        """简化的关机流程"""
        print("=== Shutting Down ===")
        print("Saving state...")
        print("Stopping processes...")
        print("=== Computer Off ===")

# 使用
computer = ComputerFacade()
computer.start()
computer.shutdown()
```

## 6. 享元模式 (Flyweight)

运用共享技术有效地支持大量细粒度的对象。

```python
from typing import Dict
from dataclasses import dataclass

@dataclass(frozen=True)
class TreeType:
    """内在状态（共享）"""
    name: str
    color: str
    texture: str

class TreeTypeFactory:
    """享元工厂"""
    _types: Dict[str, TreeType] = {}
    
    @classmethod
    def get_tree_type(cls, name: str, color: str, texture: str) -> TreeType:
        key = f"{name}_{color}_{texture}"
        if key not in cls._types:
            print(f"Creating new TreeType: {key}")
            cls._types[key] = TreeType(name, color, texture)
        else:
            print(f"Reusing TreeType: {key}")
        return cls._types[key]
    
    @classmethod
    def get_count(cls) -> int:
        return len(cls._types)

class Tree:
    """包含内在和外在状态"""
    
    def __init__(self, x: float, y: float, tree_type: TreeType):
        self.x = x  # 外在状态
        self.y = y  # 外在状态
        self.tree_type = tree_type  # 内在状态（共享）
    
    def draw(self) -> None:
        print(f"Drawing {self.tree_type.name} at ({self.x}, {self.y}) "
              f"with color {self.tree_type.color}")

class Forest:
    """客户端"""
    
    def __init__(self):
        self.trees: List[Tree] = []
    
    def plant_tree(self, x: float, y: float, name: str, color: str, texture: str):
        tree_type = TreeTypeFactory.get_tree_type(name, color, texture)
        tree = Tree(x, y, tree_type)
        self.trees.append(tree)
    
    def draw(self):
        for tree in self.trees:
            tree.draw()

# 使用 - 大量树木但只有少数几种类型
forest = Forest()
tree_types = [
    ("Oak", "Green", "Rough"),
    ("Pine", "Dark Green", "Smooth"),
    ("Birch", "White", "Smooth"),
]

import random
for i in range(100):
    name, color, texture = random.choice(tree_types)
    forest.plant_tree(
        random.randint(0, 100),
        random.randint(0, 100),
        name, color, texture
    )

print(f"\nTotal trees: 100")
print(f"Tree types created: {TreeTypeFactory.get_count()}")
```

## 7. 代理模式 (Proxy)

为其他对象提供一种代理以控制对这个对象的访问。

```python
from abc import ABC, abstractmethod
import time
from typing import Optional

class Image(ABC):
    @abstractmethod
    def display(self) -> None:
        pass
    
    @abstractmethod
    def get_filename(self) -> str:
        pass

class RealImage(Image):
    """真实主题"""
    
    def __init__(self, filename: str):
        self._filename = filename
        self._load_from_disk()
    
    def _load_from_disk(self) -> None:
        print(f"Loading {self._filename}...")
        time.sleep(1)  # 模拟加载时间
    
    def display(self) -> None:
        print(f"Displaying {self._filename}")
    
    def get_filename(self) -> str:
        return self._filename

class ProxyImage(Image):
    """代理 - 延迟加载"""
    
    def __init__(self, filename: str):
        self._filename = filename
        self._real_image: Optional[RealImage] = None
    
    def display(self) -> None:
        if self._real_image is None:
            self._real_image = RealImage(self._filename)
        self._real_image.display()
    
    def get_filename(self) -> str:
        return self._filename

# 使用 - 延迟加载
images = [ProxyImage(f"photo{i}.jpg") for i in range(5)]
print("Images created (not loaded yet)")

images[0].display()  # 第一次才真正加载
images[0].display()  # 已加载，直接显示
```

### 更多代理类型

```python
# 保护代理（访问控制）
class ProtectionProxy:
    def __init__(self, real_subject, user_role: str):
        self._real = real_subject
        self._role = user_role
    
    def delete(self):
        if self._role != "admin":
            raise PermissionError("Only admin can delete")
        return self._real.delete()

# 缓存代理
class CacheProxy:
    def __init__(self, real_subject):
        self._real = real_subject
        self._cache = {}
    
    def compute(self, x: int):
        if x not in self._cache:
            self._cache[x] = self._real.compute(x)
        return self._cache[x]

# 智能引用（引用计数）
class SmartProxy:
    _ref_count = {}
    
    def __init__(self, real_subject):
        self._real = real_subject
        self._class = type(real_subject)
        self._ref_count[self._class] = self._ref_count.get(self._class, 0) + 1
    
    def __del__(self):
        self._ref_count[self._class] -= 1
        if self._ref_count[self._class] == 0:
            print(f"Last reference to {self._class.__name__} removed")
```

## 结构型模式总结

| 模式 | 意图 | 典型使用场景 |
|------|------|-------------|
| 适配器 | 接口转换 | 集成遗留系统、第三方库 |
| 桥接 | 抽象与实现分离 | 跨平台UI、多种渲染方式 |
| 组合 | 部分-整体层次 | 文件系统、UI组件树 |
| 装饰器 | 动态添加职责 | I/O流、功能扩展 |
| 外观 | 简化接口 | 复杂库/SDK的封装 |
| 享元 | 共享对象 | 游戏对象、文本编辑器 |
| 代理 | 控制访问 | 延迟加载、访问控制、缓存 |

---

**下一课**: 行为型设计模式 →
