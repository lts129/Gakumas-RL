import math
import copy
from .card_game_env_base import CardGameEnv
from .cal_function.end_turn import handle_nextturn
from .cal_function.function_reward import cal_reward
from .cal_function.function_buff import handle_usecard, handle_usecard_back
from .cal_function.action_step import action_rest
from .cal_function.function_keyword import handle_keyword
from .cal_function.get_cards import cal_remain_elements, handle_draward
class CardGameEnvUse(CardGameEnv):
    def __init__(self,seed=0):
        super().__init__()
        self.seed=seed
        self.temp_record_list=[]
        self.record_list=[0]
    def step(self, action):
        # action: 0=休息, 1~5=出第几张牌
        print("执行一次更新")
        #初始化输出物
        terminated = False
        info = {}  # 初始化 info 字典
        reward = 0.0

        #记录动作执行前状态
        last_state = copy.deepcopy(self.Game_state)

        #只有还有行动次数才会进行动作
        if action == 0:
            # 休息动作
            self.Game_state=action_rest(self.Game_state)
        else:
            card_idx = action - 1
            #出牌前状态检查
            if card_idx < len(self.Game_state["手牌区"]):
                use_card = self.Game_state["手牌区"][card_idx]
                # 检查费用是否足够
                if use_card.can_pay_cost(self.Game_state):
                    # 出牌前手牌移除、费用扣除
                    self.Game_state["手牌区"].pop(card_idx)
                    self.Game_state = use_card.pay_cost(self.Game_state)
                    # 出牌时buff触发
                    self.Game_state = handle_usecard(self.Game_state, use_card)
                    # 出牌触发词条效果
                    if len(self.Game_state["技能卡追加发动"]) > 0:
                        num = self.Game_state["技能卡追加发动"].pop(0)
                        self.Game_state = use_card.execute(self.Game_state, handle_keyword)
                        for _ in range(num):
                            self.Game_state = use_card.execute(self.Game_state, handle_keyword)
                    else:
                        self.Game_state = use_card.execute(self.Game_state, handle_keyword)
                    # 出牌后buff触发
                    self.Game_state = handle_usecard_back(self.Game_state, use_card)
                    # 出牌后状态检查
                    if use_card.reusable == "是":
                        self.Game_state["弃牌区"].append(use_card)
                    else:
                        self.Game_state["移除区"].append(use_card)
                    self.Game_state["当前可用卡牌数"] -= 1


                    reward += cal_reward(last_state, self.Game_state, use_card)
                else:
                    reward-=1
            else:
                reward-=1
        # 行动过后状态检查
        self.Game_state = cal_remain_elements(self.Game_state)
        self.temp_record_list.append(int(action))
        #回合结束或进入下次动作准备阶段
        if self.Game_state["当前可用卡牌数"] <= 0:
            self.Game_state["弃牌区"].extend(self.Game_state["手牌区"])
            self.Game_state["手牌区"].clear()
            score_before_turnend = self.Game_state['得分']
            self.Game_state = handle_nextturn(self.Game_state)
            # 回合结束加分
            reward_endturn = 0.5 * math.log10(self.Game_state['得分'] - score_before_turnend + 1)
            reward = reward + reward_endturn
            # 检查是否游戏结束
            if self.Game_state["剩余回合"] <= 0:
                terminated = True
                self.global_game_count += 1
                reward += 4 * math.log10(self.Game_state["得分"] + 1)+self.Game_state["得分"] /2000
                if(self.mode=='test'):
                    print(f'本局最终得分：{self.Game_state["得分"]}')
                self.temp_record_list.append(self.Game_state["得分"])
                if(self.Game_state["得分"]>self.record_list[-1]):
                    self.record_list=copy.deepcopy(self.temp_record_list)
                self.temp_record_list = []

            else:
                # 游戏没结束，准备下一回合
                # 抽卡
                num_to_draw = self.Game_state["抽卡数量列表"][self.Game_state["当前回合"]]
                if len(self.Game_state["牌山区"]) < num_to_draw:
                    self.Game_state["牌山区"].extend(self.Game_state["弃牌区"])
                    self.Game_state["弃牌区"].clear()
                self.Game_state['抽卡标识'] = 2

                self.Game_state["手牌区"], self.Game_state["牌山区"] = handle_draward(self.Game_state["牌山区"],
                                                                                      self.IfAuto,
                                                                                      num_to_draw)
                # 执行下回合开始逻辑
                self._run_turn_start_logic()
        info["action_masks"] = self._get_action_mask()
        return self._get_obs(), reward, terminated, False, info
