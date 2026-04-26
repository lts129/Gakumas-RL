
def action_rest(state):
    state["当前可用卡牌数"] = 0
    state["血量"] = min(state["血量"] + 2, state["最大血量"])
    return state