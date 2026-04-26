import math
from .function_cal import cal_score




def handle_nextturnbuff(state):
    for buff_name,buff_value in state["回合结束buff"]:
        if buff_name== "回合结束增加集中量":
            state["集中"] = state["集中"] + math.ceil(buff_value * state["集中提升比例列表"][state["当前回合"]] / 100)
        if buff_name=="以后回合结束集中在3以上增加集中":
            if state["集中"]>=3:
                state["集中"] = state["集中"] + math.ceil(buff_value * state["集中提升比例列表"][state["当前回合"]] / 100)
        if buff_name=="回合结束得分量":
            state["得分"]+=cal_score(buff_value, 100, 100, state)
    return state


def handle_nextturn_ultra1(game_state):
    if game_state["当前回合"] < len(game_state["基础倍率列表"]):
        game_state["基础倍率"] = game_state["基础倍率" + game_state["基础倍率列表"][game_state["当前回合"]]]
        if game_state["基础倍率列表"][game_state["当前回合"]] == "歌唱":
            game_state["歌唱回合"] = 1
            game_state["舞蹈回合"] = 0
            game_state["视觉回合"] = 0
        if game_state["基础倍率列表"][game_state["当前回合"]] == "舞蹈":
            game_state["歌唱回合"] = 0
            game_state["舞蹈回合"] = 1
            game_state["视觉回合"] = 0
        if game_state["基础倍率列表"][game_state["当前回合"]] == "视觉":
            game_state["歌唱回合"] = 0
            game_state["舞蹈回合"] = 0
            game_state["视觉回合"] = 1
    else:
        game_state["基础倍率"] = game_state["基础倍率" + game_state["基础倍率列表"][-1]]
        if game_state["基础倍率列表"][-1] == "歌唱":
            game_state["歌唱回合"] = 1
            game_state["舞蹈回合"] = 0
            game_state["视觉回合"] = 0
        if game_state["基础倍率列表"][-1] == "舞蹈":
            game_state["歌唱回合"] = 0
            game_state["舞蹈回合"] = 1
            game_state["视觉回合"] = 0
        if game_state["基础倍率列表"][-1] == "视觉":
            game_state["歌唱回合"] = 0
            game_state["舞蹈回合"] = 0
            game_state["视觉回合"] = 1
    return game_state


def handle_nextturn_ultra2(game_state, name_list):
    '''
    针对回合结束递减的属性，如果本回合数值达到过零，就不会触发递减
    :param game_state:
    :param name_list:
    :return:
    '''

    if (game_state[name_list[1]] == 0) & (game_state[name_list[0]] > 0):
        game_state[name_list[0]] -= 1
    if game_state[name_list[0]] > 0:
        game_state[name_list[1]] = 0
    if game_state[name_list[0]] == 0:
        game_state[name_list[1]] = 1
    return game_state


def handle_nextturn(game_state):
    game_state=handle_nextturnbuff(game_state)

    game_state["当前回合"] += 1
    game_state["剩余回合"] -= 1
    game_state = handle_nextturn_ultra1(game_state)

    # 处理回合结束减少量
    game_state = handle_nextturn_ultra2(game_state, ["好调", "好调达0标识"])
    game_state = handle_nextturn_ultra2(game_state, ["绝好调", "绝好调达0标识"])
    game_state = handle_nextturn_ultra2(game_state, ["元气增加无效回合", "元气增加无效回合达0标识"])
    game_state = handle_nextturn_ultra2(game_state, ["体力减少回合", "体力减少回合达0标识"])
    game_state = handle_nextturn_ultra2(game_state, ["体力增加回合", "体力增加回合达0标识"])

    game_state["当前可用卡牌数"] = game_state["技能卡可使用数"][game_state["当前回合"]]
    game_state["当前回合集中打分比例"]=0
    return game_state