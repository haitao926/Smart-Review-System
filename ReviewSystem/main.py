import os
import json
import hashlib
import pandas as pd
from pathlib import Path
from openai import OpenAI
import config
from docx import Document
import PyPDF2
from smart_assessor import SmartAssessor
from parse_criteria import parse_criteria


# 初始化 Kimi 客户端
client = OpenAI(api_key=config.API_KEY, base_url=config.BASE_URL)


class FileLoader:
    # Use writable AppData directory for cache
    DATA_DIR = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'SmartReviewSystem')
    TEXT_CACHE_DIR = Path(DATA_DIR) / "cache_text"
    TEXT_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    
    TEXT_EXTS = (".docx", ".doc", ".txt", ".pdf")
    IMAGE_EXTS = (".jpg", ".png", ".jpeg")

    @staticmethod
    def _text_cache_path(file_path):
        digest = hashlib.md5(file_path.encode("utf-8")).hexdigest()[:8]
        safe_name = os.path.basename(file_path)
        return FileLoader.TEXT_CACHE_DIR / f"{digest}__{safe_name}.txt"

    @staticmethod
    def _read_cached_text(cache_path):
        if cache_path.exists():
            try:
                return cache_path.read_text(encoding="utf-8")
            except Exception:
                return None
        return None

    @staticmethod
    def read_file_content(file_path):
        """读取文件内容，返回 (类型, 内容)，文本会做缓存，图片仅返回占位说明。"""
        ext = os.path.splitext(file_path)[1].lower()
        cache_path = FileLoader._text_cache_path(file_path)

        try:
            # 文本类
            if ext in FileLoader.TEXT_EXTS:
                cached = FileLoader._read_cached_text(cache_path)
                if cached:
                    return "text", cached

                if ext == ".docx":
                    doc = Document(file_path)
                    text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
                elif ext == ".doc":
                    # 尝试通过 Win32 COM 打开并转换为文本
                    word = None
                    try:
                        import win32com.client  # 仅在 Windows + 安装了 Word 时可用
                        try:
                            # 尝试获取现有的 Word 实例，如果没有则创建
                            word = win32com.client.GetActiveObject("Word.Application")
                        except Exception:
                            word = win32com.client.gencache.EnsureDispatch("Word.Application")
                        
                        word.Visible = False
                        
                        # 必须使用绝对路径
                        abs_path = os.path.abspath(file_path)
                        doc_obj = word.Documents.Open(abs_path)
                        
                        tmp_txt = str(cache_path) + ".tmp.txt"
                        # 2 = wdFormatText
                        doc_obj.SaveAs(tmp_txt, FileFormat=2)
                        doc_obj.Close()
                        
                        with open(tmp_txt, "r", encoding="utf-8", errors="ignore") as f:
                            text = f.read()
                        
                        # 清理临时文件
                        try:
                            os.remove(tmp_txt)
                        except Exception:
                            pass
                            
                    except Exception as e:
                        print(f"Warning: .doc 转文本失败 ({file_path}): {str(e)}")
                        text = ""
                    finally:
                        # 注意：如果我们复用了现有的 Word 实例，可能不应该 Quit()，
                        # 但为了简单起见，且这是后台任务，暂不主动 Quit 防止杀掉用户正在用的 Word，
                        # 或者仅在 created_new 时 Quit。
                        # 这里采取保守策略：如果是我们启动的（GetActiveObject 失败），则应该 Quit。
                        # 简化处理：不主动 Quit 全局 Word，只 Close 文档。
                        # 这里的逻辑主要是为了防止报错卡住。
                        # 如果确实需要关闭 Word 进程，可以在上面逻辑里加标记。
                        pass
                elif ext == ".txt":
                    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                        text = f.read()
                elif ext == ".pdf":
                    text = ""
                    with open(file_path, "rb") as f:
                        reader = PyPDF2.PdfReader(f)
                        for page in reader.pages:
                            text += page.extract_text()
                else:
                    text = ""

                try:
                    cache_path.write_text(text, encoding="utf-8")
                except Exception:
                    pass
                return "text", text

            # 图片类：不返回 Base64，减少负载
            if ext in FileLoader.IMAGE_EXTS:
                fname = os.path.basename(file_path)
                return "image", f"[图片占位] {fname} 已存在，作为佐证。"

            return None, None
        except Exception as e:
            print(f"Error reading {file_path}: {e}")
            return None, None

    @staticmethod
    def get_all_files(directory):
        file_list = []
        for root, dirs, files in os.walk(directory):
            for file in files:
                if not file.startswith("~$") and file.lower().endswith(FileLoader.TEXT_EXTS + FileLoader.IMAGE_EXTS):
                    file_list.append(os.path.join(root, file))
        return file_list


def ensure_criteria_struct():
    """若结构缺失或落后于源文件则自动生成"""
    struct_path = os.path.join(os.path.dirname(__file__), "criteria_structure.json")
    need_refresh = False
    if not os.path.exists(struct_path):
        need_refresh = True
    else:
        try:
            if os.path.getmtime(struct_path) < os.path.getmtime(config.CRITERIA_FILE):
                need_refresh = True
        except OSError:
            need_refresh = False
    if need_refresh:
        items = parse_criteria(config.CRITERIA_FILE)
        with open(struct_path, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
    return struct_path


def main():
    print(">>> 启动科艺社团智能评审系统...")

    struct_path = ensure_criteria_struct()
    print(f"Using criteria struct: {struct_path}")

    # 1. 扫描文件
    print(f"Scanning files in {config.TARGET_DIR}...")
    files = FileLoader.get_all_files(config.TARGET_DIR)
    if config.LIMIT_FILES:
        files = files[:config.LIMIT_FILES]
    print(f"Found {len(files)} files.")

    file_data_list = []
    for file_path in files:
        c_type, content = FileLoader.read_file_content(file_path)
        if not content:
            continue
        file_data_list.append({"path": file_path, "content": content, "type": c_type})

    # 2. 评审
    assessor = SmartAssessor(client)
    criteria_map = assessor.phase1_map_files_to_criteria(file_data_list)
    results = assessor.phase2_evaluate_items(criteria_map)

    # 3. 导出 JSON + Excel
    cache_path = os.path.join(os.path.dirname(config.TARGET_DIR), "review_cache_v4.json")
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    export_list = []
    for item in results:
        export_list.append({
            "维度": item.get("dimension", "").split(" ")[0],
            "细则ID": item.get("id"),
            "细则名称": item.get("name"),
            "满分": item.get("score_max"),
            "得分": item.get("score_actual"),
            "状态": item.get("status"),
            "AI证据": item.get("evidence"),
            "AI思考": item.get("reasoning", ""),
            "佐证文件": "\n".join([os.path.basename(f) for f in item.get("files", [])]),
            "备注": item.get("comments", ""),
        })
    df = pd.DataFrame(export_list)
    output_path = os.path.join(os.path.dirname(config.TARGET_DIR), "智能评审报告_Kimi.xlsx")
    df.to_excel(output_path, index=False)

    print(f"\n>>> 评审完成！缓存：{cache_path}，报告：{output_path}")


if __name__ == "__main__":
    main()
