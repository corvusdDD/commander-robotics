import pytest
from PIL import Image

from inspection.config import Config
from inspection.dataset import scan_split, summarize_dataset


def create_image(path, color="red"):
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (32, 32), color=color)
    image.save(path)


@pytest.fixture
def dataset_config(tmp_path):
    return Config(
        project_root=tmp_path,
        data_root=tmp_path / "data",
        artifact_root=tmp_path / "artifacts",
    )


def create_split_dirs(config, split):
    for class_name in config.classes:
        (config.data_root / split / class_name).mkdir(
            parents=True,
            exist_ok=True,
        )


def test_scan_split_returns_correct_labels(dataset_config):
    create_image(
        dataset_config.data_root / "train" / "OK" / "ok.png"
    )
    create_image(
        dataset_config.data_root / "train" / "DEFECT" / "defect.jpg"
    )

    samples = scan_split("train", config=dataset_config)

    assert len(samples) == 2

    labels = {path.name: label for path, label in samples}

    assert labels["ok.png"] == 0
    assert labels["defect.jpg"] == 1


def test_scan_split_supports_image_extensions(dataset_config):
    create_split_dirs(dataset_config, "train")

    extensions = [".jpg", ".jpeg", ".png", ".bmp", ".webp"]

    for index, extension in enumerate(extensions):
        create_image(
            dataset_config.data_root
            / "train"
            / "OK"
            / f"image_{index}{extension}"
        )

    samples = scan_split("train", config=dataset_config)

    assert len(samples) == len(extensions)


def test_scan_split_ignores_non_image_files(dataset_config):
    create_split_dirs(dataset_config, "train")

    class_dir = dataset_config.data_root / "train" / "OK"

    (class_dir / "notes.txt").write_text(
        "not an image",
        encoding="utf-8",
    )

    create_image(class_dir / "valid.png")

    samples = scan_split("train", config=dataset_config)

    assert len(samples) == 1
    assert samples[0][0].name == "valid.png"


def test_scan_split_skips_invalid_images(dataset_config, capsys):
    create_split_dirs(dataset_config, "train")

    class_dir = dataset_config.data_root / "train" / "OK"

    (class_dir / "broken.png").write_bytes(b"not a real image")

    create_image(class_dir / "valid.png")

    samples = scan_split("train", config=dataset_config)

    assert len(samples) == 1
    assert samples[0][0].name == "valid.png"
    assert "跳过无效图片" in capsys.readouterr().out


def test_scan_split_rejects_invalid_split(dataset_config):
    with pytest.raises(ValueError, match="split"):
        scan_split("test", config=dataset_config)


def test_scan_split_rejects_missing_split_directory(dataset_config):
    with pytest.raises(FileNotFoundError, match="找不到数据目录"):
        scan_split("train", config=dataset_config)


def test_scan_split_rejects_missing_class_directory(dataset_config):
    (dataset_config.data_root / "train").mkdir(parents=True)

    with pytest.raises(FileNotFoundError, match="找不到类别目录"):
        scan_split("train", config=dataset_config)


def test_summarize_dataset_reports_counts(dataset_config, capsys):
    create_split_dirs(dataset_config, "train")
    create_split_dirs(dataset_config, "val")

    create_image(
        dataset_config.data_root / "train" / "OK" / "ok.png"
    )
    create_image(
        dataset_config.data_root / "train" / "DEFECT" / "defect.png"
    )
    create_image(
        dataset_config.data_root / "val" / "OK" / "val_ok.png"
    )

    summarize_dataset(config=dataset_config)

    output = capsys.readouterr().out

    assert "TRAIN 数据集" in output
    assert "VAL 数据集" in output
    assert "OK: 1 张" in output
    assert "DEFECT: 1 张" in output
    assert "总计: 2 张" in output
    assert "总计: 1 张" in output


def test_scan_split_uses_custom_class_order(tmp_path):
    config = Config(
        project_root=tmp_path,
        data_root=tmp_path / "data",
        classes=("DEFECT", "OK"),
    )

    create_image(
        config.data_root / "train" / "DEFECT" / "defect.png"
    )
    create_image(
        config.data_root / "train" / "OK" / "ok.png"
    )

    samples = scan_split("train", config=config)

    labels = {path.name: label for path, label in samples}

    assert labels["defect.png"] == 0
    assert labels["ok.png"] == 1
