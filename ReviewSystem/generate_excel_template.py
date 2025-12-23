import json
import pandas as pd
import os

def generate_excel_from_json(json_path, output_excel_path):
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    rows = []
    for item in data:
        row = {
            "维度": item.get("dimension", ""),
            "细则ID": item.get("id", ""),
            "细则名称": item.get("name", ""),
            "满分": item.get("score_max", 0),
            "评分标准": item.get("criteria_desc", ""),
            # Optional columns for the report
            "得分": "",
            "状态": "",
            "AI证据": "",
            "佐证文件": ""
        }
        rows.append(row)

    df = pd.DataFrame(rows)
    
    # Reorder columns
    cols = ["维度", "细则ID", "细则名称", "满分", "评分标准", "得分", "状态", "AI证据", "佐证文件"]
    df = df[cols]
    
    df.to_excel(output_excel_path, index=False)
    print(f"Generated Excel template at: {output_excel_path}")

if __name__ == "__main__":
    json_file = "ReviewSystem/criteria_structure.json"
    output_file = "评分标准_2025.xlsx"
    generate_excel_from_json(json_file, output_file)
