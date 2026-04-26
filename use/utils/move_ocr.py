import Levenshtein
import pyautogui
import random
import cv2
import mss
import threading
import time
import os
import pandas as pd
import numpy as np
from cnocr import CnOcr
from typing import List
try:
    from .get_window import get_window_physical_rect
except:
    from get_window import get_window_physical_rect
import tkinter as tk

WINDOW_NAME = "gakumas"
ocr = CnOcr(det_model_name="ch_PP-OCRv3_det")

def create_red_box(x, y, w, h):
    """
    在指定位置显示红框
    :param x: 左上角横坐标
    :param y: 左上角纵坐标
    :param w: 宽度
    :param h: 高度
    """
    root = tk.Tk()

    # --- 窗口核心设置 ---
    root.overrideredirect(True)  # 移除标题栏
    root.attributes('-topmost', True)  # 始终置顶
    root.wm_attributes("-transparentcolor", "gray99")  # 设置透明色

    # --- 使用传入的参数设置位置和大小 ---
    # 格式：宽x高+x坐标+y坐标
    root.geometry(f"{w}x{h}+{x}+{y}")

    # --- 绘制红框 ---
    # 外层红色背景
    outer_frame = tk.Frame(root, bg='red', width=w, height=h)
    outer_frame.pack()

    # 内层透明背景（形成空心效果）
    # 这里假设边框宽度为 10像素，你可以根据需要调整
    border_width = 10
    inner_w = w - (border_width * 2)
    inner_h = h - (border_width * 2)

    # 如果框太小，就不画内层了，直接显示实心红块
    if inner_w > 0 and inner_h > 0:
        inner_frame = tk.Frame(root, bg='gray99', width=inner_w, height=inner_h)
        inner_frame.place(x=border_width, y=border_width)

    # --- 1秒后自动关闭 ---
    root.after(500, root.destroy)

    # 启动该线程的事件循环
    root.mainloop()


def show_red_box_async(x, y, w, h):
    """启动线程的包装函数"""
    # 使用 args 传递参数给子线程的目标函数
    x = int(x)
    y = int(y)
    w = int(w)
    h = int(h)

    thread = threading.Thread(target=create_red_box, args=(x, y, w, h), daemon=True)
    thread.start()


def get_card_name_sub(coordinates: List[int], retry_times: int = 0):
    show_red_box_async(*coordinates)
    monitor = {
        "left": int(coordinates[0]),
        "top": int(coordinates[1]),
        "width": int(coordinates[2]),
        "height": int(coordinates[3])
    }
    with mss.mss() as sct:
        screenshot = sct.grab(monitor)
        img_array = np.array(screenshot)
        if (retry_times == 1):
            img_array = cv2.convertScaleAbs(img_array, alpha=1.2, beta=20)
        elif (retry_times == 2):
            img_array = cv2.convertScaleAbs(img_array, alpha=1.2, beta=-20)
        elif (retry_times == 3):
            img_array = cv2.convertScaleAbs(img_array, alpha=1.0, beta=20)
        elif (retry_times == 4):
            img_array = cv2.convertScaleAbs(img_array, alpha=1.0, beta=-20)
        elif (retry_times == 5):
            img_array = cv2.convertScaleAbs(img_array, alpha=1.2, beta=40)
        elif (retry_times == 6):
            img_array = cv2.convertScaleAbs(img_array, alpha=1.2, beta=-40)
        elif (retry_times == 7):
            img_array = cv2.convertScaleAbs(img_array, alpha=1.0, beta=40)
        elif (retry_times == 8):
            img_array = cv2.convertScaleAbs(img_array, alpha=1.0, beta=-40)
        result = ocr.ocr(img_array)
        return result


def get_base_information():
    # 计算窗口位置，点击属性按钮
    left, top, right, bottom, width, height = get_window_physical_rect(WINDOW_NAME)
    # OCR识别回合数
    while (1):
        try:
            remain_turns = int(get_card_name_sub([int(left + width / 80 * 5), int(top + height / 80 * 7)
                                                     , int(width / 80 * 6), int(height / 80 * 4)])[0]['text'])
            break
        except:
            pass
    print(remain_turns)
    # OCR识别血量
    while (1):
        try:
            hp = int(get_card_name_sub([int(left + width / 80 * 62), int(top + height / 80 * 15)
                                           , int(width / 80 * 7), int(height / 80 * 4)])[0]['text'])
            break
        except:
            pass
    print(hp)
    # 点击属性按钮
    left, top, right, bottom, width, height = get_window_physical_rect(WINDOW_NAME)
    pyautogui.click(left + width / 10, top + height / 10, duration=0.5)

    color_rate = [0, 0, 0]
    retry_times = 0
    for i in range(3):
        while ((color_rate[i] <= 0) | (color_rate[i] > 5000)):
            try:
                result = get_card_name_sub(
                    [int(left + width / 80 * 14) + i * int(width / 80 * 21), int(top + height / 80 * 16),
                     int(width / 80 * 16), int(height / 20)], retry_times=retry_times)
                outtext = ''
                for line in result:
                    outtext = outtext + line['text']
                # print(outtext)
                if ('%' in outtext):
                    color_rate[i] = int(outtext[:-1])
                    if (color_rate[i] > 0) & (color_rate[i] <= 5000):
                        break
            except:
                retry_times += 1
    print(color_rate)

    keywords = ["歌唱", "舞蹈", "视觉"]
    retry_num = 0
    full_stream = []
    pyautogui.moveTo(left + width / 2 + width / 10 * (random.random() - 0.5), top + height / 10 * 4, 0.2)
    pyautogui.dragTo(left + width / 2 + width / 10 * (random.random() - 0.5), top + height / 10 * 7, 0.5, button='left')

    while (1):
        result = get_card_name_sub([int(left + width / 80 * 30), int(top + height / 80 * 21),
                                    int(width / 80 * 10), int(height / 80 * 50)])
        # [3100, 600, 200, 1200]

        found_items = []
        for line in result:
            text = line['text']
            is_match, matched_keyword = find_best_match(text, keywords, max_distance=1)
            if is_match:
                found_items.append(matched_keyword)
        if len(found_items) > 0:
            if len(full_stream) == 0:
                full_stream = found_items
            else:
                max_possible_overlap = min(len(full_stream), len(found_items))
                overlap_length = 0
                for k in range(max_possible_overlap, 0, -1):
                    tail = full_stream[-k:]
                    head = found_items[:k]
                    if tail == head:
                        overlap_length = k
                        break
                new_items = found_items[overlap_length:]
                if (len(new_items) == 0):
                    retry_num += 1
                    if (retry_num == 2): break
                else:
                    retry_num = 0
                if new_items:
                    full_stream.extend(new_items)
        if (len(full_stream) == 0):
            retry_num += 1
            if (retry_num == 2): break
        height_rand = width / 5 * (random.random() - 0.5)
        pyautogui.moveTo(left + width / 2 + width / 5 * (random.random() - 0.5), top + height / 10 * 7 + height_rand,
                         0.2)
        pyautogui.dragTo(left + width / 2 + width / 5 * (random.random() - 0.5), top + height / 10 * 4 + height_rand,
                         0.5, button='left')
    pyautogui.click(left + width / 2, top + height / 10 * 9, duration=0.5)
    print(full_stream)
    return remain_turns, hp, color_rate, full_stream


def get_envi_information(keywords_cards, keywords_tools):
    left, top, right, bottom, width, height = get_window_physical_rect(WINDOW_NAME)
    pyautogui.click(left + width * 15 / 20, top + height * 37 / 40, duration=0.5)
    pyautogui.click(left + width * 18 / 20, top + height * 30 / 40, duration=0.5)

    cards_name = get_allcards_information(keywords_cards,mode=1)
    pyautogui.click(left + width * 17 / 20, top + height * 33 / 40, duration=0.5)
    tools_name = get_allcards_information(keywords_tools,mode=0)
    pyautogui.click(left + width / 2, top + height / 10 * 9, duration=0.5)
    return cards_name, tools_name


def get_allcards_information(keywords,mode=1):
    left, top, right, bottom, width, height = get_window_physical_rect(WINDOW_NAME)
    full_stream = []
    result = get_card_name_sub([int(left + width / 80 * 15), int(top + height / 80 * 63),
                                int(width / 80 * 18), int(height / 80 * 4)])
    num=int(result[0]['text'].replace('技能卡', '').replace('(', '').replace(')', ''))
    # print(num)
    n=0
    while(len(full_stream) != num):
        full_stream=[]
        retry_num = 0
        if(n>0):
            for i in range(4):
                pyautogui.moveTo(left + width / 2 + width / 5 * (random.random() - 0.5), top + height / 10 * 3,
                                 0.1)
                pyautogui.dragTo(left + width / 2 + width / 5 * (random.random() - 0.5), top + height / 10 * 7,
                                 0.2, button='left')
        while (1):
            time.sleep(0.5)
            result = get_card_name_sub([int(left + width / 80 * 21), int(top + height / 80 * 10),
                                        int(width / 80 * 40), int(height / 80 * 54)])
            found_items = []
            for line in result:
                text = line['text']
                is_match, matched_keyword = is_fuzzy_match(text, keywords, max_distance=1)
                if is_match:
                    found_items.append(matched_keyword)
            if len(found_items) > 0:
                if len(full_stream) == 0:
                    full_stream = found_items
                else:
                    max_possible_overlap = min(len(full_stream), len(found_items))
                    overlap_length = 0
                    for k in range(max_possible_overlap, 0, -1):
                        tail = full_stream[-k:]
                        head = found_items[:k]
                        if tail == head:
                            overlap_length = k
                            break
                    new_items = found_items[overlap_length:]
                    if (len(new_items) == 0):
                        retry_num += 1
                        if (retry_num == 1): break
                    else:
                        retry_num = 0
                    if new_items:
                        full_stream.extend(new_items)
            if (len(full_stream) == 0):
                retry_num += 1
                if (retry_num == 1): break
            height_rand = width / 5 * (random.random() - 0.5)
            pyautogui.moveTo(left + width / 2 + width / 5 * (random.random() - 0.5), top + height / 10 * 7 + height_rand,
                             0.2)
            pyautogui.dragTo(left + width / 2 + width / 5 * (random.random() - 0.5), top + height / 10 * 4 + height_rand,
                             1.0, button='left')
        if(mode==0):break
        print(full_stream)

        n=1
    print(f'已识别{len(full_stream)}张卡牌')
    return full_stream


def get_hand_information(keywords):
    left, top, right, bottom, width, height = get_window_physical_rect(WINDOW_NAME)
    result = get_card_name_sub([int(left + width / 80 * 3), int(top + height / 80 * 68),
                                int(width / 80 * 74), int(height / 80 * 3)])
    found_items = []
    for line in result:
        text = line['text']
        is_match, matched_keyword = find_best_match(text, keywords, max_distance=1)
        if is_match:
            found_items.append(matched_keyword)
    return found_items

def find_best_match(ocr_text, target_list, max_distance=1):
    """
    找到与ocr_text最相似的唯一目标词

    Args:
        ocr_text: OCR识别文本
        target_list: 目标词列表
        max_distance: 最大编辑距离阈值

    Returns:
        tuple: (是否找到匹配, 匹配的词或None)
    """
    best_match = None
    min_distance = float('inf')

    for target in target_list:
        # 特殊关键词优先匹配
        if ("心跳" in ocr_text and "心跳" in target) or ("夏夜" in ocr_text and "夏夜" in target):
            return True, target

        # 处理特殊对
        if (("大声" in ocr_text and "齐声" in target) or
                ("齐声" in ocr_text and "大声" in target)):
            continue

        # 计算编辑距离
        distance = Levenshtein.distance(ocr_text, target)

        # 检查是否在距离范围内，并且比当前最佳匹配更好
        if distance <= max_distance and distance < min_distance:
            min_distance = distance
            best_match = target

        # 如果精确匹配，直接返回
        if distance == 0:
            return True, target

    # 如果没有找到满足条件的最佳匹配，尝试使用子串比较
    if best_match is None:
        for target in target_list:
            # 检查子串匹配
            sub_len = max(min(len(target), len(ocr_text)), 2)
            ocr_sub = ocr_text[:sub_len]
            target_sub = target[:sub_len]

            distance1 = Levenshtein.distance(ocr_sub, target_sub)

            if distance1 <= 1 and distance1 < min_distance:
                min_distance = distance1
                best_match = target

    if best_match is not None:
        return True, best_match
    else:
        return False, None


def is_fuzzy_match(ocr_text, target_list, max_distance=1):
    # 遍历白名单中的每一个目标词
    for target in target_list:
        # 如果一个是 "ABC"，一个是 "ABC+"，has_plus 结果不同，直接跳过
        has_plus_ocr = '+' in ocr_text
        has_plus_target = '+' in target

        if (has_plus_ocr != has_plus_target) & (max_distance == 1):
            continue

        distance = Levenshtein.distance(ocr_text, target)
        if ("心跳" in ocr_text) & ("心跳" in target):
            return True, target
        if ("夏夜" in ocr_text) & ("夏夜" in target):
            return True, target
        if ("大声" in ocr_text) & ("齐声" in target):
            continue
        if ("齐声" in ocr_text) & ("大声" in target):
            continue
        # 如果距离小于等于允许的阈值（例如 1），则认为匹配
        if (max_distance == 1):
            if ((distance <= 1)):
                return True, target  # 返回匹配成功，以及匹配到的标准词
        else:
            if (distance <= 1):
                return True, target  # 返回匹配成功，以及匹配到的标准词
            else:
                distance1 = Levenshtein.distance(ocr_text[0:max(min(len(target), len(ocr_text) - 1), 2)],
                                                 target[0:max(min(len(target), len(ocr_text) - 1), 2)])
                if (distance1 <= 1):
                    return True, target

    return False, None


def load_whitelist(excel_file, sheet):
    """
    读取 Excel 第一列（跳过表头），返回列表
    """
    if not os.path.exists(excel_file):
        print(f"错误：找不到文件 {excel_file}")
        return []

    try:
        # header=0 表示第一行是表头，usecols=[0] 表示只读第一列
        # squeeze=True (或者在较新版本 pandas 中使用 [0] 索引) 将结果转为 Series
        df = pd.read_excel(excel_file, sheet_name=sheet, header=0, usecols=[0])

        # 获取第一列数据并转为列表，同时去除空白字符
        whitelist = df.iloc[:, 0].dropna().astype(str).str.strip().tolist()

        print(f"✅ 成功加载卡牌数据库，共 {len(whitelist)} 张卡牌：")
        # print(whitelist) # 调试用：打印所有关键词
        return whitelist
    except Exception as e:
        print(f"❌ 读取 Excel 失败: {e}")
        return []


def if_action():
    text=''
    while(text!='SKIP'):
        left, top, right, bottom, width, height = get_window_physical_rect(WINDOW_NAME)
        result = get_card_name_sub([int(left + width / 20 * 17), int(top + height / 40 * 25),
                                    int(width / 40 * 5), int(height / 40 * 1)])
        if(len(result) == 0):continue
        text=result[0]['text']
        time.sleep(0.5)

def main():
    # excel_path = r'../卡牌属性.xlsx'  # Excel 文件路径
    # sheet_name = '全部卡牌属性'  # 工作表名称
    # sheet_name1 = '道具'  # 工作表名称
    # cards_keywords = load_whitelist(excel_path, sheet_name)
    # tools_keywords = load_whitelist(excel_path, sheet_name1)
    # allcards,alltools=get_envi_information(cards_keywords,tools_keywords)
    # print(allcards)
    # print(alltools)
    print(get_hand_information(['心跳依旧+','聚光灯','开始的信号+','举止的基础','睡意']))

if __name__ == '__main__':
    main()



