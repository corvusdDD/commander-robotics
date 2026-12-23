
from pathlib import Path
from PIL import Image

from config import Config


IMAGE_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".bmp",
    ".webp",
}


def scan_split(split="train"):
    """
    扫描 train 或 val 文件夹。

    返回格式：
    [
        (图片路径, 类别编号),
        ...
    ]

    类别编号：
    OK = 0
    DEFECT = 1
    """

    config = Config()
    split_dir = config.data_root / split

    if not split_dir.exists():
        raise FileNotFoundError(
            f"找不到数据目录：{split_dir}"
        )

    samples = []

    for label_index, class_name in enumerate(config.classes):
        class_dir = split_dir / class_name

        if not class_dir.exists():
            raise FileNotFoundError(
                f"找不到类别目录：{class_dir}"
            )

        for path in sorted(class_dir.iterdir()):
            if not path.is_file():
                continue

            if path.suffix.lower() not in IMAGE_EXTENSIONS:
                continue

            # 验证图片是否能够正常打开
            try:
                with Image.open(path) as image:
                    image.verify()
            except Exception:
                print(f"跳过无效图片：{path.name}")
                continue

            samples.append((path, label_index))

    return samples


def summarize_dataset():
    """
    统计训练集和验证集中的图片数量。
    """

    config = Config()

    for split in ("train", "val"):
        samples = scan_split(split)

        print(f"\n{split.upper()} 数据集")

        for label_index, class_name in enumerate(config.classes):
            count = sum(
                1 for _, label in samples
                if label == label_index
            )

            print(f"{class_name}: {count} 张")

        print(f"总计: {len(samples)} 张")


if __name__ == "__main__":
    summarize_dataset()
