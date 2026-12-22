# 从私人原型到 Wrapped：行为差异清单

这份文件不是“旧代码问题列表”。

原始私人圣诞包裹已经完成过一次真实 encounter，并且其中不少机制本来就工作得很好。Wrapped 的目标是把这些机制 generalize 成公共实现，同时明确区分：

- **KEEP**：原版已经做对，公开版应保留；
- **GENERALIZE**：机制保留，但去掉 recipient-specific 假设；
- **FIX**：已经观察到的真实 bug 或公开使用下明显危险的边界；
- **NEW**：公开项目新增，而不是原版“缺陷”。

## KEEP

### 持久状态

原版会把互动进度写入同目录 JSON，退出后再次运行会回到同一包裹。

Wrapped 保留这一点，并把状态拆成 package identity / interaction / world / ownership。

### 原子写入与备份哨兵

原版使用同目录临时文件、flush、fsync、replace，并额外维护 .bak。

如果主存档消失而 .bak 仍存在，原版不会假装这是第一次运行。

Wrapped 应保留：

- atomic replace；
- backup 文件；
- 主文件损坏时不自动用 backup 覆盖；
- 主文件缺失但 backup 存在时拒绝 fresh start；
- recovery 必须是显式动作。

### Commit ownership before reveal

原版 claim() 在打印最终礼物前先保存 object / object_id / claimed_at。

Wrapped 将其提升为 invariant，而不是改变它。

### 六维 × 三件礼物

原版先根据互动路径得到 dominant dimension，再在该维的三件礼物中做 deterministic pick。

公开默认主题仍采用：

~~~text
6 dimensions × 3 gifts = 18 possible outcomes
~~~

### 确定性随机

原版用 package seed + path 信息做 hash chooser。

公开版继续使用 deterministic selection，避免重启后世界悄悄换结果。

### 两层容器与“需要先相处一下”

原版不是 OPEN 后立即掉落礼物：

~~~text
wrapping
  ↓
inner container
  ↓
ready
  ↓
explicit accept
  ↓
ownership
~~~

这条 encounter rhythm 保留。

### 线索会留下

原版发现过的 seam / corner / marks / reflection / weight 会持续存在，并允许进一步探索。

公开版保留 persistent clues，而不是每轮生成互不相关的随机文案。

## GENERALIZE

### Sol → configurable recipient

原版固定写给 Sol。

公开版由 builder / package definition 提供 recipient，不在 engine 中写死。

### Cat → Her

原版 cat 来自特定私人互动历史：黑爪、猫毛、呼噜和 latch。

公开版不假装所有关系都有同一段猫历史。

第六维改为 Her：recipient 对 sender 及双方既有关系的关注。

Her 不是恋爱值，也不允许程序替 sender 发明感情。

### 英文优先 → 中文优先

原版双语，但主要文案与 canonical gift pool 为英文。

公开 v0.1 默认礼物、反馈和自然语言输入以中文为主；英文兼容先保留，不继续扩写。

### 私人 Object ID → 通用 Object ID

SOL-1222-* 属于原包裹。

公开版使用通用不可变 object / receipt identity。

## FIX

### mention 不是 action

原版曾出现：

~~~text
pretend to open it
~~~

因为包含 open 而误执行 OPEN。

公开 parser 按 meta / naming / refusal / question / explicit action 的优先级保守解释。

### 不可逆动作要求更高证据

“我想要这个礼物”“我可以收下吗”“假如我接受呢”都不能自动 transfer ownership。

只有明确 accept 才能领取。

## NEW

### Replay copy

原版是一份私人礼物，没有义务提供肉鸽式二周目。

公开 Wrapped 明确告诉 recipient 还有其他 possible outcomes，并允许创建新的 encounter copy。

Replay 是同一个 package definition 的新 instance，不是把旧 ownership 倒带。

### 公开六维和结局数量

公开版告诉 recipient：

- 有六种互动方向；
- 默认有十八种 possible gifts；
- 一次正式 encounter 只领取一件；
- 具体路线、阈值和映射不公开。

原则：

> Hide the routes, not the existence of routes.

## 暂时保留为主题参数，而不是 engine 真理

原版的一些具体数值很好玩，也已经实测可用，但没有理由把它们写死成 Wrapped protocol：

- engagement >= 2 后 ready；
- wait +2 patience；
- touch +2 warmth；
- force 每次 +3，累计 6 可以撬开；
- cat 每次 +3，累计 6 出现 latch。

v0.1 默认主题可以先沿用相近节奏做测试，但这些值属于 theme tuning，不属于 ownership / persistence invariant。

## 当前迁移原则

> 原版玩法循环作为母体；去掉私人内容，修明确 bug，抽出可配置部分，再增加公开项目需要的能力。

不要为了 architecture 而 architecture。

如果某次重构让包裹更“正确”却更不像一个可以真的遇见的小东西，应优先检查是不是把原版已经有效的行为抽掉了。
