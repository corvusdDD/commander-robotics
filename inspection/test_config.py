import pytest

from inspection.config import Config


def test_default_config():
    config = Config()

    assert config.classes == ("OK", "DEFECT")
    assert config.image_size == 224
    assert config.batch_size == 16
    assert config.epochs == 10
    assert config.learning_rate == 0.001

    assert config.project_root.is_absolute()
    assert config.data_root == config.project_root / "data"
    assert config.artifact_root == config.project_root / "artifacts"


def test_save_and_load_config(tmp_path):
    project_root = tmp_path / "project"

    config = Config(
        project_root=project_root,
        data_root="custom_data",
        artifact_root="custom_artifacts",
        classes=("NORMAL", "DEFECT"),
        image_size=256,
        batch_size=8,
        epochs=20,
        learning_rate=0.0005,
    )

    config_file = tmp_path / "test_config.yaml"
    config.save(config_file)

    loaded = Config.load(config_file)

    assert loaded.project_root == project_root.resolve()
    assert loaded.data_root == (project_root / "custom_data").resolve()
    assert loaded.artifact_root == (
        project_root / "custom_artifacts"
    ).resolve()

    assert loaded.classes == ("NORMAL", "DEFECT")
    assert loaded.image_size == 256
    assert loaded.batch_size == 8
    assert loaded.epochs == 20
    assert loaded.learning_rate == 0.0005


def test_load_missing_file_returns_default_config(tmp_path):
    config_file = tmp_path / "missing.yaml"

    config = Config.load(config_file)

    assert config.classes == ("OK", "DEFECT")
    assert config.image_size == 224


def test_load_empty_yaml_returns_default_config(tmp_path):
    config_file = tmp_path / "empty.yaml"
    config_file.write_text("", encoding="utf-8")

    config = Config.load(config_file)

    assert config.classes == ("OK", "DEFECT")


def test_load_non_dictionary_yaml_raises_error(tmp_path):
    config_file = tmp_path / "invalid.yaml"
    config_file.write_text("- item1\n- item2\n", encoding="utf-8")

    with pytest.raises(ValueError, match="YAML 字典结构"):
        Config.load(config_file)


def test_invalid_image_size_raises_error():
    with pytest.raises(ValueError, match="image_size"):
        Config(image_size=0)


def test_invalid_batch_size_raises_error():
    with pytest.raises(ValueError, match="batch_size"):
        Config(batch_size=-1)


def test_invalid_epochs_raises_error():
    with pytest.raises(ValueError, match="epochs"):
        Config(epochs=0)


def test_invalid_learning_rate_raises_error():
    with pytest.raises(ValueError, match="learning_rate"):
        Config(learning_rate=0)


def test_non_finite_learning_rate_raises_error():
    with pytest.raises(ValueError, match="learning_rate"):
        Config(learning_rate=float("inf"))


def test_duplicate_classes_raise_error():
    with pytest.raises(ValueError, match="重复类别"):
        Config(classes=("OK", "OK"))


def test_empty_classes_raise_error():
    with pytest.raises(ValueError, match="不能为空"):
        Config(classes=())


def test_empty_class_name_raises_error():
    with pytest.raises(ValueError, match="非空字符串"):
        Config(classes=("OK", " "))


def test_boolean_numeric_value_is_rejected():
    with pytest.raises(ValueError, match="image_size"):
        Config(image_size=True)
