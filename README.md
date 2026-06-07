# 🧠 Memory Window

Hermes Agent 记忆滑动窗口管理系统。MEMORY.md 超过触发线时自动归档旧内容、FIFO 裁剪，防止记忆无限膨胀拖垮所有 Agent。

## 工作原理

```
MEMORY.md ≤ 1800 chars
     │
     │ 写入新记忆
     ▼
 超过 1800？
 ├── 否 → 不动
 └── 是 →
      ├── 首次触发：全量快照 → memory_<日期>_001.md
      └── 此后：
           ├── 每增 1 字符 → 删 1 个最旧字符
           ├── 窗口始终 ≤ 1800
           └── 累计删够 1800 → 存档当前窗口 → 重置 → 循环
```

## 快速开始

### 1. 部署脚本

```bash
# Linux / macOS
cp memory-window.py ~/.hermes/scripts/memory-window.py

# Windows
copy memory-window.py %USERPROFILE%\.hermes\scripts\
```

### 2. 创建定时任务

```bash
hermes cron create \
  --name memory-window \
  --schedule "every 5m" \
  --script memory-window.py \
  --no-agent \
  --deliver local
```

### 3. 写入规则到 AGENTS.md

```markdown
## Memory Sliding Window Protocol

每次 memory add 后必须执行：
python ~/.hermes/scripts/memory-window.py
```

### 4. 安装 Skill（可选）

将 `memory-window_SKILL.md` 放入 `~/.hermes/skills/devops/memory-window/`，Agent 启动时自动加载。

## 修改触发线

编辑 `memory-window.py` 第 19 行：

```python
WINDOW_SIZE = 1800  # 改成需要的值
```

| 场景 | 建议值 |
|------|--------|
| 精简 | 1200 |
| 默认 | 1800 |
| 详细 | 2500 |
| 大型项目 | 3500 |

## 文件说明

| 文件 | 用途 |
|------|------|
| `memory-window.py` | 核心脚本（纯 Python 3，零依赖） |
| `memory-window_SKILL.md` | Skill 定义（Agent 自动加载） |
| `使用指南.md` | 三平台安装与使用完整指南 |
| `测试报告.md` | 沙箱测试 5/5 全过 |

## 系统支持

| Linux | macOS | Windows |
|:-----:|:-----:|:-------:|
| ✅ | ✅ | ✅ |

纯 Python 3 标准库，跨平台即拷即用。
