# Moonshot AI (Kimi) Configuration
# 推荐使用环境变量注入 Key，避免明文写入代码仓库
import os
from dotenv import load_dotenv

load_dotenv()

# ================= 预设配置 (Presets) =================

# 1. Moonshot (Kimi) - Default
MOONSHOT_CONFIG = {
    "api_key": os.getenv("MOONSHOT_API_KEY", "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"),
    "base_url": "https://api.moonshot.cn/v1",
    "fast_model": "moonshot-v1-32k",
    "score_model": "kimi-k2-thinking",
    "vision_model": "moonshot-v1-32k-vision-preview",
}

# 2. Gemini (Google GenAI via OpenAI Compatible Endpoint)
# 需要申请 Google AI Studio Key
GEMINI_CONFIG = {
    "api_key": os.getenv("GEMINI_API_KEY", "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"),
    "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
    "fast_model": "gemini-1.5-flash",
    "score_model": "gemini-1.5-pro", 
    "vision_model": "gemini-1.5-pro",
}

# 3. GPT-5 Codex High (Custom/Proxy)
# 假设这是一个自定义模型或特定渠道模型
GPT5_CONFIG = {
    "api_key": os.getenv("GPT5_API_KEY", "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"),
    "base_url": os.getenv("GPT5_BASE_URL", "https://api.openai.com/v1"),
    "fast_model": "gpt-5-codex-high",
    "score_model": "gpt-5-codex-high",
    "vision_model": "gpt-5-codex-high",
}

# ================= 当前激活配置 (Active Selection) =================

# 修改此处切换模型: 'moonshot', 'gemini', 'gpt5'
ACTIVE_PRESET = os.getenv("REVIEW_PROVIDER", "moonshot")

if ACTIVE_PRESET == "gemini":
    CFG = GEMINI_CONFIG
elif ACTIVE_PRESET == "gpt5":
    CFG = GPT5_CONFIG
else:
    CFG = MOONSHOT_CONFIG

# ================= 导出变量 (Exported Variables) =================

API_KEY = CFG["api_key"]
BASE_URL = CFG["base_url"]

# 模型配置
# FAST_MODEL：用于预处理摘要与路由，追求速度/稳定；SCORE_MODEL：用于最终评分
FAST_MODEL = CFG["fast_model"]
SCORE_MODEL = CFG["score_model"]
MODEL_NAME = SCORE_MODEL                       # 兼容旧代码的默认引用
VISION_MODEL = CFG["vision_model"]             # 图片识别

# 评分标准文件路径
CRITERIA_FILE = r"D:\project\科艺成绩汇总\评分标准_2025.xlsx"

# 待评审的根目录
TARGET_DIR = r"D:\project\科艺成绩汇总\佐证材料"

TEMPERATURE = 0.15 # 降低随机性，提高指令遵循
MAX_TOKENS = 20000  # 评分阶段生成上限，满足 reasoning_content+content 的完整输出需求

# 优化配置
ENABLE_VISION = True # 开启视觉模型以分析图片内容（奖状、活动照等）
LIMIT_FILES = None
