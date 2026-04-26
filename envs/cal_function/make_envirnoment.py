import random
import numpy as np
import sys
from .define_card import load_cards_from_excel
from .load_data import load_keyword_config
from .get_cards import random_get_start_cards, cal_remain_elements, handle_draward

CARDS, _, _ = load_cards_from_excel("../卡牌属性.xlsx", "全部卡牌属性")
_, TOOLS, FIELDS = load_cards_from_excel("../卡牌属性.xlsx", "道具")
# 全局加载一次
KEYWORD_CONFIG = load_keyword_config("../卡牌属性.xlsx")


def reset_game_env(seed=1, random_turns=0):
    random.seed(seed)

    card_namelist_haotiao = []
    card_namelist_jizhong = []
    card_namelist_juehaotiao = []
    card_namelist_fuyonggongji = []
    card_namelist_feifuyonggongji = []
    card_namelist_teshu = []
    for card in CARDS:
        card_element = card.cal_elements()
        if card_element['好调'] > 0:
            card_namelist_haotiao.append(card.name)
        if card_element['集中'] > 0:
            card_namelist_jizhong.append(card.name)
        if card_element['绝好调'] > 0:
            card_namelist_juehaotiao.append(card.name)
        if card_element['特殊'] > 0:
            card_namelist_teshu.append(card.name)
        if (card.reusable == "是") & (card.card_type == "攻击"):
            card_namelist_fuyonggongji.append(card.name)
        if (card.reusable == "否") & (card.card_type == "攻击"):
            card_namelist_feifuyonggongji.append(card.name)
    cards1 = [card for card in CARDS if card.name in card_namelist_juehaotiao]
    cards2 = [card for card in CARDS if card.name in card_namelist_haotiao]
    cards3 = [card for card in CARDS if card.name in card_namelist_jizhong]
    cards4 = [card for card in CARDS if card.name in card_namelist_fuyonggongji]
    cards5 = [card for card in CARDS if card.name in card_namelist_feifuyonggongji]
    cards6 = [card for card in CARDS if card.name in card_namelist_teshu]

    tools = random.sample(TOOLS, 3)
    if random_turns == 0:
        initial_remaining_turns = 12
        initial_cards = random_get_start_cards(cards1, cards2, cards3, cards4, cards5, cards6,
                                               [1, 5, 3, 1, 2, 2])
    else:
        random_seed = random.randint(0, 1)
        initial_remaining_turns = 12 + random_seed * 4
        initial_cards = random_get_start_cards(cards1, cards2, cards3, cards4, cards5, cards6,
                                               [random_seed + 1, random_seed + 5, random_seed + 3,
                                                random_seed + 1, random_seed + 2, random_seed + 2])
    max_hp = random.randint(30, 45)
    max_turns = initial_remaining_turns + 10
    # 随机基础倍率
    base_multiplier_red = random.uniform(0.0, 50.0)
    base_multiplier_blue = random.uniform(0.0, 50.0)
    base_multiplier_yellow = random.uniform(0.0, 50.0)
    base_multiplier_list = [random.choice(['歌唱', '舞蹈', '视觉']) for _ in range(initial_remaining_turns)]
    first_attr = base_multiplier_list[0]
    if first_attr == '歌唱':
        singing_turn, dancing_turn, visual_turn = 1, 0, 0
        initial_base_multiplier = base_multiplier_red
    elif first_attr == '舞蹈':
        singing_turn, dancing_turn, visual_turn = 0, 1, 0
        initial_base_multiplier = base_multiplier_blue
    else:  # '视觉'
        singing_turn, dancing_turn, visual_turn = 0, 0, 1
        initial_base_multiplier = base_multiplier_yellow

    # 生成其他随回合变化的列表
    list_length = initial_remaining_turns + 20
    draw_count_list = [3 for _ in range(list_length)]
    score_increase_list = [100 for _ in range(list_length)]
    skill_card_usable_list = [1 for _ in range(list_length)]
    concentration_boost_list = [100 for _ in range(list_length)]

    state = {"得分": 0, "血量": max_hp, "最大血量": max_hp, "元气": 0, "干扰": 0, "好调": 0, "剩余好调": 0, "集中": 0,
             "剩余集中": 0, "绝好调": 0, "剩余绝好调": 0, "当前回合": 0, "剩余回合": initial_remaining_turns,
             "最大回合": max_turns, "歌唱回合": singing_turn, "舞蹈回合": dancing_turn, "视觉回合": visual_turn,
             "当前可用卡牌数": 1, "元气增加无效回合": 0, "技能卡追加发动": [], "体力减少回合": 0, "体力增加回合": 0,
             "削减消耗体力": 0, "基础倍率歌唱": base_multiplier_red, "基础倍率舞蹈": base_multiplier_blue,
             "基础倍率视觉": base_multiplier_yellow, "基础倍率": initial_base_multiplier,
             "基础倍率列表": base_multiplier_list, "好调达0标识": 1, "绝好调达0标识": 1, "元气增加无效回合达0标识": 1,
             "体力减少回合达0标识": 1, "体力增加回合达0标识": 1, "抽卡数量列表": draw_count_list,
             "得分上升量": score_increase_list, "技能卡可使用数": skill_card_usable_list,
             "集中提升比例列表": concentration_boost_list, "当前回合集中打分比例": 0, "回合开始buff": [],
             "使用卡牌buff": [], "瞬时状态buff": [], "回合结束buff": [],
             "手牌区": (handle_draward(initial_cards, True, 3))[0],
             "牌山区": (handle_draward(initial_cards, True, 3))[1], "弃牌区": [], "移除区": [], "保留区": [],
             "道具": tools, "场地效果": FIELDS, "全部卡牌": sorted(initial_cards, key=lambda card: card.name),
             "实机模式": False, "抽卡标识": 2}
    return state


def get_state_obs(state):
    # --- 1. 全局状态向量 19---
    state = cal_remain_elements(state)
    global_features = [state["血量"] / state["最大血量"], state["元气"] / 500.0, state["好调"] / 100.0,
                       state["集中"] / 100.0, state["绝好调"] / 30.0, state["剩余好调"] / 100.0,
                       state["剩余集中"] / 100.0, state["剩余绝好调"] / 30.0, state["干扰"] / 10.0,
                       state["剩余回合"] / state["最大回合"], state["当前可用卡牌数"] / 5.0]
    next_trigger_intensity = state["技能卡追加发动"][0] if len(state["技能卡追加发动"]) > 0 else 0
    global_features.append(next_trigger_intensity / 5.0)  # 假设最大追加5次
    global_features.append(len(state["技能卡追加发动"]) / 2.0)
    # D. 倍率信息 维度13
    global_features.append(state["基础倍率"] / 50.0)
    # 简单编码未来颜色 (歌唱舞蹈视觉各占1位)
    future_colors = state["基础倍率列表"][state["当前回合"]: state["当前回合"] + 3]
    i = -1
    for i, colors in enumerate(future_colors):
        if colors == '歌唱':
            global_features.extend([1.0, 0.0, 0.0, state["基础倍率歌唱"] / 40.0])
        if colors == '舞蹈':
            global_features.extend([0.0, 1.0, 0.0, state["基础倍率舞蹈"] / 40.0])
        if colors == '视觉':
            global_features.extend([0.0, 0.0, 1.0, state["基础倍率视觉"] / 40.0])
    for n in range(i + 1, 3):
        global_features.extend([0.0, 0.0, 0.0, 0.0])

    hand_sparse_ids = []

    max_hand_size = 5
    # E. 手牌特征 稠密维度5*22 稀疏维度编码后5*16
    for i in range(max_hand_size):
        if i < len(state["手牌区"]):
            card = state["手牌区"][i]
            dense_feat, sparse_ids = encode_card(card, state)
            global_features.extend(dense_feat)
            hand_sparse_ids.extend(sparse_ids)
            card.potential_value = sum(dense_feat[-6:])
        else:
            global_features.extend([0] * 22)
            hand_sparse_ids.extend([0] * 6)

    # 牌库信息
    allcard_dense_features = []
    allcard_sparse_ids = []

    # F. 全部卡牌特征和位置 24*3
    regions_config = [
        ('手牌区', 0),
        ('牌山区', 1),
        ('弃牌区', 2),
        ('移除区', 3),
        ('保留区', 4)
    ]
    card_count_tracker = {}

    for i in range(40):
        if i < len(state['全部卡牌']):
            card = state['全部卡牌'][i]
            dense_feat, sparse_ids = encode_card(card, state)
            allcard_dense_features.extend(dense_feat)
            allcard_sparse_ids.extend(sparse_ids)
            # 2. 确定这张牌是同名卡中的第几张
            current_index = card_count_tracker.get(card, 0)
            card_count_tracker[card] = current_index + 1
            # 3. 依次查询位置
            location_value = 3  # 默认给个值，比如找不到就默认为保留区或最大值
            for region_key, value in regions_config:
                region_list = state.get(region_key, [])
                count_in_this_region = region_list.count(card)
                if count_in_this_region > current_index:
                    location_value = value
                    break
            location_list = [0 for i in range(5)]
            location_list[location_value] = 1
            allcard_dense_features.extend(location_list)

        else:
            allcard_dense_features.extend([0] * 27)
            allcard_sparse_ids.extend([0] * 6)
            # --- 4. 组装返回值 ---
            # 稠密部分
            global_dense_features = np.array(global_features, dtype=np.float32)
            allcard_dense_vector = np.array(allcard_dense_features, dtype=np.float32)

            # 稀疏部分 (转为 int64)
            hand_sparse_vector = np.array(hand_sparse_ids, dtype=np.int64)
            allcard_sparse_vector = np.array(allcard_sparse_ids, dtype=np.int64)

    return {
        "dense_obs": global_dense_features,
        "hand_sparse_obs": hand_sparse_vector,
        "allcard_dense_obs": allcard_dense_vector,
        "allcard_sparse_obs": allcard_sparse_vector
    }


def encode_card(card, state):
    # 将 Card 对象转换为特征向量
    # 稠密维度 16+6*1
    # 稀疏维度 6*1→6*16
    dense_feat = []
    # --- 1. 卡牌类型  ---
    # 类别：攻击, 辅助, 道具, 场地, 干扰 (共5类)
    type_map = {"攻击": 0, "辅助": 1, "干扰": 2, "道具": 3, "场地": 4}
    type_onehot = [0] * 5
    type_onehot[type_map[card.card_type]] = 1.0
    dense_feat.extend(type_onehot)
    # --- 2. 费用类型  ---
    # 类别：元气, 血量, 好调, 集中, 绝好调, 回合类 (共6类)
    cost_map = {"元气": 0, "血量": 1, "好调": 2, "集中": 3, "绝好调": 4, "无": 5, "歌唱回合": 5, "舞蹈回合": 5,
                "视觉回合": 5, "当前回合": 5}
    cost_onehot = [0] * 6
    cost_onehot[cost_map[card.extra_cost_type]] = 1.0
    dense_feat.extend(cost_onehot)

    # --- 3. 费用数值  ---
    dense_feat.append(card.cost_value / 20.0)

    # --- 4. 复用性  ---
    # "是", "1", "否"
    reuse_map = {"是": 0, "1": 1, "否": 2}
    reuse_onehot = [0] * 3
    reuse_onehot[reuse_map[card.reusable]] = 1.0
    dense_feat.extend(reuse_onehot)

    # --- 5. 是否可用 (0.0/1.0) ---
    dense_feat.append(1.0 if card.can_pay_cost(state) else 0.0)

    sparse_ids = []
    keyword_slots = 6
    for j in range(keyword_slots):
        if j < len(card.keywords):
            kw = card.keywords[j]
            kw_config = KEYWORD_CONFIG.get(kw.keyword_type, None)
            if kw_config:
                category_idx = kw_config['ID']
                calc_val = calculate_keyword_value(kw.keyword_type, kw.value1, kw.value2)
                dense_feat.append(calc_val)
            else:
                category_idx = 0
                dense_feat.append(0.0)
            sparse_ids.append(category_idx)
        else:
            sparse_ids.append(0)  # 0 代表空槽位
            dense_feat.append(0.0)
    return dense_feat, sparse_ids


def calculate_keyword_value(kw_type, value1, value2):
    """
    根据配置表动态计算词条价值
    """
    # 如果 Excel 中没有这个词条，返回默认值 0
    if kw_type not in KEYWORD_CONFIG:
        return 0.0

    config = KEYWORD_CONFIG[kw_type]

    # 获取倍率
    r1 = config['r1']
    r2 = config['r2']
    formula = config['formula']

    # 定义变量 a 和 b
    a = value1 * r1
    b = value2 * r2

    # 安全地执行公式 (eval 仅用于受控的 Excel 内容)
    try:
        # 例如公式 "(a+1)*b" -> (10+1)*0.001
        value = eval(formula)
        return float(value)
    except Exception as e:
        print(f"Error calculating value for {kw_type}: {e}")
        return 0.0


def get_action_mask(state):
    # 返回一个布尔数组，指示哪些动作是合法的
    max_hand_size = 5
    mask = np.zeros(max_hand_size + 1, dtype=np.int8)
    mask[0] = 1
    for i, card in enumerate(state["手牌区"]):
        if card.can_pay_cost(state):
            mask[i + 1] = 1
    return mask
