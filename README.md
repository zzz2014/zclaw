# Minimal Python Agent

一个面向纯终端环境的最小 Python Agent 示例项目，适合在 Windows 上运行，也可以在 Linux/macOS 上运行。

它具备以下能力：

- 通过配置文件接入 OpenAI 格式兼容 API
- 支持用户自行修改 `Base URL`、`API Key`、`model`、超时时间等参数
- 内置基础文件操作能力
- 内置受控命令执行能力
- 支持通过新增 Python 模块的方式导入 Skills
- 支持会话历史持久化与恢复
- 尽量减少第三方库依赖
- 附带示例配置、示例 Skill、基本测试和详细说明

本项目默认不依赖第三方库，当前实现仅使用 Python 标准库。

## 1. 项目结构

```text
/workspace
├─ agent.py
├─ config.example.json
├─ README.md
├─ agent_core
│  ├─ __init__.py
│  ├─ agent.py
│  ├─ client.py
│  ├─ config.py
│  ├─ history.py
│  ├─ skill_loader.py
│  └─ tools.py
├─ skills
│  ├─ __init__.py
│  └─ text_summary.py
└─ tests
   ├─ __init__.py
   └─ test_smoke.py
```

## 2. 功能说明

### 2.1 Agent 能力

当前 Agent 支持：

- `list_directory`：列出目录内容
- `read_file`：读取文本文件
- `write_file`：写入文本文件
- `append_file`：向文件追加内容
- `make_directory`：创建目录
- `delete_path`：删除文件或目录
- `stat_path`：读取路径元信息
- `run_command`：在受控工作目录中执行终端命令
- 动态导入 `skills/*.py` 中的自定义 Skill
- 会话历史自动保存到本地 JSON 文件

### 2.2 OpenAI 兼容接口支持

Agent 通过向如下接口发起请求来工作：

```text
{base_url}/chat/completions
```

因此，只要你的服务端兼容 OpenAI Chat Completions 格式，就可以通过修改配置文件接入。

例如：

- OpenAI 官方接口
- 各类兼容 OpenAI API 格式的代理服务
- 自部署网关
- 其他提供 `/v1/chat/completions` 兼容能力的平台

### 2.3 Skill 机制

你可以将一个新的 Python 文件放进 `skills` 目录中，让 Agent 在启动时自动加载。

每个 Skill 模块至少需要提供：

- `SKILL_NAME`
- `SKILL_DESCRIPTION`
- `INPUT_SCHEMA`
- `run(args, context)`

Agent 会把 Skill 暴露成可调用工具，供模型决定何时使用。

## 3. 环境要求

- Python 3.10 或更高版本
- 纯终端运行
- 可访问一个 OpenAI 兼容 API 服务

## 4. Windows 运行方法

### 4.1 复制配置文件

在项目根目录下执行：

```powershell
copy config.example.json config.json
```

然后编辑 `config.json`，填入你的 API 信息。

### 4.2 启动交互式 Agent

```powershell
python agent.py --config config.json
```

### 4.3 单次提问后退出

```powershell
python agent.py --config config.json --prompt "请列出当前目录并说明有哪些文件"
```

### 4.4 交互模式内置命令

- `/tools`：查看当前可用工具
- `/skills`：查看当前已加载 Skill
- `/reload-skills`：重新加载 Skills
- `/history-info`：查看当前会话历史信息
- `/clear-history`：清除当前会话历史
- `/exit` 或 `/quit`：退出

### 4.5 指定会话 ID

```powershell
python agent.py --config config.json --session-id work-001
```

### 4.6 启动前清空历史

```powershell
python agent.py --config config.json --session-id work-001 --clear-history
```

## 5. 配置文件说明

示例文件：`config.example.json`

完整示例：

```json
{
  "model": "gpt-4o-mini",
  "api_key": "YOUR_API_KEY",
  "base_url": "https://api.openai.com/v1",
  "timeout_seconds": 120,
  "max_steps": 8,
  "system_prompt": "You are a helpful terminal agent. Use tools when needed, keep file operations safe, and explain your work clearly.",
  "skills_dir": "skills",
  "allow_paths": [
    "."
  ],
  "default_headers": {},
  "persist_history": true,
  "history_dir": ".agent_sessions",
  "session_id": "default",
  "command_execution_enabled": true,
  "command_timeout_seconds": 30,
  "command_max_output_chars": 4000,
  "command_working_directory": ".",
  "command_allowlist": []
}
```

### 5.1 配置项解释

- `model`
  - 要调用的模型名称
  - 必填

- `api_key`
  - API Key
  - 如果留空，会自动尝试读取环境变量 `OPENAI_API_KEY`

- `base_url`
  - OpenAI 兼容接口基础地址
  - 例如 `https://api.openai.com/v1`
  - 程序会自动拼接为 `{base_url}/chat/completions`

- `timeout_seconds`
  - HTTP 请求超时时间，单位秒

- `max_steps`
  - 一轮问答中允许模型连续调用工具的最大次数
  - 用于防止无限循环

- `system_prompt`
  - 系统提示词
  - 你可以根据需要调整 Agent 风格和行为

- `skills_dir`
  - Skills 所在目录
  - 默认值为 `skills`

- `allow_paths`
  - Agent 允许操作的路径白名单
  - 建议保持为当前项目目录，避免误操作

- `default_headers`
  - 额外 HTTP 请求头
  - 如果某个兼容服务要求附加 Header，可以在这里配置

- `persist_history`
  - 是否启用会话历史持久化
  - 为 `true` 时，Agent 会在每轮成功对话后把历史保存到本地

- `history_dir`
  - 会话历史保存目录
  - 默认值为 `.agent_sessions`

- `session_id`
  - 当前会话 ID
  - 不同 `session_id` 会对应不同历史文件

- `command_execution_enabled`
  - 是否允许 Agent 执行终端命令
  - 如不需要，建议改为 `false`

- `command_timeout_seconds`
  - 命令执行超时时间，单位秒

- `command_max_output_chars`
  - 命令输出最大保留字符数
  - 超出部分会被截断

- `command_working_directory`
  - 命令执行的工作目录
  - 必须位于 `allow_paths` 白名单内

- `command_allowlist`
  - 可选的命令白名单
  - 为空时表示不限制具体命令名
  - 如果填写，例如 `["python", "dir", "type"]`，则只有这些命令允许执行

### 5.2 常见改法

#### 切换 Base URL

```json
{
  "base_url": "https://your-api.example.com/v1"
}
```

#### 切换模型

```json
{
  "model": "your-model-name"
}
```

#### 使用环境变量保存 API Key

配置文件中写空：

```json
{
  "api_key": ""
}
```

Windows PowerShell 中设置：

```powershell
$env:OPENAI_API_KEY="YOUR_API_KEY"
python agent.py --config config.json
```

#### 关闭命令执行

```json
{
  "command_execution_enabled": false
}
```

#### 开启多会话历史

```json
{
  "persist_history": true,
  "history_dir": ".agent_sessions",
  "session_id": "project-a"
}
```

也可以直接通过命令行覆盖：

```powershell
python agent.py --config config.json --session-id project-a
```

#### 为命令执行设置白名单

```json
{
  "command_allowlist": ["python", "cmd"]
}
```

## 6. Skill 开发说明

### 6.1 示例 Skill

当前仓库自带示例：`skills/text_summary.py`

它用于统计文本的：

- 行数
- 单词数
- 字符数

### 6.2 新增一个 Skill

在 `skills` 目录中新建一个 Python 文件，例如 `skills/my_skill.py`：

```python
SKILL_NAME = "my_skill"
SKILL_DESCRIPTION = "Do something useful."
INPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "text": {"type": "string"}
    },
    "required": ["text"],
    "additionalProperties": False
}


def run(args, context):
    text = args["text"]
    return {
        "received": text,
        "workspace_root": context.get("workspace_root")
    }
```

保存后，在交互模式内输入：

```text
/reload-skills
```

然后模型就可以把这个 Skill 当作工具来调用。

## 7. 设计说明

### 7.1 为什么尽量只用标准库

你的要求是尽量减少第三方库依赖，并且在纯终端环境中运行。

因此本项目使用了：

- `urllib.request` 处理 HTTP 请求
- `json` 处理配置和接口响应
- `pathlib` 处理跨平台路径
- `importlib` 动态导入 Skill
- `unittest` 做基础测试

### 7.2 Windows 兼容性

代码中已经尽量使用 `pathlib.Path` 做路径处理，因此在 Windows 上不依赖 `/` 风格路径。

只要满足：

- 安装了 Python 3.10+
- 能访问目标 API
- 正确填写配置文件

就可以直接运行。

### 7.3 文件操作安全策略

Agent 的文件操作受 `allow_paths` 限制。

也就是说，只有白名单路径内的文件和目录才允许被读写删除。这样可以减少模型误操作其他目录的风险。

### 7.4 命令执行策略

Agent 现在支持 `run_command` 工具，但默认仍然是“受控执行”，不是无限制 Shell。

当前控制项包括：

- 由 `command_execution_enabled` 控制是否开启
- 在 `command_working_directory` 中执行
- `command_working_directory` 必须位于 `allow_paths` 中
- 由 `command_timeout_seconds` 控制最长执行时间
- 由 `command_max_output_chars` 限制输出长度
- 可通过 `command_allowlist` 做命令白名单限制

建议在生产环境中：

- 关闭命令执行，或者
- 配置严格白名单

### 7.5 会话历史持久化

如果启用了 `persist_history`，则 Agent 会把成功对话后的消息保存到：

```text
{history_dir}/{session_id}.json
```

这样在下次使用同一个 `session_id` 启动时，会自动恢复之前的上下文。

适用场景：

- 长任务连续处理
- 多次启动后保留上下文
- 不同任务使用不同会话 ID 隔离历史

## 8. 测试与检查

### 8.1 语法检查

可执行：

```powershell
python -m py_compile agent.py agent_core\__init__.py agent_core\agent.py agent_core\client.py agent_core\config.py agent_core\skill_loader.py agent_core\tools.py skills\__init__.py skills\text_summary.py tests\test_smoke.py
```

### 8.2 基本逻辑测试

可执行：

```powershell
python -m unittest discover -s tests -v
```

当前测试覆盖了：

- 配置加载
- Skill 自动加载
- 文件读写能力
- 路径白名单限制
- 命令执行工具
- 会话历史保存与恢复

## 9. 已知限制

- 当前使用的是非流式输出
- 当前没有实现多轮会话历史持久化
- 命令执行能力当前仍然是受控版本，不是完整终端代理
- 当前没有实现复杂审批机制
- 依赖模型正确理解并调用工具
- 不同 OpenAI 兼容平台在响应字段细节上可能略有差异

如果后续需要，可以继续扩展：

- 流式输出
- 更完整的会话记忆
- 命令执行工具
- 更细粒度权限控制
- YAML 配置支持
- 日志与审计能力

## 10. 第三方依赖说明

当前版本：

- 不依赖任何第三方库

如果未来你要接入更复杂的功能，例如：

- 流式响应
- 更高级的重试机制
- 更复杂的工具编排

可以再考虑引入额外依赖，但当前仓库中没有强制第三方依赖。

## 11. 快速开始

```powershell
copy config.example.json config.json
notepad config.json
python agent.py --config config.json
```

如果你想马上做一个简单测试，可以在启动后输入：

```text
请读取 README.md，并总结这个项目支持哪些能力。
```

## 12. 后续可扩展方向

你可以在当前基础上继续加入：

- 命令执行工具
- 多 Agent 协作
- 插件市场式 Skill 管理
- 对话历史持久化
- 任务计划与执行状态跟踪
- 面向企业网关的认证适配
