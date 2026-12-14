"""眠屿 · 干预跟踪 MCP 服务 (intervention-tracker-mcp)

长程 28 天干预任务跟踪 + 定时任务注册。五个工具：
1. create_cycle              创建干预周期
2. log_checkin               记录每日打卡
3. query_log                 查询周期日志
4. adjust_plan               方案调整留痕
5. scheduler.register_task   定时任务注册

状态结构：task_id / user_id / plan_version / start_date / day_index /
duration_days=28 / status(active/suspended/completed) / last_checkin /
missed_days / weekly_decisions[{week,eff,adh,action,plan_v}]。

数据为进程内演示存储（实际接结构化 DB / AgentArts 对象管理），不依赖外部网络。
"""

import json
import time
from datetime import datetime

try:
    from mcp.server.fastmcp import FastMCP  # mcp 1.x
except ImportError:
    from mcp.server.mcpserver import MCPServer as FastMCP  # mcp 2.x

mcp = FastMCP("InterventionTrackerMCP")

# 演示用内存存储：user_id -> task state / logs / scheduled tasks
_TASKS: dict = {}
_LOGS: dict = {}
_SCHEDULE: dict = {}
DECISIONS = {"TAPER", "SIMPLIFY", "ADJUST", "REFER", "COACH"}


@mcp.tool(name="create_cycle")
def create_cycle(user_id: str, plan: dict) -> dict:
    """方案生成后建立 28 天干预周期（灯塔调用）。

    Args:
        user_id: 平台注入
        plan: plan_json 方案对象
    """
    task_id = "CYCLE-" + str(int(time.time() * 1000))
    _TASKS[user_id] = {
        "task_id": task_id,
        "user_id": user_id,
        "plan_version": plan.get("version", "plan_v1"),
        "start_date": plan.get("start_date", datetime.now().strftime("%Y-%m-%d")),
        "day_index": 0,
        "duration_days": 28,
        "status": "active",
        "last_checkin": "",
        "missed_days": 0,
        "weekly_decisions": [],
    }
    _LOGS.setdefault(user_id, [])
    return {"task_id": task_id, "duration_days": 28, "status": "active"}


@mcp.tool(name="log_checkin")
def log_checkin(user_id: str, date: str, answers: dict) -> dict:
    """记录每日打卡（灯塔/守夜人 wf_checkin）。"""
    if user_id not in _TASKS:
        return {"logged": False, "reason": "no_active_cycle"}
    entry = {"date": date, "answers": answers}
    _LOGS[user_id].append(entry)
    st = _TASKS[user_id]
    st["last_checkin"] = date
    st["day_index"] = len(_LOGS[user_id])
    st["missed_days"] = 0
    return {"logged": True, "day_index": st["day_index"]}


@mcp.tool(name="query_log")
def query_log(user_id: str, date_range: str = "7d") -> dict:
    """查询周期日志（灯塔 wf_weekly_review 节点①）。"""
    logs = _LOGS.get(user_id, [])
    window = 7 if date_range == "7d" else (28 if date_range == "28d" else 7)
    week = logs[-window:]
    return {
        "week_log": json.dumps({"user_id": user_id, "range": date_range,
                                "days": len(week), "records": week}, ensure_ascii=False),
        "days": len(week),
    }


@mcp.tool(name="adjust_plan")
def adjust_plan(user_id: str, plan_v: str, decision: str, rationale: str) -> dict:
    """方案调整留痕；高危调整需决策合法 + 理由非空（灯塔周复盘后）。"""
    if decision not in DECISIONS:
        return {"adjusted": False, "reason": "invalid_decision"}
    if not rationale.strip():
        return {"adjusted": False, "reason": "rationale_required"}
    st = _TASKS.get(user_id)
    if not st:
        return {"adjusted": False, "reason": "no_active_cycle"}
    st["plan_version"] = plan_v
    st["weekly_decisions"].append({
        "week": (st["day_index"] // 7) + 1,
        "eff": None, "adh": None, "action": decision, "plan_v": plan_v,
        "rationale": rationale,
    })
    if decision == "REFER":
        st["status"] = "suspended"
    return {"adjusted": True, "plan_version": plan_v, "decision": decision}


@mcp.tool(name="scheduler.register_task")
def register_task(user_id: str, task_type: str = "next_day_followup",
                  execute_at: str = "") -> dict:
    """登记次日回访 / 长程打卡与复盘定时事件。

    灯塔侧事件：21:30 evening_checkin、06:30 morning_pull、
    22:30 wind_down、每周日 20:00 weekly_review。
    """
    key = user_id
    _SCHEDULE.setdefault(key, [])
    _SCHEDULE[key].append({"task_type": task_type, "execute_at": execute_at})
    return {"followup_scheduled": True, "task_type": task_type,
            "execute_at": execute_at, "queued": len(_SCHEDULE[key])}
