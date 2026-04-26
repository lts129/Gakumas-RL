import math
from .function_cal import cal_score
from .function_keyword import handle_keyword


def handle_usecard(state, card):
    for buff in state["使用卡牌buff"]:
        buff_name=""
        buff_value=0
        if len(buff) == 2:
            buff_name, buff_value = buff[0], buff[1]
        if len(buff) == 3:
            buff_name, buff_count, buff_nowcount = buff[0], buff[1], buff[2]
        if len(buff) == 4:
            buff_name, buff_value, buff_count, buff_nowcount = buff[0], buff[1], buff[2], buff[3]



        if buff_name == "以后攻击卡使用增加分数":
            if card.card_type == "攻击":
                add_score = cal_score(buff_value, 100, 100, state)
                # print(f"得分{add_score}")
                state["得分"] = state["得分"] + add_score
        if buff_name == "以后攻击卡使用增加集中":
            if card.card_type == "攻击":
                state["集中"] = state["集中"] + math.ceil(buff_value * state["集中提升比例列表"][state["当前回合"]] / 100)
        if buff_name == "以后好调20以下每使用2次技能卡打分a（集中b倍生效）好调减少3":
            if state["好调"]<20:
                buff[3] += 1
                if buff[3]%2==0:
                    add_score = cal_score(buff_value, 100, 100*buff[2], state)
                    state["得分"] = state["得分"] + add_score
                    state["好调"]=max(state["好调"]-3,0)
        if buff_name == "以后使用n张卡得分":
            buff[3] += 1
            if buff[3] == buff[2]:
                add_score = cal_score(buff_value, 100, 100, state)
                # print(f"得分{add_score}")
                state["得分"] = state["得分"] + add_score
                buff[3] = 0

    return state

def handle_usecard_back(state, card):
    for buff in state["使用卡牌buff"]:
        buff_name=""
        buff_value=0
        if len(buff) == 2:
            buff_name, buff_value = buff[0], buff[1]
        if len(buff) == 3:
            buff_name, buff_count, buff_nowcount = buff[0], buff[1], buff[2]
        if len(buff) == 4:
            buff_name, buff_value, buff_count, buff_nowcount = buff[0], buff[1], buff[2], buff[3]
        if buff_name == "攻击卡使用增加固定元气":
            if card.card_type == "攻击":
                state["元气"] += buff_value
        if buff_name == "迈向广阔的未来+":
            if (card.cost_type != "元气") & (card.cost_type != "血量"):

                if (state["好调"] >= 3)&(card.cost_value>0):
                    # print("触发迈向广阔的未来")
                    state = handle_keyword("降低好调", 1, 0, state)
                    state = handle_keyword("增加集中", 2, 0, state)
                    state = handle_keyword("n回合后抽卡", 1, 2, state)


    return state