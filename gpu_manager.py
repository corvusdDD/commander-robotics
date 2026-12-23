
import torch


class GPUManager:

    def __init__(self):
        self.available = torch.cuda.is_available()

    def get_gpu_info(self):

        if not self.available:
            return {
                "available": False,
                "message": "CUDA GPU not detected"
            }

        gpu = torch.cuda.get_device_properties(0)

        total_memory = gpu.total_memory / (1024 ** 3)
        free_memory, _ = torch.cuda.mem_get_info(0)

        return {
            "available": True,
            "name": gpu.name,
            "total_memory_gb": round(total_memory, 2),
            "free_memory_gb": round(
                free_memory / (1024 ** 3), 2
            ),
            "device": "cuda:0"
        }

    def test_compute(self):

        if not self.available:
            return "GPU unavailable"

        a = torch.randn(
            2000, 2000, device="cuda"
        )

        b = torch.randn(
            2000, 2000, device="cuda"
        )

        result = torch.matmul(a, b)

        torch.cuda.synchronize()

        return {
            "device": str(result.device),
            "shape": list(result.shape),
            "status": "SUCCESS"
        }


if __name__ == "__main__":

    manager = GPUManager()

    print("===== COMMANDER GPU MANAGER =====")

    print("\nGPU INFORMATION:")
    print(manager.get_gpu_info())

    print("\nCOMPUTE TEST:")
    print(manager.test_compute())

    print("\n===== TEST COMPLETED =====")
