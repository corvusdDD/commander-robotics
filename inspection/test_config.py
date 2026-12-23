
from config import Config

config = Config()

print("项目路径:", config.project_root)
print("数据路径:", config.data_root)
print("类别:", config.classes)
print("图片尺寸:", config.image_size)

config.save()

print("配置文件保存成功！")

loaded = Config.load()

print("配置读取成功！")
print("训练轮数:", loaded.epochs)
