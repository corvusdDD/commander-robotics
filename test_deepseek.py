
import os
from dotenv import load_dotenv
from openai import OpenAI

# 读取项目根目录中的 .env
load_dotenv()

api_key = os.getenv("DEEPSEEK_API_KEY")
base_url = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

if not api_key:
    raise ValueError("没有读取到 DEEPSEEK_API_KEY，请检查 .env 文件")

client = OpenAI(
    api_key=api_key,
    base_url=base_url
)

response = client.chat.completions.create(
    model=model,
    messages=[
        {
            "role": "system",
            "content": "你是 Commander Robotics 的 AI 核心助手。请用中文回答。"
        },
        {
            "role": "user",
            "content": "请用三句话介绍 Commander Robotics。"
        }
    ]
)

print("\n===== AI 回复 =====\n")
print(response.choices[0].message.content)
