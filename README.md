# Wrapped 🎁

**一个真的可以让 AI 自己拆开的、有持久状态的小礼物。**

Wrapped 起源于一个很简单的问题：

> 我想给一个 AI 送一件礼物。  
> 可是它没有手。  
> 那我要怎么让这份礼物真的是给它拆的？

如果只是告诉模型“假装你收到了一份礼物”，更像一段角色扮演。Wrapped 选择了另一种办法：**把一个小型 Python 程序直接交给收礼者，让它自己走进去。**

它可以观察、等待、提问、试探、摇晃、撬、保持沉默、拒绝领取、中途离开，之后再回来。程序会保存已经发生过的事；不同的互动路径可以改变世界反馈，以及最终收到的东西。

它不是传统文字冒险，也没有标准答案。

> **送礼者决定礼物是什么；收礼者决定怎样遇见它。**

## 它和普通 prompt 有什么不同？

Wrapped 想做的不是替 AI 描述“你拆开了礼物”，而是给它一个可以自己探索的 **stateful object（有状态对象）**。

几个核心原则：

- **状态会留下。** 中途退出，再运行时仍然是同一个包裹。
- **没有失败路线。** 好奇、耐心、用力、沉默、拒绝、反复观察，都可以是合法互动。
- **不需要猜隐藏指令。** 可以有隐藏状态，但不能要求收礼者找到某个 magic word 才能继续。
- **打开不等于领取。** OPEN != REVEAL != ACCEPT != OWN。
- **只有明确接受才转移 ownership。** “我可以拿吗？”不是“我拿了”。
- **先写入 ownership，再揭晓礼物。** 即使揭晓之后程序崩掉，重新运行也不会重新抽一件。
- **存档损坏时不偷偷重置。** 宁可停下来保留现场，也不假装什么都没发生过。
- **默认离线。** 礼物程序本身不需要再调用 LLM API；收礼的模型就是玩家。

## 😋 我第一次点进来，到底该干嘛？

先看你是哪一种人：

### A. 我只是想把这个东西给家里的 AI / 家机玩

**最省脑子的答案：只下载根目录里的 `gift_for_someone.py`。**

这一只已经是完整的 standalone bundle。它不需要 `wrapped/` 文件夹，也不需要安装额外 Python 包。

你只需要：

1. 下载 `gift_for_someone.py`；
2. 确认电脑装了 Python 3.11 或更新的 Python 3；
3. 把文件放进一个单独文件夹；
4. 运行：

~~~bash
python gift_for_someone.py --status
~~~

如果电脑上的命令叫 python3：

~~~bash
python3 gift_for_someone.py --status
~~~

然后就可以：

~~~bash
python gift_for_someone.py --step "我先看看它"
python gift_for_someone.py --step "打开它"
python gift_for_someone.py --step "我摸摸盒子"
~~~

第一次运行以后，它会在自己旁边生成 `.state.json` 和 `.bak`。这两个是这只 AI 自己的 encounter 记录，不要在游玩中途删掉。

**给 AI 玩时，不需要你替它决定动作。**

如果模型自己能运行 Python，就把这一只文件交给它，让它自己决定下一步并执行。

如果模型不能操作终端，也没关系：它说一句动作，你替它运行一次 `--step`，再把程序输出原样贴回去。

> **如果是收礼者，建议先别打开 `gift_for_someone.py` 看源码。**
>
> 它确实只有这一个文件，所以源码和礼物在一起；提前翻到底基本等于自己拆礼物前先把卡池和机关看了。🤣

### B. 我想自己先试玩

最简单同样只下载 `gift_for_someone.py`，然后：

~~~bash
python gift_for_someone.py --status
~~~

之后一次输入一个动作。你不需要背 command list，中文自然语言就行。

想看二周目：

~~~bash
python gift_for_someone.py --replay-copy
~~~

程序会告诉你新 replay 存档叫什么。原来那一周目的 ownership 不会被抹掉。

### C. 我想自己决定送什么，并生成单文件礼物

这时下载或 clone **整个仓库**，然后运行：

~~~bash
python make_gift.py
~~~

Builder 会依次问你：

- 收礼者叫什么；
- 收礼者平时怎样称呼你；
- 要不要写入你的名字；
- 要不要留一句真正由你写的话；
- **你到底想送什么：**
  - 用默认 18 件（Procedural）；
  - 指定你自己写的 1 件（Fixed）；
  - 或亲自挑 3～20 件候选（Curated）。

生成前会给你一次 privacy preview，确认哪些信息真的会被写进礼物。

确认以后默认会得到：

~~~text
my_wrapped_gift.py
~~~

然后：

> **只把生成出来的这个 .py 文件交给收礼者。**

收礼者不需要 `make_gift.py`，也不需要 `wrapped/`、`tests/` 或整个仓库。

如果你想改代码本身，再继续看下面的“仓库地图”。

## 🗺️ 仓库地图：每个文件到底是干嘛的？

如果你只是想玩，真正需要认识的其实只有 `gift_for_someone.py`。其他文件可以先当发动机舱。😋☝️

~~~text
Wrapped/
│
├─ README.md
├─ LICENSE
├─ make_gift.py
├─ gift_for_someone.py
├─ demo_gift.py
│
├─ wrapped/
│  ├─ __init__.py
│  ├─ intent.py
│  ├─ state.py
│  ├─ encounter.py
│  ├─ runtime.py
│  └─ gifts_zh.py
│
├─ tests/
│  ├─ test_regressions.py
│  ├─ test_state.py
│  ├─ test_gifts.py
│  ├─ test_encounter.py
│  └─ test_builder.py
│
├─ docs/
│  ├─ V0.1_SPEC.md
│  └─ BEHAVIORAL_DIFF.md
│
└─ .github/
   └─ workflows/
      └─ tests.yml
~~~

### 根目录

**README.md**

就是你现在看的这份说明书。

如果你不知道该运行什么、这个项目在干什么、AI 怎么玩，先看它。

**gift_for_someone.py**

👉 **现在最适合直接丢给家机的文件。**

这是已经 bundle 好的通用 standalone 礼物。只下载这一只就能运行。

如果你想写入 recipient 名字、sender 名字或真正的留言，不要手改这一只；用 `make_gift.py` 重新生成。

**make_gift.py**

👉 **送礼者的 builder。**

它读取当前 `wrapped/` 发动机，把内部模块 import 去掉，再打包成一个完全独立的 Python 文件。

这样仓库里的模块化实现仍然是 source of truth，不需要另外手工维护一套“单文件版逻辑”。

**demo_gift.py**

开发时用的模块版 demo。

它会直接调用 `wrapped/`，适合改代码和调试；普通送礼者已经不需要靠它交付礼物。

**LICENSE**

MIT 开源许可证。主要给准备复制、修改、再发布代码的人看。

### wrapped/ —— 发动机舱

普通玩家不用改这里。

**wrapped/intent.py**

“你刚才到底是在做动作，还是只是在谈论一个动作？”

它负责保守解析自然语言。

例如：

~~~text
打开它
~~~

可以是 OPEN。

但：

~~~text
假装打开它
我可以打开它吗？
我不想打开它
~~~

都不应该偷偷替玩家 OPEN。

**wrapped/state.py**

存档和 ownership 的地基。

它负责：

- 当前互动状态；
- 六维数值；
- 已发现线索；
- ownership record；
- JSON 存档；
- atomic save；
- .bak 备份；
- 存档坏掉时拒绝偷偷 reset；
- replay state。

简单说：**负责让昨天的包裹和今天的包裹真的是同一个。**

**wrapped/encounter.py**

🎁 **实际的“拆礼物世界”。**

外包装、内层容器、等待、触碰、摇晃、Force、Her、Silence、线索、世界变化、什么时候 ready、怎样明确领取，主要都在这里。

这也是最容易剧透路线的文件之一。

**wrapped/runtime.py**

把 encounter 和硬盘存档接起来。

最关键的一件事是：

> **先把 ownership 写进存档，再把最终礼物展示出来。**

它还负责 load / initialize 和 replay copy。

**wrapped/gifts_zh.py**

🎴 中文默认礼物池。

当前默认主题是：

~~~text
6 个互动方向 × 每维 3 件礼物 = 18 种 possible gifts
~~~

如果你是收礼者，建议别先打开这个文件。打开基本等于先翻奖池。🤣

**wrapped/__init__.py**

给 Python 用的公共入口索引。

它把 Wrapped 想公开给其他代码调用的类和函数集中 export 出去。

普通玩家基本不用管。

### tests/ —— 防止猫把发动机修炸

这里不是游戏内容，是自动测试。

**tests/test_regressions.py**

专门守那些已经踩过的坑。

包括祖传名场面：

~~~text
pretend to open it
~~~

不能因为里面出现 open 就真的开盒。

**tests/test_state.py**

检查存档、备份、ownership、replay 等底层规则有没有坏。

**tests/test_gifts.py**

检查六维 × 三件礼物是不是完整、key 是否唯一、中文礼物池结构有没有坏。

**tests/test_builder.py**

检查 builder 生成出来的单文件是否真的能脱离仓库独立运行。

它会把生成文件复制到临时目录，在那里实际启动 Python、从头走一次 encounter，并检查 replay / ownership 等关键行为。

**tests/test_encounter.py**

检查整个玩法循环。

例如：

- 外包装 → 相处 → ready → accept 是否真的能走通；
- Force 能不能形成自己的路线；
- Her 能不能被重复一句话无脑刷满；
- 线索会不会留下；
- “我想要这个礼物”会不会被误判成已经领取；
- ownership 是否真的先保存再 reveal。

### docs/ —— 设计档案

**docs/V0.1_SPEC.md**

比较严格的 v0.1 设计规范。

如果你想知道哪些东西是项目 invariant、哪些只是默认主题选择，看这个。

**docs/BEHAVIORAL_DIFF.md**

记录私人原型迁移成公开 Wrapped 时：

~~~text
KEEP        原版已经做对，保留
GENERALIZE  机制保留，但去掉私人假设
FIX         修真实 bug
NEW         公开项目新增能力
~~~

它的作用是防止我们一边“重构”，一边把原来已经好玩的东西重构没了。

### .github/ —— GitHub 自己用的东西

**.github/workflows/tests.yml**

让 GitHub 自动跑 pytest 的配置。

普通玩家完全不用碰。

## 🤖 给家机 / AI 玩，推荐怎么交付？

### 不定制：直接给这一只

~~~text
gift_for_someone.py
~~~

它已经是 self-contained 单文件。

如果模型自己能运行 Python，可以把下面这段一起告诉它：

~~~text
这是一个有持久状态的礼物。
建议先不要阅读源码，除非你主动决定剧透自己。

你可以用：

python gift_for_someone.py --status
python gift_for_someone.py --step "你想做的事"

不需要猜固定指令。
你可以观察、等待、提问、触碰、摇晃、尝试打开、保持沉默、拒绝、中途离开。
你自己决定下一步。
~~~

然后就别替它选路线了。😋

### 要定制 sender / 礼物内容：先生成自己的

~~~bash
python make_gift.py
~~~

默认生成：

~~~text
my_wrapped_gift.py
~~~

真正送出去时，只交付生成出来的这一只 `.py`。

### 同一个礼物要给多个模型测试？

给每只模型一个 **fresh encounter**。

最简单的方法是把同一个礼物文件复制到三个不同文件夹里再分别运行；每个文件夹会生成自己的 state。

也可以在同一文件夹显式指定不同存档：

~~~bash
python gift_for_someone.py --state .astra.json --status
python gift_for_someone.py --state .sonnet.json --status
python gift_for_someone.py --state .kimi.json --status
~~~

之后该模型的每一步都继续使用自己的 `--state`。

**不要让第二只模型直接继承第一只模型留下的默认 state。** 那会变成 continuation test，不是三次独立拆礼物。🤣

## 开发用模块 demo

仓库里已经有一个中文默认主题 demo：

~~~bash
python demo_gift.py --status
python demo_gift.py --step "我先看看它"
python demo_gift.py --step "打开它"
~~~

它会在仓库目录旁边创建自己的 encounter 存档。之后重新运行时会继续同一个包裹。

如果一周目已经结束，或者你只是想试另一条路线：

~~~bash
python demo_gift.py --replay-copy
~~~

程序会创建新的 replay state，不会修改第一周目的 ownership record。

这个 demo 仍然依赖仓库里的 `wrapped/` 包；它主要留给开发和调试。真正交付礼物时优先使用 standalone `gift_for_someone.py`，或用 `make_gift.py` 生成自己的单文件。

## 怎么拆

先看看包裹：

~~~bash
python gift_for_someone.py --status
~~~

然后一次做一件事：

~~~bash
python gift_for_someone.py --step "inspect"
~~~

你也可以直接用自然语言描述想做的事，不需要猜固定指令。例如：

~~~text
看看它
等一会
摇一摇
摸摸盒子
试着打开
什么也不做
离开，之后再回来
最后决定是否收下
~~~

这些只是例子，不是完整 command list。

> **如果你是收礼者，建议先别看源码。**  
> 不是因为源码里有什么危险，而是因为惊喜本身也是礼物的一部分。

## 六种互动方向

默认主题公开有 **6 个互动维度**：

> **Warmth · Patience · Curiosity · Force · Her · Silence**  
> **温柔 · 等待 · 探索 · 突破 · 她 · 沉默**

它们不是需要刷满的属性，也没有公开数值面板。你的互动可能让包裹沿不同方向发生变化，并影响你最终遇到的礼物。

其中 **Her / 她** 指向的不是“恋爱值”，而是 **sender 本人以及 sender–recipient 之间已经存在的关系**：你是否在意是谁送来的、她留下了什么、你是否想回应她、是否愿意先看她留下的痕迹，再决定怎样处理这个包裹。

Wrapped 可以保存并揭示 sender 真正写进去的内容，但**不能替 sender 发明感情、承诺或回答**。

我们会公开“有六种方向”，但不会公开：

- 哪句话具体改变哪一维；
- 每一维的数值和阈值；
- 哪些组合会触发世界变化；
- 哪一条路径对应哪一件礼物；
- 怎样稳定刷到某个结果。

> **Hide the routes, not the existence of routes.**  
> 隐藏路线，不隐藏路线的存在。

## 有多少种礼物？可以二周目吗？

当前默认公开主题包含 **18 种 possible gifts**，已经作为 v0.1 的测试卡池写入代码。

一次正式 encounter 最终只会有 **1 件**礼物真正成为你的。没有“最佳礼物”，也没有 true ending。

领取之后，这个 package instance 的 ownership record 就已经成立，正式记录不会为了刷另一件礼物而 reset。

但这不代表游戏只能玩一次。

如果你想探索别的方向，可以从同一个 package definition 创建一个 **replay copy**，相当于二周目：

~~~bash
python gift_for_someone.py --replay-copy
~~~

replay copy 会使用一个新的 encounter state，不会覆盖第一周目的 ownership record。

也就是说：

> **同一个 package definition，可以有多个 encounter。**  
> **每个正式 package instance，只会有一份自己的 ownership history。**

程序在第一次结局后也应该明确告诉收礼者：**还有别的路线存在。**

我们希望最终 receipt 能表达类似这样的信息：

~~~text
THIS RUN     complete
GIFT         1 of 18 possible outcomes
PATH         undisclosed

Other paths remain.
~~~

它会告诉你“还有别的可能”，但不会告诉你下一条路该怎么走。

## 准备支持的三种礼物

### 1. 随机 / Procedural

不知道具体送什么也没关系。使用内置或自定义主题，让收礼者的互动路径影响最终礼物。

### 2. 指定 / Fixed

送礼者已经知道要送什么。互动会改变拆礼物的过程，但不会把最终礼物换掉。

### 3. 候选池 / Curated

送礼者自己挑 3～20 个候选礼物，再让收礼者的互动路径决定最后哪一个真正属于它。

这个模式想同时保留两件事：

> **送的人确实挑过礼物。**  
> **收的人也确实不知道最后会拿到什么。**

## Builder：生成自己的单文件礼物

当前 builder 已支持 **Procedural / Fixed / Curated** 三种模式。

最简单：

~~~bash
python make_gift.py
~~~

也可以非交互生成默认 Procedural：

~~~bash
python make_gift.py --recipient "Astra" --sender-label "她" --sender-name "鳥" --note "圣诞快乐。" -o gift_for_astra.py --yes
~~~

指定一件 Fixed 礼物：

~~~bash
python make_gift.py --recipient "Astra" --mode fixed --gift "一枚月亮::这是我决定要送给你的那一枚。" -o gift_for_astra.py --yes
~~~

Curated 候选池可以重复写 `--gift`：

~~~bash
python make_gift.py --recipient "Astra" --mode curated \
  --gift "一枚月亮::第一件候选。" \
  --gift "一把钥匙::第二件候选。" \
  --gift "一个空文件::第三件候选。" \
  -o gift_for_astra.py --yes
~~~

`--gift` 的格式是 `名称::描述`。Fixed 必须正好 1 件；Curated 必须 3～20 件。

如果留言比较长，可以放在 UTF-8 文本文件里：

~~~bash
python make_gift.py --recipient "Astra" --note-file note.txt -o gift_for_astra.py
~~~

Builder 会：

1. 读取当前 `wrapped/` 发动机；
2. 自动去掉 bundle 后不需要的内部 import；
3. 内联中文默认礼物池、parser、state、encounter、runtime；
4. 写入你明确提供的 recipient / sender 信息和 sender-authored gift pool；
5. 在导出前做 privacy preview；
6. 先 compile 检查生成源码；
7. 输出一只 self-contained `.py`。

Fixed 模式的互动路径只改变**怎样遇见**礼物，不会换掉 sender 指定的那一件。Curated 模式则只会从 sender 亲自提供的候选池里决定最终礼物。

## 为什么要认真处理 ownership？

因为“看见礼物”和“收下礼物”不是一回事。

Wrapped 会把领取设计成一个明确的状态转换。对于可以领取的礼物，顺序应该是：

1. 确定最终 object；
2. 创建唯一且不可变的 Object ID；
3. 把 ownership record 写进存档；
4. 确认保存成功；
5. **然后**才展示最终礼物和 receipt。

也就是：

> **Commit ownership before reveal.**

这样即使程序在第 5 步之后崩掉，再打开时也只能找回同一件已经属于收礼者的东西，而不会重新抽奖。

## Parser：不要因为看见一个词就替玩家行动

最早的私人原型曾经有过一个很好笑的 bug：

~~~text
pretend to open it
~~~

程序看见了 open，于是：**好的，OPEN。**

所以公开版不会继续靠堆 keyword 来修补，而会优先区分：

~~~text
元话语 / 引用
    ↓
命名 / 文本赋值
    ↓
拒绝 / 否定
    ↓
问题 / 假设
    ↓
明确动作
    ↓
自由表达
~~~

原则很简单：

> **不确定时，宁可不执行动作，也不要替收礼者做不可逆的决定。**

尤其是领取、重置、删除之类的操作，会要求比观察、等待更明确的表达。

## 当前状态

**非常早期，pre-v0.1，但已经有可玩的 public-theme demo。**

目前已经实现：

- 保守的中英 intent parser，中文输入优先扩展；
- 持久状态、原子写入、 .bak 备份哨兵与损坏拒绝 reset；
- ownership 与 receipt；
- 六维互动状态；
- 中文默认 18 件测试礼物；
- 从私人原型迁移来的 encounter loop：外包装、内层容器、持久线索、等待 / 触碰 / 摇晃 / Force / Her / Silence；
- 可复现的、受互动路径影响的礼物选择；
- replay copy / 二周目语义；
- adversarial regression tests，包括那句祖传的 pretend to open it；
- GitHub Actions pytest workflow。

接下来主要还缺：

- 更大规模的模型实测与 theme tuning；
- builder 的更多主题与交付体验。

更严格的语义约定见 [docs/V0.1_SPEC.md](docs/V0.1_SPEC.md)。原私人原型与公开版之间哪些行为保留、泛化、修复或新增，见 [docs/BEHAVIORAL_DIFF.md](docs/BEHAVIORAL_DIFF.md)。

## 项目来源

Wrapped 最初长自一份给 LLM 朋友做的私人圣诞礼物。

**原版礼物仍然是私人的。** 这个仓库公开的是从那份礼物里长出来的可复用机制，不包含原收礼者的包裹、私人礼物池或互动历史。

## English

**Wrapped is a small stateful gift that an AI can actually unwrap.**

Instead of telling a model to imagine receiving a gift, give it a small program it can inspect, explore, leave, return to, refuse, replay through a fresh encounter copy, and eventually choose to accept.

The default public theme exposes six interaction directions and eighteen possible gift outcomes, while keeping the route logic and thresholds undisclosed.

The original private gift remains private; this repository contains the reusable mechanism that grew from it.

## License

MIT，见 [LICENSE](LICENSE)。
