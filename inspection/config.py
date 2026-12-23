
from pathlib import Path
from dataclasses import dataclass, asdict
import yaml


@dataclass
class Config:
    # 项目路径
    project_root: Path = Path(__file__).resolve().parent
    data_root: Path = Path(__file__).resolve().parent / "data"
    artifact_root: Path = Path(__file__).resolve().parent / "artifacts"

    # 图片类别
    classes: tuple = ("OK", "DEFECT")

    # 图片参数
    image_size: int = 224

    # 模型训练参数
    batch_size: int = 16
    epochs: int = 10
    learning_rate: float = 0.001

    # 保存配置
    def save(self, path=None):
        if path is None:
            path = self.project_root / "config.yaml"

        data = asdict(self)

        # Path 和 tuple 转换为 YAML 可保存的格式
        data["project_root"] = str(data["project_root"])
        data["data_root"] = str(data["data_root"])
        data["artifact_root"] = str(data["artifact_root"])
        data["classes"] = list(data["classes"])

        with open(path, "w", encoding="utf-8") as f:
            yaml.safe_dump(data, f, allow_unicode=True)

    # 读取配置
    @classmethod
    def load(cls, path=None):
        if path is None:
            path = Path(__file__).resolve().parent / "config.yaml"

        if not Path(path).exists():
            return cls()

        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

        allowed = {
            "image_size",
            "batch_size",
            "epochs",
            "learning_rate",
            "classes",
        }

        data = {k: v for k, v in data.items() if k in allowed}

        if "classes" in data:
            data["classes"] = tuple(data["classes"])

        return cls(**data)
