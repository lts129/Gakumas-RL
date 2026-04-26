from .function_keyword import decide_if_field, decide_if_tool, handle_keyword


def run_turn_start_logic(state):
    # 封装你原本的回合开始代码
    state = decide_if_field(state)
    state = decide_if_tool(state)
    state = handle_startturn(state)
    return state


def handle_startturn(state):
    for buff in state["回合开始buff"]:
        buff_name = ""
        if len(buff) == 2:
            buff_name, buff_value = buff[0], buff[1]
        if len(buff) == 3:
            buff_name, buff_count, buff_nowcount = buff[0], buff[1], buff[2]
        if len(buff) == 4:
            buff_name, buff_value, buff_count, buff_nowcount = buff[0], buff[1], buff[2], buff[3]
        if buff_name == "增加n回合集中打分提升比例":
            buff[3] += 1
            if buff[3] <= buff[2]:
                state["当前回合集中打分比例"] += buff[1]
        if buff_name == "n回合后增加集中":
            buff[3] += 1
            if buff[3] == buff[2]:
                state = handle_keyword("增加集中", buff[1], 0, state)
                buff[2] = -1
        if buff_name == "n回合后增加分数":
            buff[3] += 1
            if buff[3] == buff[2]:
                state = handle_keyword("增加得分", buff[1], 0, state)
                buff[2] = -1
        if buff_name == "n回合后增加分数（好调2倍生效）":
            buff[3] += 1
            if buff[3] == buff[2]:
                state = handle_keyword("增加得分（好调倍率生效）", buff[1], 200, state)
                buff[2] = -1

    return state
