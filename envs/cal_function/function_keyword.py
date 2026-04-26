import math
import random
from typing import List, Dict
from .get_cards import handle_draward
from .define_card import Card
from .function_cal import cal_score

def haotiao_to_value(value_haotiao,rate):
    #计算将好调值转换为基础分数
    score=value_haotiao*rate/100
    return math.ceil(score)
def decide_if_field(state):
    # 触发回合开始场地效果
    for i in range(len(state["场地效果"]) - 1, -1, -1):
        card = state["场地效果"][i]
        if int(card.name.split("回合")[1]) == state["当前回合"]:
            if card.can_pay_cost(state):
                # print(f"触发场地：{card.name}")
                state = card.execute(state, handle_keyword)
            else:
                # print(f"未触发场地：{card.name}")
                pass
            state["场地效果"].pop(i)
    return state

def decide_if_tool(state):
    # 触发回合开始道具效果
    for i in range(len(state["道具"]) - 1, -1, -1):
        card = state["道具"][i]
        if card.can_pay_cost(state):
            # print(f"触发道具：{card.name}")
            state = card.execute(state, handle_keyword)
            if card.reusable != "是":
                if card.reusable == "1":
                    state["道具"].pop(i)  # 安全地删除，不影响后续遍历
                else:
                    card.reusable = "%d" % (int(card.reusable) - 1)
    return state

def move_mianqi_cards(state: Dict[str, List[Card]], n: int) -> int:
    """
    从"牌山区"和"弃牌区"中随机移除总计n张name为"眠气"的卡，移动到"移除区"。
    返回实际移动的卡牌数量。
    """
    mianqi_cards = []

    # 收集所有"眠气"卡（来自牌山区和弃牌区）
    for zone in ["牌山区", "弃牌区"]:
        for card in state[zone]:
            if card.name == "睡意":
                mianqi_cards.append((zone, card))

    # 随机打乱，确保随机性
    random.shuffle(mianqi_cards)

    # 最多移动 n 张，但不能超过实际数量
    to_move = mianqi_cards[:n]

    # 从原区域移除，并加入移除区
    for zone, card in to_move:
        state[zone].remove(card)  # 注意：remove 会遍历列表，若性能敏感可优化
        state["移除区"].append(card)

    return len(to_move)


def move_ssr_to_front(state: Dict[str, List[Card]], n: int) -> int:
    """
    从"牌山区"和"弃牌区"中随机抽取总计n张card_rare为"SSR"的卡，
    移动到"牌山区"的最前面（插入到索引0），返回实际移动的卡牌数量。
    """
    ssr_cards = []

    # 收集所有SSR卡（来自牌山区和弃牌区），记录来源区域和卡牌
    for zone in ["牌山区", "弃牌区"]:
        for card in state[zone]:
            if card.card_rare == "SSR":
                ssr_cards.append((zone, card))

    # 随机打乱，确保随机抽取
    random.shuffle(ssr_cards)

    # 最多取 n 张
    to_move = ssr_cards[:n]

    # 先将要移动的卡从原区域移除
    for zone, card in to_move:
        state[zone].remove(card)  # 移除原位置的卡

    # 将选中的卡插入到"牌山区"的最前面（逆序插入以保持随机顺序）
    # 因为我们要插入到索引0，所以倒序插入，保证最终顺序是 to_move 的顺序
    for _, card in reversed(to_move):
        state["牌山区"].insert(0, card)

    return len(to_move)

def handle_keyword_0jz(kw_type, val1, val2, state,name=""):
    state1=state.copy()
    state1['集中']=0
    if "增加得分" in kw_type:
        score_base = 0
        ultra_jizhong = 100
        ultra_haotiao = 100
        if kw_type == "增加得分":
            score_base = val1
        if kw_type == "增加得分（好调倍率生效）":
            score_base = val1
            ultra_haotiao = val2
        if kw_type =="增加得分（集中倍率生效）":
            score_base = val1
            ultra_jizhong=val2
        if kw_type == "基于好调增加得分":
            score_base = haotiao_to_value(state["好调"], rate=val1)
        add_score = cal_score(score_base, ultra_jizhong, ultra_haotiao, state)
        state1['得分'] += add_score
        return state1
    else:
        return state1

def handle_keyword_0ht(kw_type, val1, val2, state,name=""):
    state1=state.copy()
    state1['好调']=0
    if "增加得分" in kw_type:
        score_base = 0
        ultra_jizhong = 100
        ultra_haotiao = 100
        if kw_type == "增加得分":
            score_base = val1
        if kw_type == "增加得分（好调倍率生效）":
            score_base = val1
            ultra_haotiao = val2
        if kw_type =="增加得分（集中倍率生效）":
            score_base = val1
            ultra_jizhong=val2
        if kw_type == "基于好调增加得分":
            score_base = haotiao_to_value(state["好调"], rate=val1)
        add_score = cal_score(score_base, ultra_jizhong, ultra_haotiao, state)
        state1['得分']+=add_score
        return state1
    else:
        return state1

def handle_keyword(kw_type, val1, val2, state,name=""):
    if "增加得分" in kw_type:
        score_base = 0
        ultra_jizhong = 100
        ultra_haotiao = 100
        if kw_type == "增加得分":
            score_base = val1
        if kw_type == "增加得分（好调倍率生效）":
            score_base = val1
            ultra_haotiao = val2
        if kw_type =="增加得分（集中倍率生效）":
            score_base = val1
            ultra_jizhong=val2
        if kw_type == "基于好调增加得分":
            score_base = haotiao_to_value(state["好调"], rate=val1)
        add_score = cal_score(score_base, ultra_jizhong, ultra_haotiao, state)
        # print(f"得分{add_score}")
        state["得分"] = state["得分"] + add_score
    if kw_type == "清空好调":
        state["好调"] = 0
    if ["低下状态无效", 1] in state["使用卡牌buff"]:
        if (kw_type == "元气增加无效n回合") | (kw_type == "增加体力增加回合"):
            state["使用卡牌buff"].remove(["低下状态无效", 1])
            return state
    if kw_type == "元气增加无效n回合":
        state["元气增加无效回合"] = state["元气增加无效回合"] + val1
    if kw_type == "增加体力减少回合":
        state["体力减少回合"] = state["体力减少回合"] + val1
    if kw_type == "增加体力增加回合":
        state["体力增加回合"] = state["体力增加回合"] + val1
    if kw_type == "削减消耗体力":
        state["削减消耗体力"] = state["削减消耗体力"] + val1


    if kw_type == "增加好调倍率的集中":
        state["集中"] = state["集中"] + math.ceil(
            state["好调"] * val1 * state["集中提升比例列表"][state["当前回合"]] / 100)
    if kw_type == "增加集中":
        state["集中"] = state["集中"] + math.ceil(val1 * state["集中提升比例列表"][state["当前回合"]] / 100)
    if kw_type == "增加好调":
        state["好调"] = state["好调"] + val1
    if kw_type == "增加绝好调":
        state["绝好调"] = state["绝好调"] + val1
    if kw_type == "增加得分上升量":
        for i in range(state["当前回合"], len(state["得分上升量"])):
            state["得分上升量"][i] = state["得分上升量"][i] + val1
    if kw_type == "n回合内增加得分上升量":
        for i in range(state["当前回合"], state["当前回合"] + val1 + 1):
            state["得分上升量"][i] = state["得分上升量"][i] + val2
    if kw_type == "增加n回合集中提升比例":
        for i in range(state["当前回合"], state["当前回合"] + val1 + 1):
            state["集中提升比例列表"][i] = state["集中提升比例列表"][i] + val2
    if (kw_type == "增加元气") & (state["元气增加无效回合"] == 0):
        state["元气"] = state["元气"] + val1

    if kw_type == "降低集中":
        state["集中"] = max(state["集中"] - val1, 0)
    if kw_type == "降低好调":
        state["好调"] = max(state["好调"] - val1, 0)

    if kw_type == "降低血量":
        state["血量"] = max(state["血量"] - val1, 0)
    if kw_type == "技能卡使用数追加":
        state["当前可用卡牌数"] = state["当前可用卡牌数"] + 1
    if kw_type == "使用的下n张常规卡再发动n次":
        for i in range(val2):
            state["技能卡追加发动"].append(val1)
    if kw_type == "n回合后抽卡":
        state["抽卡数量列表"][state["当前回合"] + val1] = min(state["抽卡数量列表"][state["当前回合"] + val1] + val2, 5)
    if kw_type == "n回合后技能卡使用数追加":
        state["技能卡可使用数"][state["当前回合"] + val1] = state["技能卡可使用数"][state["当前回合"] + val1] + val2


    if kw_type=="以后攻击卡使用增加集中":
        state["使用卡牌buff"].append(["以后攻击卡使用增加集中",val1])
    if kw_type == "以后攻击卡使用增加固定元气":
        state["使用卡牌buff"].append(["攻击卡使用增加固定元气", val1])
    if kw_type == "以后攻击卡使用增加分数":
        state["使用卡牌buff"].append(["以后攻击卡使用增加分数", val1])
    if kw_type == "以后使用n张卡得分":
        state["使用卡牌buff"].append(["以后使用n张卡得分", val2, val1, 0])
    if kw_type=="以后好调20以下每使用2次技能卡打分a（集中b倍生效）好调减少3":#val1 分值val2 倍率
        state["使用卡牌buff"].append(["以后好调20以下每使用2次技能卡打分a（集中b倍生效）好调减少3", val1, val2, 0])
    if kw_type == "追加迈向广阔的未来+":
        state["使用卡牌buff"].append(["迈向广阔的未来+", val1])
    if kw_type == "追加迈向广阔的未来":
        state["使用卡牌buff"].append(["迈向广阔的未来", val1])

    if kw_type == "增加回合结束集中增加量":
        state["回合结束buff"].append(["回合结束增加集中量", val1])
    if kw_type=="以后回合结束集中在3以上增加集中":
        state["回合结束buff"].append(["以后回合结束集中在3以上增加集中", val1])
    if kw_type == "增加回合结束得分量":
        state["回合结束buff"].append(["回合结束得分量", val1])

    if kw_type=="增加n回合集中打分提升比例":
        state["当前回合集中打分比例"]+=val2
        state["回合开始buff"].append(["增加n回合集中打分提升比例", val2, val1, 0])


    if kw_type == "n回合后增加集中":
        state["回合开始buff"].append(["n回合后增加集中", val2, val1, 0])
    if kw_type == "n回合后增加分数":
        state["回合开始buff"].append(["n回合后增加分数", val2, val1, 0])
    if kw_type == "n回合后增加分数（好调2倍生效）":
        state["回合开始buff"].append(["n回合后增加分数（好调2倍生效）", val2, val1, 0])
    if kw_type=="低下状态无效":
        for i in range(val1):
            state["使用卡牌buff"].append(["低下状态无效", 1])

    if kw_type == "牌堆或弃牌睡意移除":
        move_mianqi_cards(state, val1)
    if kw_type == "牌堆或弃牌n张SSR向上移动":
        move_ssr_to_front(state, val1)

    if kw_type =="眠气生成":
        card=Card(name="睡意",card_type="干扰",card_rare="T",reusable="否",upgrade_level=0,
                                    cost_type="元气",cost_value=0,extra_cost_type="无",extra_cost_value=0,keywords=[])
        state["牌山区"].append(card)
        state["全部卡牌"].append(card)
    if kw_type=="技能卡抽取":
        num_to_draw=min(val1,5-len(state['手牌区']))
        if len(state["牌山区"]) < num_to_draw:
            state["牌山区"].extend(state["弃牌区"])
            state["弃牌区"].clear()
        if not state["实机模式"]:
            add_card, state["牌山区"] = handle_draward(state["牌山区"], True,num_to_draw)
            state["手牌区"].extend(add_card)
        else:
            state['抽卡标识'] = 1

    if kw_type=="变更全部手牌":
        num_to_draw=len(state['手牌区'])
        state["弃牌区"].extend(state["手牌区"])
        state["手牌区"].clear()
        if len(state["牌山区"]) < num_to_draw:
            state["牌山区"].extend(state["弃牌区"])
            state["弃牌区"].clear()
        if not state["实机模式"]:
            state["手牌区"], state["牌山区"] = handle_draward(state["牌山区"], True,num_to_draw)
        else:
            state['抽卡标识'] = 1

    if state["好调"] == 0:
        state["好调达0标识"] = 1
    if state["绝好调"] == 0:
        state["绝好调达0标识"] = 1
    if state["元气增加无效回合"] == 0:
        state["元气增加无效回合达0标识"] = 1

    return state