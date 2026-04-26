"""
文件名：ppo_trainer_record.py (修改版)
功能：PPO 训练 + 专家数据正则化 (交替训练策略)
"""
import os
import sys
sys.path.append("..")
import warnings
import torch  # 引入 Torch 用于 BC 计算
from torch.utils.data import DataLoader
from stable_baselines3.common.vec_env import DummyVecEnv
from sb3_contrib import MaskablePPO
from sb3_contrib.common.wrappers import ActionMasker
from envs.card_game_env_record import CardGameEnvRecord
from train_bc import ExpertBCDataset

warnings.filterwarnings("ignore", message=".*env.episode_scores_buffer.*")

# --- 2. 预加载专家数据 (全局变量，只加载一次) ---
print("🔄 正在后台预加载专家数据集用于正则化...")
# 这里加载专家数据，总计约 10000 局
EXPERT_DATA_PATHS = ["../actionlist/expert_seeds_10000.jsonl"]
expert_dataset = ExpertBCDataset(jsonl_path=EXPERT_DATA_PATHS)
expert_loader = DataLoader(expert_dataset, batch_size=256, shuffle=True, drop_last=True)
expert_data_iter = iter(expert_loader)


def mask_fn(env):
    return env._get_action_mask()


def make_env(seed):
    def _init():
        env = CardGameEnvRecord(seed=seed)
        return ActionMasker(env, mask_fn)

    return _init


def fine_tune_with_bc(model, steps=100, bc_loss_coef=1.0):
    """
    使用专家数据对当前模型进行微调 (BC 正则化)
    这相当于在 Loss 中加入了 BC 项，防止模型遗忘专家策略
    """
    print(f"🛡️ 正在进行 BC 正则化巩固 (Steps: {steps})...")
    model.policy.train()  # 切换到训练模式
    optimizer = model.policy.optimizer
    device = model.device

    global expert_data_iter

    for _ in range(steps):
        # 1. 获取专家数据
        try:
            batch_obs, batch_actions, batch_masks = next(expert_data_iter)
        except StopIteration:
            # 如果一轮专家数据用完了，重新开始
            expert_data_iter = iter(expert_loader)
            batch_obs, batch_actions, batch_masks = next(expert_data_iter)

        # 2. 数据迁移到设备 (GPU/CPU)
        # 注意：batch_obs 是 Dict 类型，需要分别迁移
        batch_obs_device = {k: v.to(device) for k, v in batch_obs.items()}
        batch_actions = batch_actions.to(device)
        batch_masks = batch_masks.to(device)

        # 3. 前向传播 (逻辑与 train_bc.py 一致)
        optimizer.zero_grad()

        # 提取特征
        features = model.policy.extract_features(batch_obs_device)
        latent_pi, _ = model.policy.mlp_extractor(features)
        logits = model.policy.action_net(latent_pi)

        # 应用 Mask (将非法动作设为负无穷)
        mask_logits = torch.zeros_like(logits)
        mask_logits[~batch_masks] = float('-inf')
        masked_logits = logits + mask_logits

        # 4. 计算 Loss
        loss_bc = torch.nn.functional.cross_entropy(masked_logits, batch_actions)

        # 5. 反向传播
        # 注意：这里我们直接 step，相当于在 PPO 更新后，沿着专家梯度的方向走了一小步
        loss_bc.backward()
        optimizer.step()


def run_ppo_iteration(
        init_model_path,
        ppo_save_path,
        total_timesteps=5000,
        seed=1,
        ent_coef=0.05,
        vf_coef=2.0,
        mode=0,
        bc_finetune_steps=100  # 新增参数：每轮 PPO 后，用专家数据微调的步数
):
    # --- 环境初始化 ---
    env = DummyVecEnv([make_env(seed)])

    # --- 模型加载/创建 ---
    if os.path.exists(init_model_path):
        print(f"✅ 加载模型: {init_model_path}")
        model = MaskablePPO.load(init_model_path, env=env, device="auto")
        # 更新超参数
        model.ent_coef = ent_coef
        model.vf_coef = vf_coef
        model.n_epochs = 2  # 保持与你原代码一致
        model.verbose = 0
    else:
        print(f"🆕 未找到模型，从头创建新模型: {init_model_path}")
        # 根据 mode 选择不同的网络结构
        if mode == 0:
            from models.model import CustomMaskablePolicy
        elif mode == 1:
            from models.model_S1 import CustomMaskablePolicy
        elif mode == 2:
            from models.model_S2 import CustomMaskablePolicy

        model = MaskablePPO(
            CustomMaskablePolicy,
            env,
            verbose=0,
            tensorboard_log="./logs/",
            device="auto",
            ent_coef=ent_coef,
            vf_coef=vf_coef,
            n_epochs=2
        )

    # --- 1. PPO 探索阶段 ---
    print(f"🚀 开始 PPO 探索训练 ({total_timesteps} 步)...")
    model.learn(
        total_timesteps=total_timesteps,
        callback=None,
        use_masking=True
    )

    # --- 2. BC 正则化阶段 (核心修改) ---
    # 在 PPO 更新完参数后，立即用专家数据“拉”一把，防止跑偏
    if bc_finetune_steps > 0:
        fine_tune_with_bc(model, steps=bc_finetune_steps)

    # --- 保存模型 ---
    print(f"💾 保存模型至: {ppo_save_path}")
    model.save(ppo_save_path)

    # 返回记录数据 (用于主循环计算分数阈值)
    return env.envs[0].unwrapped.record_list