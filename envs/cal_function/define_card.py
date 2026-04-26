import math
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional, Callable
import pandas as pd


# --- 数据模型定义 ---
@dataclass
class Keyword:
    """
    词条类
    """
    check_condition: str  # 检查条件 (如: '好调', '无')
    check_value: int  # 检查数值
    keyword_type: str  # 词条类型 (如: '增加元气', '增加得分')
    value1: int  # 数值1
    value2: int  # 数值2 (常用于回合数或概率)

    def check(self, current_state: Dict[str, int]) -> Tuple[Optional[str], int, int]:
        """
        检查函数：根据当前状态判断是否满足发动条件。
        逻辑：如果检查条件为'无'，或者当前状态中该条件的值 >= 检查数值，则通过。
        """
        if self.check_condition == "无":
            return self.keyword_type, self.value1, self.value2

        current_condition_value = current_state.get(self.check_condition, 0)
        if current_condition_value >= self.check_value:
            return self.keyword_type, self.value1, self.value2
        else:
            return None, 0, 0


@dataclass
class Card:
    """
    卡牌类
    """
    name: str
    card_type: str
    card_rare:str
    reusable: str
    upgrade_level: int
    cost_type: str
    cost_value: int
    extra_cost_type: str
    extra_cost_value: int
    keywords: List[Keyword] = field(default_factory=list)

    def pay_cost(self, current_state: Dict[str, int]) -> Dict[str, int]:
        new_state = current_state.copy()  # 避免直接修改原状态
        # 1. 检查消耗条件
        if not self.can_pay_cost(new_state):
            # print(f"警告: {self.name} 消耗不足，无法使用。")
            return new_state

        # 2. 进行状态消耗
        new_state = self._pay_cost(new_state)
        # print(f"使用卡牌: {self.name} (消耗: {self.cost_type} -{self.cost_value})")
        return new_state

    def __hash__(self):
        # 根据你判断卡牌相同的依据来生成哈希
        # 比如如果是根据名字判断相同，就 hash(self.name)
        return hash(self.name)

    def execute(self,
                current_state: Dict[str, int],
                keyword_handler: Callable[[str, int, int, Dict[str, int],str], Dict[str, int]]
                ) -> Dict[str, int]:
        """
        卡牌执行函数
        1. 检查消耗条件
        2. 扣除消耗
        3. 遍历词条并执行
        """
        new_state = current_state.copy()  # 避免直接修改原状态
        # 3. 处理词条
        for i, keyword in enumerate(self.keywords):
            # 利用词条类的检查函数
            kw_type, val1, val2 = keyword.check(new_state)

            if kw_type:
                # print(f"  词条{i + 1}发动: {kw_type} +{val1}(+{val2})")
                # 利用外部的词条执行函数进行执行
                new_state = keyword_handler(kw_type, val1, val2, new_state,self.name)
            else:
                # print(f"  词条{i + 1}未满足条件: 需要 {keyword.check_condition} >= {keyword.check_value}")
                pass
        return new_state

    def can_pay_cost(self, state: Dict[str, int]) -> bool:
        """私有方法：判断是否满足消耗条件"""
        if self.extra_cost_type != "无":
            extra_current_resource = state.get(self.extra_cost_type, 0)
            if(self.extra_cost_value>=0)&(extra_current_resource<self.extra_cost_value):
                return False
            if (self.extra_cost_value < 0) & (extra_current_resource > -self.extra_cost_value):
                return False

        if self.cost_type == "元气":
            current_resource = state.get(self.cost_type, 0) + state.get("血量", 0)
        else:
            current_resource = state.get(self.cost_type, 0)

        if self.cost_type== "血量比例":
            current_resource = state.get("血量", 0)


        if self.cost_value>=0:
            if (self.cost_type == "元气")|(self.cost_type == "血量"):
                if(state["体力增加回合"]>0)&(state["体力减少回合"]==0):
                    actual_cost_value=max(self.cost_value*2-state["削减消耗体力"],0)
                elif(state["体力减少回合"]>0)&(state["体力增加回合"]==0):
                    actual_cost_value = max(math.ceil(self.cost_value /2)-state["削减消耗体力"],0)
                else:
                    actual_cost_value = max(self.cost_value-state["削减消耗体力"],0)
            else:
                if self.cost_type == "血量比例":
                    actual_cost_value=math.ceil(state['最大血量']*self.cost_value/100)
                else:
                    actual_cost_value=self.cost_value
            return current_resource >= actual_cost_value
        else:
            if self.cost_type == "血量比例":
                actual_cost_value = math.ceil(-state['最大血量'] * self.cost_value / 100)
            else:
                actual_cost_value = self.cost_value
            return current_resource <= actual_cost_value

    def _pay_cost(self, state: Dict[str, int]) -> Dict[str, int]:
        """私有方法：进行状态消耗"""
        new_state = state.copy()
        if self.cost_type in new_state:
            if (self.cost_type == "元气")|(self.cost_type == "血量"):
                if(state["体力增加回合"]>0)&(state["体力减少回合"]==0):
                    actual_cost_value=max(self.cost_value*2-state["削减消耗体力"],0)
                elif(state["体力减少回合"]>0)&(state["体力增加回合"]==0):
                    actual_cost_value = max(math.ceil(self.cost_value /2)-state["削减消耗体力"],0)
                else:
                    actual_cost_value = max(self.cost_value-state["削减消耗体力"],0)
            else:
                actual_cost_value=self.cost_value


            if (self.cost_type == "元气") & (new_state[self.cost_type] < actual_cost_value):
                new_state["血量"] -= (actual_cost_value - new_state[self.cost_type])
                new_state[self.cost_type] = 0
            else:
                new_state[self.cost_type] -= actual_cost_value
        return new_state

    def cal_elements(self):
        elements = {'好调':0,'集中':0,'绝好调':0,'特殊':0}
        special_keyword=["以后回合结束集中在3以上增加集中","以后攻击卡使用增加集中",
                         "使用的下n张常规卡再发动n次","牌堆或弃牌睡意移除",
                         "变更全部手牌","以后攻击卡使用增加分数",
                         "以后使用n张卡得分","n回合内增加得分上升量",
                         "以后好调20以下每使用2次技能卡打分a（集中b倍生效）好调减少3",
                         "n回合后技能卡使用数追加"]
        for keyword in self.keywords:
            if keyword.keyword_type== "增加好调":
                elements['好调']+=keyword.value1
            if keyword.keyword_type == "增加集中":
                elements['集中'] += keyword.value1
            if keyword.keyword_type == "n回合后增加集中":
                elements['集中'] += keyword.value2
            if keyword.keyword_type == "增加绝好调":
                elements['绝好调'] += keyword.value1
            if keyword.keyword_type == "以后回合结束集中在3以上增加集中":
                elements['集中'] += keyword.value1*5
            if keyword.keyword_type == "以后攻击卡使用增加集中":
                elements['集中'] += keyword.value1*4
            if keyword.keyword_type in special_keyword:
                elements['特殊'] +=1


        return elements

def load_cards_from_excel(file_path: str,sheet_name:str="卡牌属性") -> tuple[List[Card],List[Card],List[Card]]:
    """
    从 Excel 文件中读取卡牌数据并构建 Card 对象列表。

    参数:
        file_path (str): Excel 文件的路径。

    返回:
        List[Card]: 包含所有卡牌对象的列表。
        List[Card]: 包含所有道具对象的列表。
        List[Card]: 包含所有场地对象的列表。
    """
    cards = []
    tools = []
    fields = []

    try:
        # 1. 读取 Excel 文件的第一个 sheet (卡牌属性)
        # header=0 表示第一行作为列名
        df = pd.read_excel(file_path, sheet_name=sheet_name, dtype=str)  # 强制读取为字符串，防止数字转float

        # 2. 处理合并单元格（如果有的话，Pandas 通常会自动填充 NaN，这里做简单处理）
        # 如果名称列有空值，用前一个非空值填充 (ffill)
        if '名称' in df.columns:
            df['名称'] = df['名称'].ffill()

        # 3. 遍历每一行数据
        for index, row in df.iterrows():
            # 跳过完全没有数据的空行
            if pd.isna(row['名称']) or row['名称'].strip() == '':
                continue

            # --- 提取基础卡牌信息 ---
            name = row['名称'].strip()
            card_type = row['类型'].strip() if pd.notna(row['类型']) else ''
            card_rare = row['稀有度'].strip() if pd.notna(row['稀有度']) else ''
            reusable = row['复用'].strip() if pd.notna(row['复用']) else '否'
            upgrade_level = int(row['强化']) if pd.notna(row['强化']) and row['强化'].strip().isdigit() else 0
            cost_type = row['消耗类型1'].strip() if pd.notna(row['消耗类型1']) else '无'
            cost_value = int(row['消耗值1']) if pd.notna(row['消耗值1']) and row['消耗值1'].strip().isdigit() else 0
            extra_cost_type = row['检查类型'].strip() if pd.notna(row['检查类型']) else '无'
            extra_cost_value = int(row['检查值']) if pd.notna(row['检查值']) and row['检查值'].strip().isdigit() else 0

            # --- 动态构建词条列表 (Keyword) ---
            keywords = []
            # 定义词条的列索引模式：每 5 列代表一个词条
            # 例如: G(条件), H(数值), I(类型), J(值1), K(值2)
            #      L(条件), M(数值), N(类型), O(值1), P(值2) ...
            keyword_start_col = 9  # J列 对应索引 9
            keyword_cols_per_group = 5

            # 假设最多有 4 组词条数据 (根据你的文档结构)
            for i in range(4):
                offset = i * keyword_cols_per_group
                # 获取当前词条组的列数据
                check_cond_idx = keyword_start_col + offset + 0
                check_val_idx = keyword_start_col + offset + 1
                type_idx = keyword_start_col + offset + 2
                val1_idx = keyword_start_col + offset + 3
                val2_idx = keyword_start_col + offset + 4

                # 检查类型列是否存在且非空，如果为空则说明该词条位没有数据
                if type_idx >= len(row) or pd.isna(row.iloc[type_idx]) or row.iloc[type_idx].strip() == '':
                    continue

                try:
                    # 提取词条数据
                    kw_type = row.iloc[type_idx].strip()
                    # 检查条件 (G, L, Q, V列)
                    cond = row.iloc[check_cond_idx].strip() if pd.notna(row.iloc[check_cond_idx]) else "无"
                    # 检查数值 (H, M, R, W列)，可能为空，默认0
                    val_check = int(row.iloc[check_val_idx]) if pd.notna(row.iloc[check_val_idx]) and row.iloc[
                        check_val_idx].strip() != '' else 0
                    # 数值1 (J, O, T, Y列)
                    val1 = int(row.iloc[val1_idx]) if pd.notna(row.iloc[val1_idx]) and row.iloc[
                        val1_idx].strip() != '' else 0
                    # 数值2 (K, P, U, Z列)
                    val2 = int(row.iloc[val2_idx]) if pd.notna(row.iloc[val2_idx]) and row.iloc[
                        val2_idx].strip() != '' else 0

                    keywords.append(Keyword(cond, val_check, kw_type, val1, val2))
                except Exception as e:
                    print(f"警告: 卡牌 '{name}' 的第 {i + 1} 个词条数据读取错误: {e}")
                    continue

            # --- 创建 Card 对象 ---
            card = Card(
                name=name,
                card_type=card_type,
                card_rare=card_rare,
                reusable=reusable,
                upgrade_level=upgrade_level,
                cost_type=cost_type,
                cost_value=cost_value,
                extra_cost_type=extra_cost_type,
                extra_cost_value=extra_cost_value,
                keywords=keywords
            )
            if card.card_type== "道具":
                tools.append(card)
            elif card.card_type== "场地效果":
                fields.append(card)
            else:
                cards.append(card)

        # print(f"成功加载 {len(cards)} 张卡牌数据， {len(tools)} 张道具数据， {len(fields)} 张场地效果数据。")

    except FileNotFoundError:
        print(f"错误: 找不到文件 {file_path}，请检查路径是否正确。")
    except Exception as e:
        print(f"读取文件时发生错误: {e}")

    return cards,tools,fields
