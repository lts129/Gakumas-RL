import random
from typing import List, Tuple
from .define_card import Card


def random_get_start_cards(cards1, cards2, cards3, cards4, cards5, cards6, sample_list):
    cardsinitial_cards = random.sample(cards1, sample_list[0])
    cardsinitial_cards2 = random.sample(cards2, sample_list[1])
    cardsinitial_cards3 = random.sample(cards3, sample_list[2])
    cardsinitial_cards4 = random.sample(cards4, sample_list[3])
    cardsinitial_cards5 = random.sample(cards5, sample_list[4])
    cardsinitial_cards6 = random.sample(cards6, sample_list[5])
    cardsinitial_cards.extend(cardsinitial_cards2)
    cardsinitial_cards.extend(cardsinitial_cards3)
    cardsinitial_cards.extend(cardsinitial_cards4)
    cardsinitial_cards.extend(cardsinitial_cards5)
    cardsinitial_cards.extend(cardsinitial_cards6)
    return cardsinitial_cards

def cal_remain_elements(state):
    state['剩余好调'] = 0
    state['剩余集中'] = 0
    state['剩余绝好调'] = 0
    state['干扰'] = 0
    for card in state['牌山区'] + state['手牌区'] + state['弃牌区']:
        card_element = card.cal_elements()
        if card_element['好调'] > 0:
            state['剩余好调'] += card_element['好调']
        if card_element['集中'] > 0:
            state['剩余集中'] += card_element['集中']
        if card_element['绝好调'] > 0:
            state['剩余绝好调'] += card_element['绝好调']
        if card.name == "睡意":
            state["干扰"] += 1
    return state

def handle_draward(cards: List[Card], if_auto: bool, draw_num: int = 3) -> Tuple[List[Card], List[Card]]:
    """
    抽卡函数。

    参数:
        cards (List[Card]): 完整的卡牌库列表。
        if_auto (bool): 是否自动模式。True为自动随机，False为手动选择。

    返回:
        Tuple[List[Card], List[Card]]: 第一个列表是手牌(hand)，第二个列表是牌山(deck)。
    """
    # 为了不影响原始卡牌库，我们使用副本进行操作
    card_pool = cards.copy()
    if draw_num >= len(card_pool):
        hand = card_pool
        deck = []
        return hand, deck

    # print("=== 游戏开始初始化 ===")

    if if_auto:
        # print("【自动模式】正在随机抽取手牌...")

        # 确定抽取数量（最多3张，或者卡池总数）
        num_to_draw = min(draw_num, len(card_pool))

        # 随机抽选
        hand = random.sample(card_pool, num_to_draw)

        # 剩余的作为牌山
        # 这里通过检查ID来移除已抽卡牌（因为Card对象是引用，直接用集合差集可能会报错，用ID判断更稳妥）
        deck = [card for card in card_pool if card not in hand]

        # print(f"自动抽牌完成！获得 {num_to_draw} 张手牌。")

    else:
        print("【手动模式】请选择你的手牌（输入对应的序号）：")

        # 打印所有卡牌供选择
        for idx, card in enumerate(card_pool):
            print(f"{idx + 1}. {card.name} ({card.card_type})")

        selected_indices = set()  # 使用集合防止重复选择

        while len(selected_indices) < draw_num:
            # 提示信息
            user_input = input(
                f"\n请输入 {draw_num} 张卡牌的序号: ").strip().split(',')

            # 输入合法性检查
            try:
                for num in user_input:
                    choice = int(num)
                    max_index = len(card_pool)

                    # 检查范围
                    if choice < 1 or choice > max_index:
                        print(f"❌ 错误：请输入 1 到 {max_index} 之间的数字！")
                        continue

                    # 检查是否已选
                    if choice in selected_indices:
                        print("❌ 错误：存在重复卡")
                        continue

                    # 如果通过检查，加入已选集合
                    selected_indices.add(choice)
                    print(f"✅ 成功选择：{card_pool[choice - 1].name}")

            except ValueError:
                print("❌ 错误：请输入有效的数字！")

        # 根据用户选择构建手牌和牌山
        # 注意：列表索引从0开始，用户输入从1开始，所以是 choice - 1
        hand = [card_pool[i - 1] for i in selected_indices]
        deck = [card for card in card_pool if card_pool.index(card) + 1 not in selected_indices]

    # print("-" * 40)
    return hand, deck