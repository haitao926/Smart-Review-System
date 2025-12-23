import os
import json
import pandas as pd
import zipfile
import shutil
from datetime import datetime
from flask import Flask, jsonify, request, send_file, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
from openai import OpenAI
import config
from main import FileLoader
from smart_assessor import SmartAssessor
import threading
import webbrowser

import sys

app = Flask(__name__)
CORS(app)


# Determine the base path (handle PyInstaller frozen state)
if getattr(sys, 'frozen', False):
    # Running as compiled exe
    APP_ROOT = os.path.dirname(sys.executable)
    # PyInstaller 6+ places dependencies in _internal by default in one-dir mode
    internal_dir = os.path.join(APP_ROOT, "_internal")
    if os.path.exists(internal_dir):
        BASE_DIR = internal_dir
    else:
        BASE_DIR = APP_ROOT # Fallback or one-file mode (sys._MEIPASS handling could be added if needed)
else:
    # Running as script
    APP_ROOT = os.path.dirname(os.path.abspath(__file__))
    BASE_DIR = APP_ROOT

# --- DATA STORAGE CONFIGURATION (Fix Permissions) ---
# Use LOCALAPPDATA for writable files: C:\Users\<User>\AppData\Local\SmartReviewSystem
DATA_DIR = os.path.join(os.environ.get('LOCALAPPDATA', os.path.expanduser('~')), 'SmartReviewSystem')
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)

print(f"Data Directory: {DATA_DIR}")

# Writable Paths
CACHE_FILE = os.path.join(DATA_DIR, "review_cache_v4.json")
UPLOAD_FOLDER = os.path.join(DATA_DIR, "uploads")
BATCH_UPLOAD_FOLDER = os.path.join(DATA_DIR, "batch_projects")
LOG_DIR = os.path.join(DATA_DIR, "logs")
CONFIG_UPLOAD_FOLDER = os.path.join(DATA_DIR, "config_uploads")
PROMPT_FILE = os.path.join(DATA_DIR, "user_prompt.txt")
TASK_CONFIG_FILE = os.path.join(DATA_DIR, "task_config.json")

# Create essential dirs
for d in [UPLOAD_FOLDER, BATCH_UPLOAD_FOLDER, LOG_DIR, CONFIG_UPLOAD_FOLDER]:
    if not os.path.exists(d):
        os.makedirs(d)

# Read-only Resources (Frontend/Static)
STATIC_DIR = os.path.join(BASE_DIR, "static")
FRONTEND_DIST = os.path.join(BASE_DIR, "frontend", "dist")

# Config File Priority: User Data > App Install Dir
CRITERIA_FILE_USER = os.path.join(DATA_DIR, "01评分标准.txt")
CRITERIA_FILE_DEFAULT = os.path.join(APP_ROOT, "01评分标准.txt")
# Update global config module to point to the correct criteria file
config.CRITERIA_FILE = CRITERIA_FILE_USER if os.path.exists(CRITERIA_FILE_USER) else CRITERIA_FILE_DEFAULT

# Also try to load .env from Data Dir if exists (overriding bundled one)
env_user = os.path.join(DATA_DIR, ".env")
if os.path.exists(env_user):
    from dotenv import load_dotenv
    load_dotenv(env_user, override=True)
    # Refresh config
    config.API_KEY = os.getenv("MOONSHOT_API_KEY", config.API_KEY)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 500 * 1024 * 1024 # 500MB Limit

# Ensure config.TARGET_DIR is not used for writes anymore, or map it to uploads if needed.
# Ideally, SmartAssessor should use passed file lists, not rely on global config.TARGET_DIR for scanning unless explicitly asked.
# For single review task, we might need to adjust logic if it scans TARGET_DIR.
# For now, let's remap config.TARGET_DIR to UPLOAD_FOLDER to be safe for single mode.
config.TARGET_DIR = UPLOAD_FOLDER

# ... (imports)
from parse_criteria import parse_criteria

# ... (CORS setup)

# ... (Path setup logic)

review_data = []  # cache for review results to avoid NameError on first access
user_prompt = ""
task_config = {
    "task_name": "通用评审任务",
    "task_intro": "",
    "requirements": "",
    "sample_note": "",
    "general_comment_template": "",
    "user_prompt": ""
}

def ensure_criteria_struct_ready():
    """Ensure criteria_structure.json exists in writable DATA_DIR"""
    struct_path = os.path.join(DATA_DIR, "criteria_structure.json")
    
    # Source file logic (User priority > App default)
    source_file = config.CRITERIA_FILE
    
    need_refresh = False
    if not os.path.exists(struct_path):
        need_refresh = True
    else:
        try:
            if os.path.exists(source_file) and os.path.getmtime(struct_path) < os.path.getmtime(source_file):
                need_refresh = True
        except OSError:
            pass
            
    if need_refresh:
        print(f"Initializing criteria structure from: {source_file}")
        if os.path.exists(source_file):
            try:
                items = parse_criteria(source_file)
                with open(struct_path, "w", encoding="utf-8") as f:
                    json.dump(items, f, ensure_ascii=False, indent=2)
                print(f"Criteria structure saved to: {struct_path}")
            except Exception as e:
                print(f"Error parsing criteria: {e}")
        else:
            print(f"Warning: Criteria source file not found at {source_file}")

# Initialize on module load to ensure it's ready for any imported Assessor usage
ensure_criteria_struct_ready()

def load_task_config():
    global task_config, user_prompt
    if os.path.exists(TASK_CONFIG_FILE):
        try:
            with open(TASK_CONFIG_FILE, 'r', encoding='utf-8') as f:
                task_config.update(json.load(f))
        except Exception:
            pass
    # sync prompt from task_config if present
    if task_config.get("user_prompt"):
        user_prompt = task_config.get("user_prompt", "")
    elif os.path.exists(PROMPT_FILE):
        try:
            with open(PROMPT_FILE, 'r', encoding='utf-8') as f:
                user_prompt = f.read()
        except Exception:
            user_prompt = ""
    task_config["user_prompt"] = user_prompt

def save_task_config():
    try:
        with open(TASK_CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(task_config, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Failed to save task config: {e}")

load_task_config()

def rebuild_criteria_structure(source_file=None):
    """Force rebuild criteria structure from a given source (or current config.CRITERIA_FILE)."""
    global review_data
    src = source_file or config.CRITERIA_FILE
    struct_path = os.path.join(DATA_DIR, "criteria_structure.json")
    if not src or not os.path.exists(src):
        return False, f"source file not found: {src}"
    try:
        items = parse_criteria(src)
        with open(struct_path, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
        # reset in-memory data and cache to avoid stale results
        review_data = []
        if os.path.exists(CACHE_FILE):
            os.remove(CACHE_FILE)
        return True, struct_path
    except Exception as e:
        return False, str(e)

client = OpenAI(api_key=config.API_KEY, base_url=config.BASE_URL)
# ... (rest of code)

# --- Progress Tracking ---
review_progress = {
    "stage": "idle",  # idle, scanning, phase1, phase2, saving, completed, error, batch_processing
    "current": 0,
    "total": 0,
    "message": ""
}
batch_progress = {
    "current_project": 0,
    "total_projects": 0,
    "current_project_name": "",
    "status": "idle",
    "logs": [],
    "completed_projects": []
}

def update_progress(stage, current, total, message):
    global review_progress
    review_progress = {
        "stage": stage,
        "current": current,
        "total": total,
        "message": message
    }

def run_batch_projects_task(project_zips):
    global review_progress, batch_progress
    try:
        total_projects = len(project_zips)
        batch_progress["total_projects"] = total_projects
        batch_progress["logs"] = []
        
        summary_data = []
        
        for idx, zip_path in enumerate(project_zips):
            project_name = os.path.splitext(os.path.basename(zip_path))[0]
            batch_progress["current_project"] = idx + 1
            batch_progress["current_project_name"] = project_name
            
            # Add start log
            batch_progress["logs"].append(f"▶️ [{idx+1}/{total_projects}] 开始处理: {project_name}")
            
            # 1. Extract
            msg_extract = f"正在处理项目 ({idx+1}/{total_projects}): {project_name} - 正在解压..."
            batch_progress["status"] = msg_extract
            update_progress("batch_processing", idx + 1, total_projects, msg_extract)
            
            extract_dir = os.path.join(BATCH_UPLOAD_FOLDER, "extracted", project_name)
            if os.path.exists(extract_dir):
                shutil.rmtree(extract_dir)
            os.makedirs(extract_dir)
            
            try:
                with zipfile.ZipFile(zip_path, 'r') as zf:
                    zf.extractall(extract_dir)
                    
                # [Optimization] If inside a single folder, point scanner there but KEEP zip name
                extracted_items = os.listdir(extract_dir)
                if len(extracted_items) == 1:
                    item_path = os.path.join(extract_dir, extracted_items[0])
                    if os.path.isdir(item_path):
                        # ONLY update the directory to scan, DO NOT update project_name
                        extract_dir = item_path 

            except Exception as e:
                err_msg = f"❌ {project_name}: 解压失败 - {str(e)}"
                batch_progress["logs"].append(err_msg)
                batch_progress["status"] = err_msg
                continue

            # 2. Load Files
            msg_load = f"正在处理项目 ({idx+1}/{total_projects}): {project_name} - 正在读取文件..."
            batch_progress["status"] = msg_load
            update_progress("batch_processing", idx + 1, total_projects, msg_load)
            
            # Use FileLoader but point to new dir
            all_files = FileLoader.get_all_files(extract_dir)
            file_data_list = []
            for path in all_files:
                ctype, content = FileLoader.read_file_content(path)
                if content:
                    file_data_list.append({'path': path, 'content': content, 'type': ctype})
            
            if not file_data_list:
                warn_msg = f"⚠️ {project_name}: 未找到有效文件"
                batch_progress["logs"].append(warn_msg)
                batch_progress["status"] = warn_msg
                continue

            # 3. Assess
            def inner_callback(stage, current, total, msg):
                base_msg = f"正在处理项目 ({idx+1}/{total_projects}): {project_name}"
                full_msg = f"{base_msg} | {msg}"
                batch_progress["status"] = full_msg
                update_progress("batch_processing", idx + 1, total_projects, full_msg)
                # Append detailed log
                log_entry = f"   🔹 {msg}"
                batch_progress["logs"].append(log_entry)
                print(log_entry, flush=True)  # Force print to console

            assessor = SmartAssessor(client, callback=inner_callback)
            # Phase 1
            criteria_map = assessor.phase1_map_files_to_criteria(file_data_list)
            # Phase 2
            results = assessor.phase2_evaluate_items(criteria_map)
            
            # 4. Calculate Score
            total_score = sum([r.get('score_actual', 0) for r in results])
            
            # 5. Save Individual JSON
            json_path = os.path.join(BATCH_UPLOAD_FOLDER, f"{project_name}_result.json")
            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)

            # 5.1 Save Individual Detailed Excel
            try:
                ind_export_list = []
                for item in results:
                    ind_export_list.append({
                        "维度": item.get('dimension', '').split(' ')[0],
                        "细则ID": item.get('id'),
                        "细则名称": item.get('name'),
                        "满分": item.get('score_max'),
                        "得分": item.get('score_actual'),
                        "状态": item.get('status'),
                        "AI证据": item.get('evidence'),
                        "佐证文件": "\n".join([os.path.basename(f) for f in item.get('files', [])]),
                        "备注": item.get('comments', '')
                    })
                df_ind = pd.DataFrame(ind_export_list)
                ind_excel_path = os.path.join(BATCH_UPLOAD_FOLDER, f"{project_name}_详情报告.xlsx")
                df_ind.to_excel(ind_excel_path, index=False)
                batch_progress["logs"].append(f"   📄 生成详情报告: {os.path.basename(ind_excel_path)}")
                print(f"   📄 生成详情报告: {os.path.basename(ind_excel_path)}", flush=True)
                
                # Add to completed list for UI
                batch_progress["completed_projects"].append({
                    "name": project_name,
                    "score": total_score,
                    "report_file": os.path.basename(ind_excel_path)
                })
            except Exception as e:
                batch_progress["logs"].append(f"   ⚠️ 详情报告生成失败: {str(e)}")
                print(f"   ⚠️ 详情报告生成失败: {str(e)}", flush=True)

            batch_progress["logs"].append(f"✅ {project_name}: 得分 {total_score}")
            
            # 6. Append to Summary
            row = {"项目名称": project_name, "总分": total_score}
            # Add dimension scores
            dim_scores = {}
            for r in results:
                dim = r.get('dimension', '未分类').split(' ')[0]
                dim_scores[dim] = dim_scores.get(dim, 0) + r.get('score_actual', 0)
            
            row.update(dim_scores)
            summary_data.append(row)

        # Generate Master Excel
        if summary_data:
            df = pd.DataFrame(summary_data)
            # Reorder columns: Project, Total, then dimensions
            cols = ["项目名称", "总分"] + [c for c in df.columns if c not in ["项目名称", "总分"]]
            df = df[cols]
            excel_path = os.path.join(BATCH_UPLOAD_FOLDER, "批量评审汇总报告.xlsx")
            df.to_excel(excel_path, index=False)
            batch_progress["logs"].append(f"🎉 汇总报告已生成: {excel_path}")
        
        # Critical: Append this specific string so frontend detects finish state
        batch_progress["logs"].append("批量评审完成")
        update_progress("completed", 100, 100, "批量评审完成！")
        
    except Exception as e:
        print(f"Batch Review Error: {e}")
        update_progress("error", 0, 0, str(e))

def run_review_task(target_ids=None):
    global review_data, review_progress
    try:
        update_progress("scanning", 0, 0, "正在扫描文件系统...")
        print("Loading all files...")
        
        # Load existing data first if we are doing a partial update
        if target_ids and os.path.exists(CACHE_FILE):
             try:
                 with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                     existing_data = json.load(f)
                     # Convert to dict for easier updating
                     existing_map = {item['id']: item for item in existing_data}
             except:
                 existing_map = {}
        else:
            existing_map = {}

        all_files_paths = FileLoader.get_all_files(config.TARGET_DIR)
        
        file_data_list = []
        for path in all_files_paths:
            ctype, content = FileLoader.read_file_content(path)
            if content:
                file_data_list.append({'path': path, 'content': content, 'type': ctype})
        
        # Pass callback to Assessor
        assessor = SmartAssessor(client, callback=update_progress)
        
        criteria_map = assessor.phase1_map_files_to_criteria(file_data_list)
        
        # Run Phase 2 (optionally filtered)
        new_results = assessor.phase2_evaluate_items(criteria_map, target_ids=target_ids)
        
        if target_ids:
            # Merge new results into existing map
            for item in new_results:
                existing_map[item['id']] = item
            # Convert back to list and sort
            review_data = list(existing_map.values())
            # Ensure sort order
            # We need to access criteria_list order, but it's in Assessor. 
            # Re-instantiating assessor just for list or using the one we have
            id_order = {item['id']: i for i, item in enumerate(assessor.criteria_list)}
            review_data.sort(key=lambda x: id_order.get(x['id'], 9999))
        else:
            review_data = new_results
        
        update_progress("saving", 0, 0, "正在保存评审结果...")
        with open(CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(review_data, f, ensure_ascii=False, indent=2)
            
        update_progress("completed", 100, 100, "评审全部完成！")
        
    except Exception as e:
        print(f"Review Error: {e}")
        update_progress("error", 0, 0, str(e))

@app.route('/')
def index():
    # 优先尝试加载新的 Vue 前端构建产物
    dist_index = os.path.join(FRONTEND_DIST, 'index.html')
    if os.path.exists(dist_index):
        return send_file(dist_index)
    
    # 回退到旧版单文件 HTML
    old_html = r'D:\project\科艺成绩汇总\评审驾驶舱.html'
    if os.path.exists(old_html):
        with open(old_html, 'r', encoding='utf-8') as f:
            return f.read()
    return "Frontend not found. Please run 'npm run build' in 'frontend' directory.", 404

@app.route('/assets/<path:filename>')
def serve_assets(filename):
    return send_from_directory(os.path.join(FRONTEND_DIST, 'assets'), filename)

@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory(STATIC_DIR, filename)

@app.route('/api/data')
def get_data():
    global review_data, review_progress
    # If a new review is running, don't expose historical cache to frontend
    running = review_progress.get("stage") not in ["idle", "completed", "error"]
    if running:
        return jsonify([])

    if not review_data and os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                review_data = json.load(f)
        except: pass
    
    if not review_data:
        struct_path = os.path.join(DATA_DIR, 'criteria_structure.json')
        if os.path.exists(struct_path):
            with open(struct_path, 'r', encoding='utf-8') as f:
                review_data = json.load(f)
    return jsonify(review_data)

@app.route('/api/start_review', methods=['POST'])
def start_review():
    global review_progress
    if review_progress['stage'] not in ['idle', 'completed', 'error']:
         # Optional: Allow restarting if it's been 'completed' for a while? 
         # For now, just reset if it was completed or error
         pass
    
    # Get target IDs from request if any
    data = request.get_json(silent=True) or {}
    target_ids = data.get('ids', None) # List of IDs
    
    # Reset and start
    update_progress("starting", 0, 0, "准备启动...")
    thread = threading.Thread(target=run_review_task, args=(target_ids,))
    thread.start()
        
    return jsonify({"message": "Review process started"})

@app.route('/api/export_excel', methods=['GET'])
def export_excel():
    excel_path = os.path.join(os.path.dirname(config.TARGET_DIR), "智能评审报告_最终版.xlsx")
    if os.path.exists(excel_path):
        return send_file(excel_path, as_attachment=True, download_name="智能评审报告.xlsx")
    else:
        # Trigger save first to generate it
        # But save is async or from global data. 
        # If file doesn't exist, we might need to generate it from current data.
        if review_data:
             try:
                export_list = []
                for item in review_data:
                    export_list.append({
                        "维度": item.get('dimension', '').split(' ')[0],
                        "细则ID": item.get('id'),
                        "细则名称": item.get('name'),
                        "满分": item.get('score_max'),
                        "得分": item.get('score_actual'),
                        "状态": item.get('status'),
                        "AI证据": item.get('evidence'),
                        "佐证文件": "\n".join([os.path.basename(f) for f in item.get('files', [])]),
                        "备注": item.get('comments', '')
                    })
                df = pd.DataFrame(export_list)
                df.to_excel(excel_path, index=False)
                return send_file(excel_path, as_attachment=True, download_name="智能评审报告.xlsx")
             except Exception as e:
                 return jsonify({"error": str(e)}), 500
        return jsonify({"error": "Report not found"}), 404

@app.route('/api/progress')
def get_progress():
    return jsonify(review_progress)

# [新增] 真实上传接口
@app.route('/api/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    
    if file:
        # 保留原始中文名，只移除 Windows 非法字符，避免 secure_filename 把中文变成“zip”
        original_name = os.path.basename(file.filename)
        filename = "".join([c for c in original_name if c not in '<>:"/\\|?*']).strip() or "upload.zip"
        # 创建带时间戳的子目录，避免覆盖
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        save_dir = os.path.join(app.config['UPLOAD_FOLDER'], timestamp)
        os.makedirs(save_dir, exist_ok=True)
        
        file_path = os.path.join(save_dir, filename)
        file.save(file_path)
        
        extracted_files = []
        
        # 处理 ZIP
        if filename.lower().endswith('.zip') or original_name.lower().endswith('.zip'):
            try:
                with zipfile.ZipFile(file_path, 'r') as zip_ref:
                    # 中文文件名乱码处理（CP437 -> GBK/UTF-8 转换逻辑较复杂，这里简化解压）
                    # Python 的 zipfile 默认支持 UTF-8，如果压缩包是 GBK 可能会有乱码
                    zip_ref.extractall(save_dir)
                    
                    # 递归获取解压出的所有文件
                    for root, dirs, files in os.walk(save_dir):
                        for f in files:
                            if f != filename: # 排除 zip 包本身
                                extracted_files.append(os.path.join(root, f))
            except Exception as e:
                return jsonify({"error": f"Zip extract failed: {str(e)}"}), 500
        else:
            extracted_files.append(file_path)
            
        # 触发增量索引 (这里为了简单，暂时只返回成功，建议用户手动点重跑)
        # 或者在这里调用 Assessor 对新文件进行一次 mini-scan
        
        return jsonify({
            "message": "Upload successful", 
            "files_count": len(extracted_files),
            "location": save_dir
        })

@app.route('/api/save', methods=['POST'])
def save_data():
    global review_data
    review_data = request.json
    with open(CACHE_FILE, 'w', encoding='utf-8') as f:
        json.dump(review_data, f, ensure_ascii=False, indent=2)
        
    try:
        export_list = []
        for item in review_data:
            export_list.append({
                "维度": item.get('dimension', '').split(' ')[0],
                "细则ID": item.get('id'),
                "细则名称": item.get('name'),
                "满分": item.get('score_max'),
                "得分": item.get('score_actual'),
                "状态": item.get('status'),
                "AI证据": item.get('evidence'),
                "佐证文件": "\n".join([os.path.basename(f) for f in item.get('files', [])]),
                "备注": item.get('comments', '')
            })
        df = pd.DataFrame(export_list)
        excel_path = os.path.join(os.path.dirname(config.TARGET_DIR), "智能评审报告_最终版.xlsx")
        df.to_excel(excel_path, index=False)
        return jsonify({"message": "Saved", "excel_path": excel_path})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/file')
def serve_file():
    filepath = request.args.get('path')
    if not filepath:
        return "Path is required", 400
    try:
        return send_file(filepath)
    except Exception as e:
        return str(e), 404

# --- Batch Project Routes ---

@app.route('/api/batch/upload', methods=['POST'])
def batch_upload():
    if 'files' not in request.files:
        return jsonify({"error": "No files part"}), 400
    
    files = request.files.getlist('files')
    saved_paths = []
    
    for file in files:
        if file.filename == '': continue
        if file and file.filename.endswith('.zip'):
            # secure_filename strips Chinese. Use basename and manual cleanup for Windows.
            original_name = os.path.basename(file.filename)
            # Remove Windows invalid chars: < > : " / \ | ? *
            filename = "".join([c for c in original_name if c not in '<>:"/\\|?*'])
            
            save_path = os.path.join(BATCH_UPLOAD_FOLDER, filename)
            file.save(save_path)
            saved_paths.append(save_path)
            
    return jsonify({
        "message": f"Uploaded {len(saved_paths)} project files",
        "files": [os.path.basename(p) for p in saved_paths]
    })

@app.route('/api/batch/files', methods=['GET'])
def batch_list_files():
    files = []
    if os.path.exists(BATCH_UPLOAD_FOLDER):
        for fname in os.listdir(BATCH_UPLOAD_FOLDER):
            if fname.lower().endswith('.zip'):
                fpath = os.path.join(BATCH_UPLOAD_FOLDER, fname)
                try:
                    stat = os.stat(fpath)
                    files.append({
                        "name": fname,
                        "size": stat.st_size,
                        "mtime": stat.st_mtime
                    })
                except OSError:
                    files.append({"name": fname, "size": None, "mtime": None})
    return jsonify({"files": files})

@app.route('/api/batch/delete', methods=['POST'])
def batch_delete_file():
    data = request.get_json(silent=True) or {}
    fname = data.get('name', '')
    if not fname or not fname.lower().endswith('.zip'):
        return jsonify({"error": "Invalid file name"}), 400
    # 防止路径穿越
    safe_name = "".join([c for c in os.path.basename(fname) if c not in '<>:"/\\|?*'])
    target = os.path.join(BATCH_UPLOAD_FOLDER, safe_name)
    if not os.path.exists(target):
        return jsonify({"error": "File not found"}), 404
    try:
        os.remove(target)
        return jsonify({"message": "Deleted", "name": safe_name})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/batch/run', methods=['POST'])
def batch_run():
    # Find all zip files in BATCH_UPLOAD_FOLDER (or passed in body)
    # Simple mode: run all zips in the folder
    zips = [os.path.join(BATCH_UPLOAD_FOLDER, f) for f in os.listdir(BATCH_UPLOAD_FOLDER) if f.lower().endswith('.zip')]
    
    if not zips:
        return jsonify({"error": "No zip files found in batch directory"}), 400
        
    update_progress("starting", 0, 0, "准备启动批量评审...")
    thread = threading.Thread(target=run_batch_projects_task, args=(zips,))
    thread.start()
    
    return jsonify({"message": "Batch review started", "count": len(zips)})

@app.route('/api/criteria/template', methods=['GET'])
def criteria_template():
    try:
        # Try to load from the actual text file first
        source_file = config.CRITERIA_FILE
        data = []
        
        if os.path.exists(source_file):
            try:
                items = parse_criteria(source_file)
                for item in items:
                    # dimension string is like "一、社团基础... (15分)"
                    # We want just the name for the Excel "维度" column if possible, 
                    # but keeping it simple is also fine. 
                    # Let's try to strip the score suffix for cleaner Excel.
                    dim_str = item.get('dimension', '')
                    if '(' in dim_str:
                        dim_name = dim_str.split('(')[0].strip()
                    elif '（' in dim_str:
                        dim_name = dim_str.split('（')[0].strip()
                    else:
                        dim_name = dim_str
                        
                    data.append({
                        "维度": dim_name,
                        "细则": item.get('name', ''),
                        "分数": item.get('score_max', 0),
                        "说明": item.get('criteria_desc', '').strip()
                    })
            except Exception as parse_err:
                print(f"Error parsing local criteria file for template: {parse_err}")
                data = [] # Fallback
        
        # Fallback if no file or empty
        if not data:
            data = [
                {"维度": "一、项目选题", "细则": "选题新颖性", "分数": 5, "说明": "选题是否具有创新性，未见同类作品"},
                {"维度": "一、项目选题", "细则": "社会价值", "分数": 5, "说明": "是否解决了实际问题，具有社会推广价值"},
                {"维度": "二、技术实现", "细则": "功能完整性", "分数": 10, "说明": "核心功能是否能够正常运行，无明显bug"}
            ]

        df = pd.DataFrame(data)
        
        # Use a temporary file to save excel
        filename = "评分标准模板.xlsx"
        temp_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        df.to_excel(temp_path, index=False)
        
        return send_file(temp_path, as_attachment=True, download_name=filename)
    except Exception as e:
        print(f"Error generating template: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/requirements/template', methods=['GET'])
def requirements_template():
    content = """评审要求示例模板：

一、核心评审原则
1. 必须基于提供的佐证材料进行评分，无佐证不得分。
2. 遇到模糊不清的描述，优先保守打分。

二、具体侧重点
1. 创新性：
   - 是否有独特的创意或技术突破？
   - 与往年作品相比是否有明显改进？

2. 完整性：
   - 项目是否完成了演示视频中承诺的所有功能？
   - 文档是否齐全（需求、设计、测试报告）？

3. 实用性：
   - 是否解决了真实的社会痛点？
   - 是否有推广应用的价值？

三、评分注意事项
- 对于“演示视频”，重点关注是否实拍，而非仅PPT录屏。
- 对于“代码质量”，关注注释是否清晰，结构是否合理。
"""
    # Use a temporary file
    filename = "评审要求模板.txt"
    temp_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    with open(temp_path, 'w', encoding='utf-8') as f:
        f.write(content)
        
    return send_file(temp_path, as_attachment=True, download_name=filename)

# --- Criteria Management ---
@app.route('/api/criteria/info', methods=['GET'])
def criteria_info():
    struct_path = os.path.join(DATA_DIR, "criteria_structure.json")
    active_file = config.CRITERIA_FILE
    info = {
        "active_file": active_file,
        "active_exists": os.path.exists(active_file),
        "active_mtime": os.path.getmtime(active_file) if os.path.exists(active_file) else None,
        "structure_path": struct_path,
        "structure_exists": os.path.exists(struct_path),
        "structure_mtime": os.path.getmtime(struct_path) if os.path.exists(struct_path) else None,
        "data_dir": DATA_DIR
    }
    return jsonify(info)

@app.route('/api/criteria/upload', methods=['POST'])
def criteria_upload():
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    # keep original name but sanitize
    orig = os.path.basename(file.filename)
    safe_name = "".join([c for c in orig if c not in '<>:"/\\|?*']).strip() or "01评分标准.txt"
    dest_path = os.path.join(DATA_DIR, safe_name)
    file.save(dest_path)
    # update config to new file
    config.CRITERIA_FILE = dest_path
    ok, msg = rebuild_criteria_structure(dest_path)
    if ok:
        return jsonify({"message": "Criteria uploaded and parsed", "path": dest_path})
    return jsonify({"error": msg}), 500

@app.route('/api/criteria/refresh', methods=['POST'])
def criteria_refresh():
    ok, msg = rebuild_criteria_structure()
    if ok:
        return jsonify({"message": "Criteria rebuilt", "structure": msg})
    return jsonify({"error": msg}), 500

@app.route('/api/prompt', methods=['GET', 'POST'])
def prompt_api():
    global user_prompt
    if request.method == 'GET':
        if os.path.exists(PROMPT_FILE):
            try:
                with open(PROMPT_FILE, 'r', encoding='utf-8') as f:
                    user_prompt = f.read()
            except:
                pass
        return jsonify({"prompt": user_prompt})
    else:
        data = request.get_json(silent=True) or {}
        text = data.get('prompt', '')
        user_prompt = text
        try:
            with open(PROMPT_FILE, 'w', encoding='utf-8') as f:
                f.write(text or "")
            task_config["user_prompt"] = user_prompt
            save_task_config()
        except Exception as e:
            return jsonify({"error": str(e)}), 500
        return jsonify({"message": "Prompt saved", "length": len(text or "")})

@app.route('/api/task_config', methods=['GET', 'POST'])
def task_config_api():
    global task_config, user_prompt
    if request.method == 'GET':
        return jsonify(task_config)
    data = request.get_json(silent=True) or {}
    # update fields
    for key in ["task_name", "task_intro", "requirements", "sample_note", "general_comment_template", "user_prompt"]:
        if key in data:
            task_config[key] = data.get(key, "")
    user_prompt = task_config.get("user_prompt", "")
    # persist prompt separately for backward compatibility
    try:
        with open(PROMPT_FILE, 'w', encoding='utf-8') as f:
            f.write(user_prompt or "")
    except Exception as e:
        print(f"Failed to save prompt: {e}")
    save_task_config()
    return jsonify({"message": "Task config saved"})

@app.route('/api/task_config/upload_field', methods=['POST'])
def task_config_upload_field():
    """Upload a file to fill a task_config field (requirements/sample_note/user_prompt/task_intro)."""
    global task_config, user_prompt
    field = request.args.get('field', '')
    if field not in ["requirements", "sample_note", "user_prompt", "task_intro"]:
        return jsonify({"error": "Invalid field"}), 400
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400
    # sanitize name and save
    orig = os.path.basename(file.filename)
    safe_name = "".join([c for c in orig if c not in '<>:"/\\|?*']).strip() or f"{field}.txt"
    dest_path = os.path.join(CONFIG_UPLOAD_FOLDER, safe_name)
    file.save(dest_path)
    # extract text using FileLoader
    ctype, content = FileLoader.read_file_content(dest_path)
    if not content:
        return jsonify({"error": "Failed to read file content"}), 500
    task_config[field] = content
    if field == "user_prompt":
        user_prompt = content
        try:
            with open(PROMPT_FILE, 'w', encoding='utf-8') as f:
                f.write(user_prompt or "")
        except Exception as e:
            print(f"Failed to save prompt file: {e}")
    save_task_config()
    return jsonify({"message": "Uploaded and applied", "field": field, "filename": safe_name, "length": len(content)})

@app.route('/api/batch/status')
def batch_status():
    return jsonify(batch_progress)

@app.route('/api/batch/download')
def batch_download():
    excel_path = os.path.join(BATCH_UPLOAD_FOLDER, "批量评审汇总报告.xlsx")
    if os.path.exists(excel_path):
        return send_file(excel_path, as_attachment=True, download_name="批量评审汇总报告.xlsx")
    return jsonify({"error": "Report not found"}), 404

@app.route('/api/batch/report/<path:filename>')
def batch_serve_report(filename):
    return send_from_directory(BATCH_UPLOAD_FOLDER, filename, as_attachment=True)

# --- System Config ---

@app.route('/api/config', methods=['POST'])
def update_config():
    data = request.json
    api_key = data.get('apiKey')
    base_url = data.get('baseUrl')
    
    if api_key:
        config.API_KEY = api_key
    if base_url:
        config.BASE_URL = base_url
        
    # Re-initialize client
    global client
    client = OpenAI(api_key=config.API_KEY, base_url=config.BASE_URL)
    
    return jsonify({
        "message": "Configuration updated", 
        "current_model": config.MODEL_NAME,
        "base_url": config.BASE_URL
    })

if __name__ == '__main__':
    port = 5050
    print(f"Starting server on http://127.0.0.1:{port}")
    threading.Timer(1.5, lambda: webbrowser.open(f"http://127.0.0.1:{port}")).start()
    app.run(port=port, debug=True, use_reloader=False)
