import math
def cal_score_with0jz(score_base, ultra_jizhong, ultra_haotiao, state):
    score_step2 = cal_juehaotiao(score_base, state["绝好调"], state["好调"], ultra_haotiao)
    score_end1 = cal_base(score_step2, state["基础倍率"])
    score_end2 = cal_base(score_end1, state["得分上升量"][state["当前回合"]] / 100)
    return score_end2
def cal_score_with0ht(score_base, ultra_jizhong, ultra_haotiao, state):
    score_step1 = cal_jizhong(score_base, state["集中"], ultra_jizhong+state["当前回合集中打分比例"])
    score_end1 = cal_base(score_step1, state["基础倍率"])
    score_end2 = cal_base(score_end1, state["得分上升量"][state["当前回合"]] / 100)
    return score_end2

def cal_score(score_base, ultra_jizhong, ultra_haotiao, state):
    score_step1 = cal_jizhong(score_base, state["集中"], ultra_jizhong+state["当前回合集中打分比例"])
    score_step2 = cal_juehaotiao(score_step1, state["绝好调"], state["好调"], ultra_haotiao)
    score_end1 = cal_base(score_step2, state["基础倍率"])
    score_end2 = cal_base(score_end1, state["得分上升量"][state["当前回合"]] / 100)
    return score_end2

def cal_base(score,rate):
    '''
    最终计算属性倍率加成
    :param score:
    :param rate:
    :return:
    '''
    total_score=score*rate
    return math.ceil(total_score)

#感性部分
def cal_jizhong(score,value_jizhong,ultra_jizhong=100):
    '''
    计算集中和集中倍率带来的分数加成
    :param score:
    :param value_jizhong:
    :param ultra_jizhong:
    :return:
    '''
    total_score=score+value_jizhong*ultra_jizhong/100
    return math.ceil(total_score)

def cal_juehaotiao(score,value_juehaotiao,value_haotiao,ultra_haotiao=100):
    '''
    计算好调、绝好调、好调加成带来的分数加成
    :param score:
    :param value_juehaotiao:
    :param value_haotiao:
    :param ultra_haotiao:
    :return:
    '''
    rate_haotiao=1
    if value_haotiao>0:
        rate_haotiao=rate_haotiao+0.5*ultra_haotiao/100
    if value_juehaotiao>0:
        rate_haotiao=rate_haotiao+value_haotiao/10*ultra_haotiao/100
    total_score=score*rate_haotiao
    return math.ceil(total_score)