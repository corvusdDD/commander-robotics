from pathlib import Path
from dataclasses import dataclass, asdict, field
import math
import yaml


@dataclass
class Config:
    """Commander Robotics Inspection 模块配置。"""

    project_root: Path = field(
        default_factory=lambda: Path(__file__).resolve().parent
    )
    data_root: Path = None
    artifact_root: Path = None

    classes: tuple = ("OK", "DEFECT")

    image_size: int = 224
    batch_size: int = 16
    epochs: int = 10
    learning_rate: float = 0.001

    def __post_init__(self):
        # 统一处理项目路径
        self.project_root = Path(
            self.project_root
        ).expanduser().resolve()

        # 相对路径以 project_root 为基准
        self.data_root = self._resolve_path(
            self.data_root,
            self.project_root / "data"
        )

        self.artifact_root = self._resolve_path(
            self.artifact_root,
            self.project_root / "artifacts"
        )

        # 统一类别格式
        self.classes = tuple(self.classes)

        self.validate()

    def _resolve_path(self, value, default):
        if value is None:
            return Path(default).resolve()

        path = Path(value).expanduser()

        if not path.is_absolute():
            path = self.project_root / path

        return path.resolve()

    def validate(self):
        """验证配置参数。"""

        if not self.classes:
            raise ValueError("classes 不能为空")

        if not all(
            isinstance(name, str) and name.strip()
            for name in self.classes
        ):
            raise ValueError("classes 必须由非空字符串组成")

        if len(set(self.classes)) != len(self.classes):
            raise ValueError("classes 不能包含重复类别")

        for name, value in (
            ("image_size", self.image_size),
            ("batch_size", self.batch_size),
            ("epochs", self.epochs),
        ):
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"{name} 必须是整数")

            if value <= 0:
                raise ValueError(f"{name} 必须大于 0")

        if (
            isinstance(self.learning_rate, bool)
            or not isinstance(self.learning_rate, (int, float))
            or not math.isfinite(self.learning_rate)
            or self.learning_rate <= 0
        ):
            raise ValueError("learning_rate 必须是有限的正数")

        self.learning_rate = float(self.learning_rate)

    def save(self, path=None):
        """保存配置到 YAML 文件。"""

        if path is None:
            path = self.project_root / "config.yaml"

        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        data = asdict(self)

        data["project_root"] = str(self.project_root)
        data["data_root"] = str(self.data_root)
        data["artifact_root"] = str(self.artifact_root)
        data["classes"] = list(self.classes)

        with open(path, "w", encoding="utf-8") as file:
            yaml.safe_dump(
                data,
                file,
                allow_unicode=True,
                sort_keys=True
            )

    @classmethod
    def load(cls, path=None):
        """从 YAML 文件读取配置。"""

        if path is None:
            path = Path(__file__).resolve().parent / "config.yaml"

        path = Path(path)

        if not path.exists():
            return cls()

        with open(path, "r", encoding="utf-8") as file:
            data = yaml.safe_load(file)

        if data is None:
            data = {}

        if not isinstance(data, dict):
            raise ValueError("配置文件必须是 YAML 字典结构")

        allowed = {
            "project_root",
            "data_root",
            "artifact_root",
            "classes",
            "image_size",
            "batch_size",
            "epochs",
            "learning_rate",
        }

        data = {
            key: value
            for key, value in data.items()
            if key in allowed
        }

        return cls(**data)
