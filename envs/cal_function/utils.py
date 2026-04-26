import numpy as np


def print_state(state, action_mask=None, chosen_action=None, short=True):
    """
    优化版打印函数：
    1. 合并核心状态。
    2. 将手牌、掩码、决策合并显示，通过颜色区分状态。
    """

    # --- 颜色定义 (ANSI 转义码) ---
    RED = '\033[91m'  # 决策动作
    BLUE = '\033[94m'  # 可执行动作
    RESET = '\033[0m'  # 重置颜色
    # 黑色/默认即为不可执行动作

    if not short:
        print("\n" + "=" * 60)
        print(f"📊 当前 GameState (回合: {state['当前回合']}/{state['最大回合']})")

    # --- 1. 核心状态 ---
    core_info = (
        f"总分: {state['得分']:<6} "
        f"可使用: {state['当前可用卡牌数']} "
        f"血量: {state['血量']}/{state['最大血量']} "
        f"元气: {state['元气']} "
        f"好调: {state['好调']} "
        f"绝好调: {state['绝好调']} "
        f"集中: {state['集中']}"
    )

    # --- 2. 手牌区 (核心修改部分) ---
    if "手牌区" in state:
        hand_cards = state["手牌区"]
        card_display_list = []

        for i, card in enumerate(hand_cards):
            # 获取卡牌名称
            card_name = card.name if hasattr(card, 'name') else str(card)

            # 对应的手牌动作索引 (手牌索引 i 对应 动作索引 i + 1)
            action_idx = i + 1

            # 判断状态
            is_chosen = (chosen_action == action_idx)
            is_valid = (action_mask is not None and action_mask[action_idx] == 1)  # 假设 mask 中 1 为 True

            # 应用颜色
            if is_chosen:
                # 决策：红字 (加粗)
                display_text = f"{RED}👉 {card_name} (决策){RESET}"
            elif is_valid:
                # 可执行：蓝字
                display_text = f"{BLUE}{card_name}{RESET}"
            else:
                # 不可执行：黑字/默认 (可以加个灰色或者置灰标记，这里保持默认)
                display_text = f"{card_name}"

            card_display_list.append(display_text)

        display_text = ", ".join(card_display_list) if card_display_list else "空"
        print(f"📈 {core_info} 🃏 手牌区: [{display_text}]")

    # --- 3. 其他区域 (保留原有逻辑，略作精简) ---
    if not short:
        card_zones = ["保留区", "弃牌区", "牌山区"]
        for zone in card_zones:
            if zone in state:
                names = [card.name if hasattr(card, 'name') else str(card) for card in state[zone]]
                display_text = ", ".join(names) if names else "空"
                print(f"🃏 {zone}: [{display_text}]")

        other_zones = ["移除区", "道具", "场地效果"]
        other_line = ""
        for zone in other_zones:
            if zone in state:
                val = state[zone]
                if isinstance(val, list):
                    names = [card.name if hasattr(card, 'name') else str(card) for card in val]
                    other_line += f"{zone}:{names} | "
                else:
                    other_line += f"{zone}:{val} | "
        if other_line:
            print(f"📦 {other_line}")

        rate_info = (
            f"基础倍率: {state['基础倍率']:.2f} "
            f"(歌:{state['基础倍率歌唱']:.2f}, 舞:{state['基础倍率舞蹈']:.2f}, 视:{state['基础倍率视觉']:.2f})"
        )
        print(f"⚙️ {rate_info}")

        if state.get("技能卡追加发动"):
            print(f"⚡ 技能追加: {[s for s in state['技能卡追加发动']]}")

        print("=" * 60 + "\n")


# ==========================================
# 主循环调用部分
# ==========================================

