"""
bc_trainer.py
使用专家数据集进行行为克隆（Behavior Cloning）预训练。
生成的模型可以直接作为 PPO 的初始权重。
"""

import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
import json
from tqdm import tqdm
import copy
import sys
sys.path.append("..")
from envs.card_game_env_record import CardGameEnvRecord
from models.model import CustomMaskablePolicy
from sb3_contrib import MaskablePPO
from stable_baselines3.common.vec_env import DummyVecEnv



class ExpertBCDataset(Dataset):
    def __init__(self, jsonl_path=["expert_seeds.jsonl"]):
        self.data = []  # 存储 (state_dict, action, mask)

        print(f"🔄 正在读取 {jsonl_path} 并构建带掩膜的数据集...")

        # 1. 读取 JSONL
        seeds_and_actions = []
        for i in range(len(jsonl_path)):
            with open(jsonl_path[i], 'r') as f:
                for line in f:
                    record = json.loads(line)
                    seeds_and_actions.append((record['seed'], record['actions'], record['score']))
        print(f"🔄 正在读取 {len(seeds_and_actions)}条数据")
        # 2. 遍历种子，复现环境并计算 Mask
        seeds_and_actions.append(seeds_and_actions[0])
        n=0
        for seed, expert_actions,scores in seeds_and_actions:
            n+=1
            if(n%100==0):
                print(f'已载入{n}组数据',flush=True)

            env = CardGameEnvRecord(seed=seed)
            obs, _ = env.reset()

            # 注意：这里的 obs 是 Dict 类型
            for action in expert_actions:
                action_mask = env._get_action_mask()
                self.data.append({
                    'observation': copy.deepcopy(obs),  # 存储观测值 (Dict)
                    'action': action,
                    'mask': action_mask.copy() if hasattr(action_mask, 'copy') else action_mask
                })
                # 执行动作以进入下一个状态
                obs, reward, terminated, truncated, info = env.step(action)
                if terminated or truncated:
                    break
            # print([seed,env.Game_state['得分'],scores])
            env.close()
        self.data.pop(0)
    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        item = self.data[idx]
        # 转换为 Tensor
        # 注意：Observation 是 Dict，我们保持原样，由 Collate Function 处理
        action = torch.tensor(item['action'], dtype=torch.long)
        mask = torch.tensor(item['mask'], dtype=torch.bool)
        return item['observation'], action, mask


# --- 3. 监督训练主函数 ---
def train_bc(
        data_path=["expert_seeds.jsonl"],
        model_save_path="bc_pretrained.zip",
        epochs=100,
        batch_size=64,
        lr=1e-4,
        device="cuda" if torch.cuda.is_available() else "cpu"
):
    print(f"🚀 开始 BC 训练，设备: {device}")

    # 1. 构建数据集和环境空间
    dataset = ExpertBCDataset(jsonl_path=data_path)
    # 创建一个 Dummy 环境用于获取空间定义
    dummy_env = CardGameEnvRecord(seed=42)
    obs_space = dummy_env.observation_space
    act_space = dummy_env.action_space
    dummy_env.close()

    fixed_lr_schedule = lambda _: lr

    policy = CustomMaskablePolicy(
        observation_space=obs_space,
        action_space=act_space,
        lr_schedule=fixed_lr_schedule,
        optimizer_class=torch.optim.Adam,
    ).to(device)

    # 3. 数据加载器
    # 注意：PyTorch 默认无法自动合并 Dict，我们需要自定义 collate_fn 或者依赖 SB3 的处理
    # 这里我们使用一个简单的 DataLoader，假设 Dict 可以被默认处理
    dataloader = DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=True,
        # 如果报错，可能需要设置 collate_fn，但通常 Dict 可以自动处理
    )

    optimizer = torch.optim.Adam(policy.parameters(), lr=lr)
    # 我们不在此处定义 Loss，因为在处理 Mask 时需要更精细的操作

    # 4. 训练循环
    policy.train()
    for epoch in range(epochs):
        total_loss = 0
        total_acc = 0
        count = 0

        progress_bar = tqdm(dataloader, desc=f"Epoch {epoch + 1}/{epochs}")

        for batch_obs, batch_actions, batch_masks in progress_bar:
            # --- 数据移动 ---
            # 这里需要处理 Dict 类型的 batch_obs
            # 方法：将 Dict 的每个 Value 移动到 Device
            batch_obs_device = {}
            for key, value in batch_obs.items():
                if isinstance(value, torch.Tensor):
                    batch_obs_device[key] = value.to(device)
                else:
                    # 如果不是 Tensor (例如 numpy array)，先转 Tensor
                    batch_obs_device[key] = torch.tensor(value).to(device)

            batch_actions = batch_actions.to(device)  # [B]
            batch_masks = batch_masks.to(device)  # [B, Action_Dim]

            # --- 前向传播 ---
            optimizer.zero_grad()

            # 提取特征
            features = policy.extract_features(batch_obs_device)
            latent_pi, _ = policy.mlp_extractor(features)
            logits = policy.action_net(latent_pi)  # [B, Action_Dim]

            mask_logits = torch.zeros_like(logits)
            mask_logits[~batch_masks] = float('-inf')  # ~ 取反，False 的位置设为 -inf
            masked_logits = logits + mask_logits

            # --- 计算 Loss ---
            loss = nn.functional.cross_entropy(masked_logits, batch_actions)

            # --- 反向传播 ---
            loss.backward()
            optimizer.step()

            # --- 计算准确率 (仅用于监控) --
            pred_actions = masked_logits.argmax(dim=1)
            acc = (pred_actions == batch_actions).float().mean().item()

            total_loss += loss.item()
            total_acc += acc
            count += 1

            progress_bar.set_postfix({
                'Loss': f"{loss.item():.4f}",
                'Acc': f"{acc:.4f}"
            })

        avg_loss = total_loss / count
        avg_acc = total_acc / count
        print(f"Epoch {epoch + 1} 结束 | Avg Loss: {avg_loss:.4f} | Avg Acc: {avg_acc:.4f}")

    print(f"\n✅ 训练完成，正在保存模型到 {model_save_path}")

    # 创建一个虚拟环境用于初始化 Agent
    vec_env = DummyVecEnv([lambda: CardGameEnvRecord(seed=0)])

    # 【关键修改】：将 policy 改为 "MultiInputPolicy"
    # 因为你的 observation_space 是 Dict 类型
    temp_agent = MaskablePPO(
        policy=CustomMaskablePolicy,  # 修改这里！
        env=vec_env,
        device=device,
        verbose=0,  # 设为 0 减少输出噪音
    )
    temp_agent.policy.load_state_dict(policy.state_dict())

    temp_agent.save(model_save_path)
    print(f"🎉 模型已保存至 {model_save_path}")


if __name__ == "__main__":
    epochs=500
    train_bc(data_path=["../actionlist/expert_seeds_10000.jsonl"
                        ],
             model_save_path=f"models/bc_warmstart_new_{epochs}ep.zip", epochs=epochs)
