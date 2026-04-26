import torch
from torch import nn
import gymnasium as gym
from stable_baselines3.common.torch_layers import BaseFeaturesExtractor
from sb3_contrib.common.maskable.policies import MaskableActorCriticPolicy

class CardEmbeddingExtractor(BaseFeaturesExtractor):
    def __init__(self, observation_space: gym.spaces.Dict, features_dim: int = 128):
        super().__init__(observation_space, features_dim)


        # --- 1. 定义词条 Embedding 层 ---
        #  100 个词条类别 + 1 个填充位
        self.num_keywords = 101
        self.embed_dim = 4  # 每个词条映射为 4 维向量
        self.keyword_embedding = nn.Embedding(self.num_keywords, self.embed_dim, padding_idx=0)

        self.embed_sdim = 2  # 每个词条映射为 2 维向量
        # self.keyword_sembedding = nn.Embedding(self.num_keywords, self.embed_sdim, padding_idx=0)

        # --- 2. 计算输入维度 ---
        #基础环境8+18维，5手牌每个基本定义22维，总计136维
        self.dense_dim = 136
        #每个词条4维，5手牌30词条总计120维
        self.max_slots = 30
        self.sparse_flattened_dim = self.max_slots * self.embed_dim
        #全牌库描述，稠密部分27*40=1080，稀疏部分40*6*2=480维，总计2040维，需要通过NN压缩到68维
        self.allcard_inputdim=1560
        self.allcard_sparse_flattened_dim=480
        self.allcard_dim=68
        # 总输入维度 320维
        total_input_dim = self.dense_dim + self.sparse_flattened_dim#+self.allcard_dim

        # --- 3. 定义后续网络 ---
        #牌库压缩网络
        # self.allcard_linear =nn.Sequential(
        #     nn.Linear(self.allcard_inputdim, 128),
        #     nn.ReLU(),
        #     nn.Linear(128, self.allcard_dim)  # 输出给 Actor/Critic 头
        # )
        #强化学习网络
        self.linear = nn.Sequential(
            nn.Linear(total_input_dim, 256),
            nn.LayerNorm(256),
            nn.Tanh(),
            nn.Linear(256, 128),
            nn.LayerNorm(128),
            nn.Tanh(),
            nn.Linear(128, features_dim)  # 输出给 Actor/Critic 头
        )

    def forward(self, observations) -> torch.Tensor:
        '''
        self.observation_space = spaces.Dict({
            "dense_obs": spaces.Box(low=-np.inf, high=np.inf, shape=(136,), dtype=np.float32),  # 18+5*22
            "allcard_dense_obs": spaces.Box(low=-np.inf, high=np.inf, shape=(1080,), dtype=np.float32),  # 40*27
            "hand_sparse_obs": spaces.Box(low=0, high=100, shape=(30,), dtype=np.int64),  # 5*6
            "allcard_sparse_obs": spaces.Box(low=0, high=100, shape=(240,), dtype=np.int64)  # 40*6
        })
        '''

        # 1. 提取稠密特征
        dense_input = observations['dense_obs']  # [Batch, Dense_Dim]
        # allcard_dense_input = observations['allcard_dense_obs']  # [Batch, Dense_Dim]

        # 2. 提取并处理稀疏特征
        hand_sparse_input = observations['hand_sparse_obs'].long()   # [Batch, Slots]
        # 查表 -> [Batch, Slots, Embed_Dim]
        hand_embedded = self.keyword_embedding(hand_sparse_input)
        # 展平 -> [Batch, Slots * Embed_Dim]
        hand_embedded_flat = hand_embedded.view(-1, self.sparse_flattened_dim)

        # allcard_sparse_input = observations['allcard_sparse_obs'].long()   # [Batch, Slots]
        # 查表 -> [Batch, Slots, Embed_Dim]
        # allcard_embedded = self.keyword_sembedding(allcard_sparse_input)
        # 展平 -> [Batch, Slots * Embed_Dim]
        # allcard_embedded_flat = allcard_embedded.view(-1, self.allcard_sparse_flattened_dim)

        # allcard_cat=torch.cat((allcard_dense_input,allcard_embedded_flat),1)
        # allcard_feature=self.allcard_linear(allcard_cat)

        # 3. 拼接
        # combined = torch.cat((dense_input, hand_embedded_flat,allcard_feature), dim=1)
        combined = torch.cat((dense_input, hand_embedded_flat), dim=1)

        # 4. 通过全连接层
        return self.linear(combined)
# 定义策略类
class CustomMaskablePolicy(MaskableActorCriticPolicy):
    def __init__(self, observation_space, action_space, lr_schedule, **kwargs):
        # 强制使用我们自定义的特征提取器
        super().__init__(
            observation_space,
            action_space,
            lr_schedule,
            features_extractor_class=CardEmbeddingExtractor,
            **kwargs
        )