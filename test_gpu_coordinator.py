import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
V35_DIR = str(ROOT / "v35")

if V35_DIR not in sys.path:
    sys.path.insert(0, V35_DIR)

from coordinator import TaskCoordinator


class FakeGPUManager:
    def __init__(self):
        self.call_count = 0

    def get_gpu_info(self):
        self.call_count += 1
        return {
            "available": True,
            "name": "Mock GPU",
            "total_memory_gb": 12.0,
            "free_memory_gb": 10.0,
            "device": "cuda:0"
        }


class FailingGPUManager:
    def get_gpu_info(self):
        raise RuntimeError("Mock GPU failure")


def test_gpu_info_without_manager():
    commander = TaskCoordinator(
        agents={},
        gpu_manager=None
    )

    result = commander.get_gpu_info()

    assert result["connected"] is False
    assert result["message"] == "GPU Manager not connected"


def test_gpu_info_with_manager():
    fake_gpu = FakeGPUManager()

    commander = TaskCoordinator(
        agents={},
        gpu_manager=fake_gpu
    )

    result = commander.get_gpu_info()

    assert result["connected"] is True
    assert result["available"] is True
    assert result["name"] == "Mock GPU"
    assert result["device"] == "cuda:0"
    assert fake_gpu.call_count == 1


def test_gpu_info_when_manager_fails():
    commander = TaskCoordinator(
        agents={},
        gpu_manager=FailingGPUManager()
    )

    result = commander.get_gpu_info()

    assert result["connected"] is False
    assert result["error"] == "Mock GPU failure"
