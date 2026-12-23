
from dataset import scan_split, summarize_dataset

print("开始检查 Commander Robotics 图片数据集...")

train_samples = scan_split("train")
val_samples = scan_split("val")

print("\n训练集图片数量:", len(train_samples))
print("验证集图片数量:", len(val_samples))

summarize_dataset()

print("\nDATASET TEST PASSED")
