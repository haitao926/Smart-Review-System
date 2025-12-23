import json
import re
import os
import pandas as pd

def parse_criteria(file_path):
    print(f"Parsing criteria from: {file_path}")
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext in ['.xlsx', '.xls']:
        return parse_criteria_excel(file_path)
    else:
        return parse_criteria_text(file_path)

def parse_criteria_excel(file_path):
    try:
        df = pd.read_excel(file_path)
        # Normalize columns
        df.columns = [str(c).strip() for c in df.columns]
        
        # Expected columns mapping
        col_map = {
            '维度': ['维度', 'Dimension', '一级指标'],
            '细则': ['细则', 'Item', 'Name', '二级指标', '细则名称'],
            '分数': ['分数', 'Score', '分值', '满分', '权重'],
            '说明': ['说明', 'Description', 'Desc', '评审标准', '评分标准']
        }
        
        # Find actual columns
        cols = {}
        for key, candidates in col_map.items():
            for c in candidates:
                if c in df.columns:
                    cols[key] = c
                    break
        
        if '维度' not in cols or '细则' not in cols:
            print("Excel missing required columns: 维度, 细则")
            return []

        structure = []
        current_dimension = None
        dim_map = {} # title -> dimension obj

        for idx, row in df.iterrows():
            dim_name = str(row[cols['维度']]).strip()
            item_name = str(row[cols['细则']]).strip()
            score_val = row.get(cols.get('分数'), 0)
            desc_val = row.get(cols.get('说明'), "")
            
            try:
                score = int(score_val) if pd.notnull(score_val) else 0
            except:
                score = 0
                
            desc = str(desc_val).strip() if pd.notnull(desc_val) else ""
            if desc == "nan": desc = ""

            # Check if dimension exists
            if dim_name not in dim_map:
                current_dimension = {
                    "title": dim_name,
                    "total_score": 0, # Will sum up items
                    "sub_items": []
                }
                structure.append(current_dimension)
                dim_map[dim_name] = current_dimension
            else:
                current_dimension = dim_map[dim_name]

            # Create item
            item_id = f"{len(structure)}.{len(current_dimension['sub_items'])+1}"
            
            item = {
                "id": item_id,
                "name": item_name,
                "score_max": score,
                "criteria_desc": desc,
                "status": "missing",
                "score_actual": 0,
                "evidence": "",
                "files": [],
                "comments": ""
            }
            current_dimension['sub_items'].append(item)
            current_dimension['total_score'] += score

        # Flatten
        flat_list = []
        for dim in structure:
            for item in dim['sub_items']:
                item['dimension'] = f"{dim['title']} ({dim['total_score']}分)"
                flat_list.append(item)
                
        return flat_list

    except Exception as e:
        print(f"Error parsing Excel: {e}")
        return []

def parse_criteria_text(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    structure = []
    current_dimension = None
    current_item = None
    
    # 严格匹配整行，末尾必须带“（x 分）”，允许全角/半角括号
    paren_l = r'[（(]'
    paren_r = r'[）)]'
    dim_pattern = re.compile(rf'^[一二三四五六七八九十]+、\s*(.+?){paren_l}\s*(\d+)\s*分?\s*{paren_r}$')
    # 匹配 "1. XXX" 或 "1.XXX"
    item_pattern = re.compile(rf'^(\d+)\.\s*(.+?){paren_l}\s*(\d+)\s*分?\s*{paren_r}$')

    for line in lines:
        line = line.strip()
        if not line: continue
        
        # 尝试匹配大维度
        dim_match = dim_pattern.fullmatch(line)
        if dim_match:
            # 如果之前的 Item 还没存完描述，先结束它
            # (逻辑上 item 属于上一个 dimension，这里不需要额外操作，因为 list append 是引用的)
            
            # 提取总分（如果有）
            score = 0
            if dim_match.group(2):
                score = int(dim_match.group(2))
                
            dim_title = line.split('（')[0].strip()  # 取“X、标题”部分
            current_dimension = {
                "title": dim_title,
                "total_score": score,
                "sub_items": []
            }
            structure.append(current_dimension)
            current_item = None # 切换维度后，重置当前 item
            continue

        # 尝试匹配细则 (必须在某个维度下)
        item_match = item_pattern.fullmatch(line)
        if item_match and current_dimension:
            score = 0
            if item_match.group(3):
                score = int(item_match.group(3))
            
            current_item = {
                "id": f"{len(structure)}.{item_match.group(1)}", # 生成唯一 ID，如 1.1
                "name": item_match.group(2),
                "score_max": score,
                "criteria_desc": "",
                "status": "missing",
                "score_actual": 0,
                "evidence": "",
                "files": [],
                "comments": ""
            }
            current_dimension['sub_items'].append(current_item)
            continue
            
        # 如果既不是维度也不是细则标题，那就是描述文本
        if current_item:
            current_item['criteria_desc'] += line + "\n"
        elif current_dimension:
            # 可能是维度的描述，暂时忽略，或者可以加到维度 info 里
            pass

    # 展平数据供前端使用
    flat_list = []
    for dim in structure:
        # 如果维度有总分但细则没写分，可以尝试平均分配或后续处理
        # 这里主要确保所有细则都进列表
        for item in dim['sub_items']:
            # 补全维度名称
            item['dimension'] = f"{dim['title']} ({dim['total_score']}分)"
            flat_list.append(item)
            
    return flat_list

if __name__ == "__main__":
    import config
    # 强制重新生成
    items = parse_criteria(config.CRITERIA_FILE)
    print(f"Successfully parsed {len(items)} items.")
    
    # 打印预览
    for i in items:
        print(f"[{i['id']}] {i['name']} ({i['score_max']}分)")
        
    output_path = "criteria_structure.json"
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    print(f"Saved to {output_path}")
