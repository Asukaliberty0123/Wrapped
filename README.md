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

## 现在可以直接跑的 demo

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

这个 demo 仍然依赖仓库里的 wrapped 包；最终 builder 目标仍然是导出一个收礼者可以单独拿走的单文件礼物。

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

## 计划中的使用方式

送礼者运行：

~~~bash
python make_gift.py
~~~

builder 会询问 recipient、礼物模式、候选内容、留言、主题等信息，最后生成一个独立文件，例如：

~~~text
gift_for_someone.py
~~~

收礼者只拿到生成后的礼物，不需要看到 builder 配置。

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

- builder → 单文件礼物的打包流程；
- Fixed / Curated 模式的完整 runtime；
- 更大规模的模型实测与 theme tuning。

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
