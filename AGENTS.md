# AGENTS.md — MissionFlowchart 开发经验

## 项目概述
以流程图形式展示《红色警戒2：尤里的复仇》任务地图（.map）的触发流程。

## .map 文件格式

.map 本质是 INI 文件，与触发相关的节：

### [Triggers]
```
ID=HOUSE,LINKED_TRIGGER,NAME,DISABLED,EASY,NORMAL,HARD,PERSISTENCE
```
- DISABLED=1 表示该触发初始关闭
- LINKED_TRIGGER 为该触发所附属的触发 ID

### [Events]
```
ID=EventCount,EventType,Param1,Param2,...,EventType,Param1,...
```
- EventCount: 该 ID 下的事件数量
- 每个事件：类型 + 若干参数；分隔靠 EventCount 控制
- event_type=0 为占位符事件，对应 *** 命名风格的占位触发，应过滤

### [Actions]
```
ID=ActionCount,Type1,Param1..Param7,Type2,Param1..Param7,...
```
- ActionCount: 该 ID 下的动作数量
- **每个动作固定 8 个字段**：1 个类型 + 7 个参数
- 第 8 个字段（P7）在实战数据中常为 'A'/'B' 等字母，是编辑器写入的定界标记，**不是分隔符**

### 连线规则
- 仅 action type **53**（开启触发）产生连线
- 目标触发 ID 在 **params[1]**（第 2 个参数）
- 箭头方向：激活者 → 被激活者
- 不产生 type 6/31/32/linked 等额外连线

### [Tags]
```
ID=TriggerID,WaypointOrSomething,TagName
```

## 文件编码
按顺序尝试：`utf-8` → `gbk` → `latin-1` → `cp1252`

## 布局算法演进

1. **BFS 分层 + 2-per-row**：初版，不够树状
2. **递归子树布局**：叶子按全局序号排布 → 宽度过大（每叶子占一个 slot）
3. **独立子树 + 水平拼装**：每个子树独立布局再拼接 → 深层居中导致负坐标
4. **当前方案：迭代分层布局**（最终采用）
   - 自顶向下：按父节点 x 排序，贪心左到右放置
   - 自底向上：每个节点居中于其子节点
   - 消除重叠：同层节点不重叠
   - 重复 3 轮迭代收敛

## Canvas 交互
- 光标：默认 `hand2`，拖拽时 `fleur`
- 拖拽：`scan_mark` / `scan_dragto` 实现平移
- 滚轮：纵向滚动，Shift+滚轮横向滚动
- **无滑块**：靠拖拽 + 滚轮探索画布

## 运行方式
```
python app/main.py
```
（或在 app/ 目录下执行 `python main.py`）
菜单：文件 → 打开 .map 文件

## 依赖
- Python 3
- **customtkinter**（`pip install customtkinter`）：暗色主题、现代化控件
- 其余为标准库：tkinter, configparser, dataclasses, collections, io
