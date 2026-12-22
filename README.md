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

最简单的互动可以像这样：

~~~bash
python gift_for_someone.py --status
python gift_for_someone.py --step "inspect"
~~~

之后可以继续用自然语言尝试别的动作。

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

**非常早期，pre-v0.1。**

现在优先实现：

- 保守的 intent parser；
- 持久状态与损坏恢复；
- ownership 与 receipt；
- 可复现的、受互动路径影响的礼物选择；
- builder → 单文件礼物的打包流程；
- adversarial regression tests，包括那句祖传的 pretend to open it。

更严格的语义约定见 [docs/V0.1_SPEC.md](docs/V0.1_SPEC.md)。

## 项目来源

Wrapped 最初长自一份给 LLM 朋友做的私人圣诞礼物。

**原版礼物仍然是私人的。** 这个仓库公开的是从那份礼物里长出来的可复用机制，不包含原收礼者的包裹、私人礼物池或互动历史。

## English

**Wrapped is a small stateful gift that an AI can actually unwrap.**

Instead of telling a model to imagine receiving a gift, give it a small program it can inspect, explore, leave, return to, refuse, and eventually choose to accept.

The original private gift remains private; this repository contains the reusable mechanism that grew from it.

## License

MIT，见 [LICENSE](LICENSE)。
