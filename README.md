# 眠屿 · 干预跟踪 MCP 服务 (intervention-tracker-mcp)

长程 28 天干预任务跟踪 + 定时任务注册。基于官方 MCP SDK（`FastMCP`，兼容 1.x / 2.x）。

## 五个工具

| 工具名 | 用途 | 入参 | 出参 |
|---|---|---|---|
| `create_cycle` | 创建干预周期 | `user_id`, `plan` | `task_id`, `duration_days`, `status` |
| `log_checkin` | 记录每日打卡 | `user_id`, `date`, `answers` | `logged`, `day_index` |
| `query_log` | 查询周期日志 | `user_id`, `date_range`(7d/28d) | `week_log`, `days` |
| `adjust_plan` | 方案调整留痕 | `user_id`, `plan_v`, `decision`, `rationale` | `adjusted`, `plan_version`, `decision` |
| `scheduler.register_task` | 定时任务注册 | `user_id`, `task_type`, `execute_at` | `followup_scheduled` |

`decision` 取值：TAPER / SIMPLIFY / ADJUST / REFER / COACH；REFER 会把周期置为 suspended（转介真人）。

## 状态结构

`task_id` / `user_id` / `plan_version` / `start_date` / `day_index` / `duration_days=28` / `status` / `last_checkin` / `missed_days` / `weekly_decisions[]`

演示用进程内存储；实际接结构化 DB / AgentArts 对象管理（SleepProfile / CheckinRecord / InterventionLog schema）。

## 本地运行

```bash
pip install -e .
python -m intervention_tracker_mcp
```

## 魔搭 Stdio 配置

```json
{
  "mcpServers": {
    "intervention-tracker-mcp": {
      "command": "uvx",
      "args": ["intervention-tracker-mcp==0.1.0"]
    }
  }
}
```

## 发布到 PyPI

```bash
python -m pip install build twine
python -m build
python -m twine upload dist/* --config-file ~/.pypirc
```
