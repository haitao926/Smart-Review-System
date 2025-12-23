import json
import os
import config
import logging
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import pathlib

# Setup logging
# Use AppData if available (passed via env or hardcoded logic similar to app.py)
# Since this module is imported by app.py, we can rely on app.py setting up dirs, 
# but for safety, we re-calculate the writable path.
DATA_DIR = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'SmartReviewSystem')
LOG_DIR = os.path.join(DATA_DIR, "logs")
TASK_CONFIG_FILE = os.path.join(DATA_DIR, "task_config.json")

if not os.path.exists(LOG_DIR):
    os.makedirs(LOG_DIR)

logging.basicConfig(
    filename=os.path.join(LOG_DIR, f"review_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"),
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    encoding='utf-8',
    force=True
)

class SmartAssessor:
    """
    两阶段评审（优化版）：
    1) 全局路由：基于“文件名 + 文本摘要”一次性进行批量匹配，不调用 Vision。
    2) 重点评分：仅对匹配到的文件进行全文阅读评分。
    """

    MAX_FILES_PER_ITEM = 8  # 可调：评分阶段最多带入的文件数
    SNIPPET_CHARS = None  # None 表示全文发送；如需截断可设定数值

    def __init__(self, client, callback=None):
        self.client = client
        self.callback = callback
        
        # Look in writable user data dir first (set up by app.py)
        # Use env var if available, else derive from user home
        data_dir = os.environ.get('LOCALAPPDATA', os.path.expanduser('~'))
        struct_path = os.path.join(data_dir, 'SmartReviewSystem', "criteria_structure.json")
        
        # Fallback to local if not found (dev mode)
        if not os.path.exists(struct_path):
             struct_path = os.path.join(os.path.dirname(__file__), "criteria_structure.json")

        if os.path.exists(struct_path):
            with open(struct_path, "r", encoding="utf-8") as f:
                self.criteria_list = json.load(f)
        else:
            print(f"Error: Criteria structure not found at {struct_path}")
            self.criteria_list = []
            
        # 任务配置 & 用户提示词
        self.task_info = self._load_task_config()
        self.user_prompt = self.task_info.get("user_prompt") or self._load_user_prompt()

    def _get_criteria_summary(self):
        """生成精简细则列表"""
        return "\n".join([f"ID {item['id']}: {item['name']}" for item in self.criteria_list])

    def _call_model(self, messages, vision=False, expect_json=False, model_override=None, max_tokens_override=None):
        # 强制开关：如果配置禁用了 Vision，则永远只用文本模型
        if not config.ENABLE_VISION:
            vision = False

        # 模型选择：允许覆盖
        if model_override:
            model = model_override
        else:
            model = config.VISION_MODEL if vision else config.MODEL_NAME

        kwargs = {
            "model": model,
            "messages": messages,
            "temperature": config.TEMPERATURE,
            "max_tokens": max_tokens_override or config.MAX_TOKENS,
        }
        if expect_json:
            kwargs["response_format"] = {"type": "json_object"}

        # Log Input
        logging.info(f"--- Calling Model: {model} ---")
        try:
            log_messages = []
            for m in messages:
                content = m.get('content')
                if isinstance(content, list):
                    simplified_content = []
                    for part in content:
                        if part.get('type') == 'text':
                            simplified_content.append(part.get('text'))
                        elif part.get('type') == 'image_url':
                            simplified_content.append("[IMAGE_DATA_SKIPPED]")
                    log_messages.append({'role': m['role'], 'content': simplified_content})
                else:
                    log_messages.append(m)
            logging.info(f"Messages: {json.dumps(log_messages, ensure_ascii=False)}")
        except Exception as e:
            logging.error(f"Failed to log input messages: {e}")

        resp = self.client.chat.completions.create(**kwargs)
        msg = resp.choices[0].message
        reasoning = getattr(msg, "reasoning_content", None)

        # Log Output
        logging.info(f"Response: {msg.content}")
        if reasoning:
            logging.info(f"Reasoning: {reasoning}")
        logging.info("--------------------------------------------------\n")

        return msg.content, reasoning

    def _load_user_prompt(self):
        data_dir = os.environ.get('LOCALAPPDATA', os.path.expanduser('~'))
        prompt_path = pathlib.Path(data_dir) / 'SmartReviewSystem' / 'user_prompt.txt'
        if prompt_path.exists():
            try:
                return prompt_path.read_text(encoding='utf-8')
            except Exception:
                return ""
        return ""

    def _load_task_config(self):
        if os.path.exists(TASK_CONFIG_FILE):
            try:
                with open(TASK_CONFIG_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        return {}

    def phase1_map_files_to_criteria(self, file_data_list):
        """
        第一阶段：不再靠关键词路由，所有材料全文参与评审，由模型结合细则判断。
        为控制 token，第二阶段仍按 MAX_FILES_PER_ITEM 截断。
        """
        criteria_map = {item["id"]: [] for item in self.criteria_list}
        for f in file_data_list:
            for cid in criteria_map.keys():
                criteria_map[cid].append(dict(f))
        return criteria_map

    def _build_score_messages(self, item, related_files):
        """
        评分阶段消息：
        - 文本文件：放入全文。
        - 图片文件：依据 ENABLE_VISION 配置，决定是发图还是只发文件名。
        """
        parts = []
        text_blocks = []

        # 限制文件数量，优先取前若干佐证，避免 Token 溢出
        for rf in related_files[: self.MAX_FILES_PER_ITEM]:
            fname = os.path.basename(rf["path"])

            if rf.get("type") == "image":
                # 仅作为存在性说明
                text_blocks.append(f"--- 佐证图片：{fname} (已确认存在) ---")
                continue

            content = rf.get("content", "")
            if content:
                if self.SNIPPET_CHARS:
                    # 头尾拼接，兼顾覆盖面
                    snippet = content[: self.SNIPPET_CHARS // 2]
                    if len(content) > self.SNIPPET_CHARS:
                        snippet += "\n...[中间省略]...\n" + content[- self.SNIPPET_CHARS // 2 :]
                else:
                    # 全文发送
                    snippet = content
            else:
                snippet = "未能读取正文。"

            text_blocks.append(
                f"--- 文件名：{fname} ---\n"
                f"正文：\n{snippet}"
            )

        detail_text = (
            f"评分细则：{item['id']} {item['name']}\n"
            f"评分标准描述：\n{item.get('criteria_desc','')}\n"
            f"满分：{item.get('score_max',0)} 分\n"
            "任务：请仔细阅读上述佐证材料（含文本和图片），判断是否符合评分标准，并评估材料的充分性与质量。\n"
            "1) **视觉分析**：对于图片材料（奖状、活动照片、作品实物图等），请分析其内容细节（如：作品复杂度、活动参与人数、奖项级别），而不仅仅是确认文件存在。\n"
            "2) **评分阶梯**：\n"
            "   - **满分**：材料详实，逻辑闭环，完全符合标准且有亮点（如数据量化、案例生动、图片清晰展示细节）。\n"
            "   - **中间分**：基本符合要求，但缺乏深度或佐证单一（如只有计划无记录，或有照片无说明）。请根据完成度在 1~{item.get('score_max',0)-1} 分之间打分。\n"
            "   - **0分**：材料缺失、完全不相关或明显造假。\n"
            "3) **证据锚点**：在 evidence 中必须引用具体依据（例如：“见《活动记录》第3页关于xxx的描述”或“图片IMG_01显示学生正在进行焊接操作”）。\n"
            "4) 状态含义：ok=得分率≥80%；warning=得分率<80%或存疑；missing=0分。\n"
            "严格输出 JSON：{\"status\":\"ok|warning|missing\",\"score\":数字,\"evidence\":\"...\"}"
        )
        if self.user_prompt:
            detail_text += f"\n[用户补充提示]\n{self.user_prompt}\n"
        if self.task_info:
            parts_info = []
            if self.task_info.get("task_name"):
                parts_info.append(f"任务名称：{self.task_info.get('task_name')}")
            if self.task_info.get("task_intro"):
                parts_info.append(f"任务介绍：{self.task_info.get('task_intro')}")
            if self.task_info.get("requirements"):
                parts_info.append(f"评审要求：{self.task_info.get('requirements')}")
            if self.task_info.get("sample_note"):
                parts_info.append(f"示例说明：{self.task_info.get('sample_note')}")
            if parts_info:
                detail_text += "\n[任务信息]\n" + "\n".join(parts_info)

        if text_blocks:
            parts.insert(0, {"type": "text", "text": "\n\n".join(text_blocks)})
        parts.insert(0, {"type": "text", "text": detail_text})

        # 组装消息
        # 如果 parts 里只有 text 类型，就合并成纯文本消息，节省开销
        if all(p.get("type") == "text" for p in parts):
            user_content = "\n\n".join([p["text"] for p in parts])
        else:
            user_content = parts

        messages = [
            {"role": "system", "content": "你是一位教育评审专家，请依据材料和细则给出严谨评分，仅返回要求的 JSON。"},
            {"role": "user", "content": user_content},
        ]
        
        # 只要还有 image_url 且启用视觉，就设为 vision 模式
        has_image_payload = any(p.get("type") == "image_url" for p in parts)
        return messages, has_image_payload

    def _process_single_item_score(self, item, related_files):
        """Helper for Phase 2 parallel execution"""
        result_item = dict(item) 

        # 无文件时直接缺失
        if not related_files:
            result_item["status"] = "missing"
            result_item["evidence"] = "未在提供的材料中检索到相关内容。"
            result_item["score_actual"] = 0
            result_item["files"] = []
            result_item["reasoning"] = ""
            return result_item

        try:
            messages, has_image = self._build_score_messages(item, related_files)
            content, reasoning = self._call_model(
                messages,
                vision=has_image,
                expect_json=True,
                model_override=getattr(config, "SCORE_MODEL", config.MODEL_NAME),
                max_tokens_override=config.MAX_TOKENS
            )
            try:
                eval_res = json.loads(content)
            except Exception:
                eval_res = {}

            result_item["status"] = eval_res.get("status", "warning")
            result_item["score_actual"] = eval_res.get("score", 0)
            result_item["evidence"] = eval_res.get("evidence", "")
            result_item["files"] = [rf["path"] for rf in related_files[: self.MAX_FILES_PER_ITEM]]
            result_item["reasoning"] = reasoning or ""
        except Exception as e:
            print(f"  Scoring error on {item['id']}: {e}")
            result_item["status"] = "warning"
            result_item["evidence"] = "AI 评分过程出错，请人工复核。"
            result_item["score_actual"] = 0
            result_item["files"] = [rf["path"] for rf in related_files[: self.MAX_FILES_PER_ITEM]]
            result_item["reasoning"] = ""
            
        return result_item

    def phase2_evaluate_items(self, criteria_map, target_ids=None):
        """
        第二阶段：逐项评分 (并行版)
        :param target_ids: Optional list of criteria IDs to evaluate. If None, evaluate all.
        """
        final_results = []
        
        # Determine items to process
        if target_ids:
            items_to_process = [item for item in self.criteria_list if item["id"] in target_ids]
            print(f"Phase 2: Scoring {len(items_to_process)} selected items...")
        else:
            items_to_process = self.criteria_list
            print("Phase 2: Scoring all items...")
            
        total_items = len(items_to_process)
        completed_count = 0
        
        with ThreadPoolExecutor(max_workers=5) as executor:
            future_to_item = {
                executor.submit(self._process_single_item_score, item, criteria_map.get(item["id"], [])): item 
                for item in items_to_process
            }

            for future in as_completed(future_to_item):
                completed_count += 1
                item_ref = future_to_item[future]
                
                dim = item_ref.get('dimension', '').split(' ')[0] if item_ref.get('dimension') else ''
                progress_msg = f"正在评审第 {completed_count}/{total_items} 项：{dim} {item_ref['id']} {item_ref['name']}"
                print(f"[{completed_count}/{total_items}] {progress_msg}", flush=True)

                if self.callback:
                    self.callback("phase2", completed_count, total_items, progress_msg)
                
                try:
                    res_item = future.result()
                    final_results.append(res_item)
                except Exception as e:
                    print(f"Error scoring item {item_ref['id']}: {e}")
                    # Fallback
                    item_ref["status"] = "warning"
                    item_ref["evidence"] = "System Error"
                    final_results.append(item_ref)

        # If we only processed a subset, we typically want to return just those results.
        # The caller (app.py) is responsible for merging them with existing data if needed.
        
        # 排序恢复
        # We sort the results we have.
        id_order = {item['id']: i for i, item in enumerate(self.criteria_list)}
        final_results.sort(key=lambda x: id_order.get(x['id'], 9999))

        return final_results
