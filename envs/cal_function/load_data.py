import pandas as pd
def load_keyword_config(excel_path):
    df = pd.read_excel(excel_path, sheet_name="基础词条类型")
    config_dict = {}
    for _, row in df.iterrows():
        # 获取词条类型名称 (去除可能的空格)
        kw_type = str(row['词条类型']).strip()
        if kw_type == 'nan': continue
        config_dict[kw_type] = {
            "ID": int(row['词条序号']),
            "归属": str(row['归属']).strip(),
            "r1": float(row['词条1倍率']),  # value1的倍率
            "r2": float(row['词条2倍率']),  # value2的倍率
            "formula": str(row['处理流程']).strip()
        }

    return config_dict