---
name: memory-window
description: 记忆滑动窗口管理。当 MEMORY.md 超过 1800 字符时自动归档并 FIFO 裁剪旧条目，防止记忆膨胀。安装后 Agent 每次写入记忆后自动调用。
triggers:
  - 记忆窗口
  - 记忆裁剪
  - memory window
  - 记忆优化
  - 记忆存档
category: devops
auto_load: true
---

# 记忆滑动窗口

防止 MEMORY.md 无限膨胀。超过触发线时自动归档旧内容、保留最新窗口。

---

## 工作原理

```
MEMORY.md ≤ 1800 字符
        │
        │ 写入新记忆
        ▼
    超过 1800？
    ├── 否 → 不操作
    └── 是 →
         ├── 首次触发：全量存档 → memory_<日期>_001.md
         └── 之后每次写入：
              ├── 从最旧条目删除，直到 ≤ 1800
              ├── 累计删除量 +N
              └── 累计删除 ≥ 1800？
                   ├── 是 → 当前窗口存档 → 重置计数器
                   └── 否 → 继续
```

---

## 安装

### 1. 部署脚本

| 系统 | 命令 |
|------|------|
| **Linux / macOS** | `cp memory-window.py ~/.hermes/scripts/memory-window.py` |
| **Windows** | 复制 `memory-window.py` 到 `C:\Users\<用户名>\.hermes\scripts\` |

### 2. 创建定时任务（兜底保障）

```bash
# Linux/macOS/Windows 通用（需 Git Bash 或 WSL）
hermes cron create \
  --name memory-window \
  --schedule "every 5m" \
  --script memory-window.py \
  --no-agent \
  --deliver local
```

或在 Hermes 对话中：
> 创建一个 cron 任务，每 5 分钟执行 memory-window.py，no_agent 模式，本地投递

### 3. 写入 AGENTS.md（Agent 主动遵守）

在 `~/.hermes/AGENTS.md` 末尾添加：

```markdown
## Memory Sliding Window Protocol

每次 memory add 后必须执行：
python ~/.hermes/scripts/memory-window.py
```

> Windows 注意：`~/.hermes/` 对应 `C:\Users\<用户名>\.hermes\`，Python 脚本内 `os.path.expanduser()` 自动处理路径差异。

---

## 修改触发线

编辑 `~/.hermes/scripts/memory-window.py`，修改第 19 行：

```python
WINDOW_SIZE = 1800  # 改为你想要的值，如 2500、3000
```

改完立即生效，无需重启。

---

## 文件清单

| 路径 | 说明 |
|------|------|
| `~/.hermes/scripts/memory-window.py` | 核心脚本 |
| `~/.hermes/memories/archive/` | 存档目录 |
| `~/.hermes/memories/.window_state.json` | 窗口状态（累计删除量、存档计数） |

---

## 存档命名规则

```
memory_<最早日期>_<存档序号>.md

示例：
  memory_20260607_001.md   ← 首次全量快照
  memory_20260615_002.md   ← 第二轮窗口快照
```

---

## 约束

- 脚本为纯 Python，零依赖
- 兼容 Windows/macOS/Linux
- no_agent 模式：cron 直接执行脚本，不消耗 LLM token
