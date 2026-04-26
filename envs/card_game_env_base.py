import gymnasium as gym
from gymnasium import spaces
import numpy as np
import math
import copy

from .cal_function.end_turn import handle_nextturn
from .cal_function.function_reward import cal_reward
from .cal_function.function_buff import handle_usecard, handle_usecard_back
from .cal_function.action_step import action_rest
from .cal_function.function_keyword import handle_keyword
from .cal_function.make_envirnoment import reset_game_env, get_state_obs, get_action_mask
from .cal_function.start_turn import run_turn_start_logic
from .cal_function.get_cards import cal_remain_elements, handle_draward




class CardGameEnv(gym.Env):
    def __init__(self, record_file="record/all_demonstrations.pkl"):
        super(CardGameEnv, self).__init__()
        self.record_file = record_file
        # 1. 动作空间: 0=休息, 1-5=出牌
        self.max_hand_size = 5
        self.action_space = spaces.Discrete(self.max_hand_size + 1)
        # 2. 观察空间:
        self.observation_space = spaces.Dict({
            "dense_obs": spaces.Box(low=-np.inf, high=np.inf, shape=(136,), dtype=np.float32),  # 18+5*22
            "allcard_dense_obs": spaces.Box(low=-np.inf, high=np.inf, shape=(1080,), dtype=np.float32),  # 40*27
            "hand_sparse_obs": spaces.Box(low=0, high=100, shape=(30,), dtype=np.int64),  # 5*6
            "allcard_sparse_obs": spaces.Box(low=0, high=100, shape=(240,), dtype=np.int64)  # 40*6
        })
        self.global_game_count = 0
        self.IfAuto = True
        self.seed=0
        self.mode='train'
        # self.Game_state = reset_game_env(seed=0)

    def reset(self, seed=None, options=None):
        if(self.seed!=0):seed=self.seed
        # super().reset(seed=seed)
        self.Game_state=reset_game_env(seed=seed)
        self._run_turn_start_logic()
        observation = self._get_obs()
        info = {"action_masks": self._get_action_mask()}
        return observation, info

    def update_state_from_ocr(self, card_list, mode="hand"):
        if mode == "hand":
            if len(self.Game_state["手牌区"]) != 0:
                self.Game_state["牌山区"].extend(self.Game_state["手牌区"])
                self.Game_state["手牌区"].clear()

            self.Game_state["手牌区"].extend(card_list)
            for card_in_zone in self.Game_state["牌山区"][:]:
                match_found = False
                for card_to_remove in card_list:
                    if card_in_zone.name == card_to_remove.name:
                        match_found = True
                        break  # 只要名字对上了，就不用往后找了
                if match_found:
                    # remove() 会自动删除列表里找到的第一个同名卡牌
                    self.Game_state["牌山区"].remove(card_in_zone)
                    card_list.remove(card_to_remove)
            if self.Game_state['抽卡标识'] == 2:
                self._run_turn_start_logic()
            self.Game_state['抽卡标识'] = 0
        if mode == "allcards":
            self.Game_state["全部卡牌"]=card_list
            self.Game_state["牌山区"]=card_list
            self.Game_state["手牌区"]=[]
        if mode == "alltools":
            self.Game_state["道具"]=card_list
        if mode=="remainturns":
            initial_remaining_turns=card_list
            max_turns = initial_remaining_turns + 10
            list_length = initial_remaining_turns + 20
            draw_count_list = [3 for _ in range(list_length)]
            score_increase_list = [100 for _ in range(list_length)]
            skill_card_usable_list = [1 for _ in range(list_length)]
            concentration_boost_list = [100 for _ in range(list_length)]
            self.Game_state['剩余回合']=initial_remaining_turns
            self.Game_state['最大回合']=max_turns
            self.Game_state['抽卡数量列表']=draw_count_list
            self.Game_state['得分上升量']=score_increase_list
            self.Game_state['技能卡可使用数']=skill_card_usable_list
            self.Game_state['集中提升比例列表']=concentration_boost_list
        if mode=="hp":
            self.Game_state['血量']=card_list
            self.Game_state['最大血量']=card_list
        if mode=="colorlist":
            card_list.extend([card_list[-1] for i in range(10)])
            self.Game_state['基础倍率列表']=card_list
            if(card_list[0]=="歌唱"):
                self.Game_state['歌唱回合'] = 1
                self.Game_state['舞蹈回合'] = 0
                self.Game_state['视觉回合'] = 0
                self.Game_state['基础倍率']=self.Game_state['基础倍率歌唱']
            if (card_list[0] == "舞蹈"):
                self.Game_state['歌唱回合'] = 0
                self.Game_state['舞蹈回合'] = 1
                self.Game_state['视觉回合'] = 0
                self.Game_state['基础倍率'] = self.Game_state['基础倍率舞蹈']
            if (card_list[0] == "视觉"):
                self.Game_state['歌唱回合'] = 0
                self.Game_state['舞蹈回合'] = 0
                self.Game_state['视觉回合'] = 1
                self.Game_state['基础倍率'] = self.Game_state['基础倍率视觉']

        if mode=="colorrate":
            self.Game_state['基础倍率歌唱']=card_list[0]/100
            self.Game_state['基础倍率舞蹈']=card_list[1]/100
            self.Game_state['基础倍率视觉']=card_list[2]/100

    def get_obs(self):
        return self._get_obs()

    def _get_obs(self):
        return get_state_obs(self.Game_state)

    def _get_action_mask(self):
        return get_action_mask(self.Game_state)

    def _run_turn_start_logic(self):
        self.Game_state=run_turn_start_logic(self.Game_state)

    def step(self, action):
        # action: 0=休息, 1~5=出第几张牌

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