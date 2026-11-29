# Swift macOS 开发实战 02｜SwiftUI 与 AppKit 混合开发，如何划分职责
<!-- fc-image:cover -->

![Swift macOS 开发实战 02｜SwiftUI 与 AppKit 混合开发，如何划分职责，深色技术风封面](images/covers/FC02-cover.png)

<!-- /fc-image -->


> 示例项目：[FreeCell 空当接龙](https://github.com/fengcms/freecell-swift)。代码基线：[7732b5f](https://github.com/fengcms/freecell-swift/commit/7732b5f82f2ea50b805a66366c1a9b1bcc9ef246)（1.6.1 阶段）；历史行为单独说明。代码节选需结合所在文件的类型与上下文阅读，文本流程示意不计入代码段数。

同一块牌桌，既需要 SwiftUI 的状态驱动，也需要 AppKit 对鼠标和绘制的细致控制。关键在于谁决定合法性、谁协调操作、谁只负责显示。本篇沿着一次移动的调用路径，解释三个模块怎样合作，以及这些边界如何帮助后续修改。

## 不是所有界面都要用同一种框架

SwiftUI 很适合组织应用窗口、工具栏、设置表单、菜单入口和说明文字。它的状态驱动写法也让很多常规界面简单直观。但纸牌桌有一些更细的需求：自定义纸牌绘制、鼠标按下与抬起的时序、整组拖动的实时预览、重叠牌的可见区域命中、胜利序列动画，以及键盘焦点管理。

因此，项目没有在“全 SwiftUI”和“全 AppKit”之间二选一：主窗口和常规控件用 SwiftUI；牌桌使用 AppKit `NSView`，并通过 SwiftUI 的代表器接入应用。这是一个局部边界——只有需要低层输入和绘制控制的区域使用 AppKit。

## 三个模块，各自负责一件事

工程使用 Swift Package，主要分成三层：

| 模块 | 职责 | 例子 |
|---|---|---|
| `FreeCellCore` | 牌、位置、局面、规则、发牌和存档模型 | `Card`、`GameState`、`Rules`、`GameArchive` |
| `FreeCellPresentation` | 不依赖具体窗口的布局、动画时间线与偏好模型 | `BoardLayout`、`BoardMotion`、`GamePreferences` |
| `FreeCellApp` | SwiftUI/AppKit 应用界面、音频、窗口、会话和资源加载 | `GameView`、`GameBoard`、`GameSession` |

核心规则模块不导入 SwiftUI 或 AppKit。它不知道牌面如何显示，也不知道用户双击了鼠标还是按下了键盘。这样的隔离让规则可以在没有启动应用界面的情况下运行检查。

呈现模块再放置一些需要图形坐标、但不属于游戏规则的模型。例如，`BoardLayout` 根据窗口尺寸计算牌宽、牌列位置和拖放目标；`BoardMotion` 描述动画各阶段的坐标与时长。它们描述“如何呈现”，而不决定“某次移动是否合法”。

应用层负责将用户输入转换为移动请求，交由规则核心处理，再把新状态交给牌桌显示。声音、偏好、原生窗口配置和本地化也留在应用层，避免核心模型承担平台服务职责。

以下为项目源码节选，依赖所在文件的类型与上下文。出处：[Package.swift](https://github.com/fengcms/freecell-swift/blob/7732b5f82f2ea50b805a66366c1a9b1bcc9ef246/Package.swift#L4)。

```swift
let package = Package(
    name: "FreeCell",
    platforms: [.macOS(.v14)],
    products: [.library(name: "FreeCellCore", targets: ["FreeCellCore"]),
               .executable(name: "FreeCell", targets: ["FreeCellApp"])],
    targets: [
        .target(name: "FreeCellCore"),
        .target(name: "FreeCellPresentation", dependencies: ["FreeCellCore"]),
        .executableTarget(name: "FreeCellApp", dependencies: ["FreeCellCore", "FreeCellPresentation"],
                          resources: [.copy("Resources/Translations.json"), .copy("Resources/Cards"), .copy("Resources/Audio"), .copy("Resources/AppIcon.png"), .copy("Resources/Icon-Attribution.txt")]),
        .executableTarget(name: "FreeCellChecks", dependencies: ["FreeCellCore", "FreeCellPresentation"], path: "Tests/FreeCellCoreTests")
    ]
)
```

依赖从应用指向呈现与核心，核心没有反向依赖界面。FreeCellChecks 同样只依赖两个纯模型模块，因而可以在不启动牌桌窗口时验证逻辑。完整配置还声明了平台下限与资源复制；PackageDescription 由文件顶部导入。

<!-- fc-image:figure-01 -->

![三个模块，各自承担一种职责](images/inline/FC02-figure-01.png)

*图 1：依赖方向：App → Presentation、Core；Presentation → Core；Core 不依赖界面框架。*

<!-- /fc-image -->

## 会话对象负责协调，而不是发明规则

`GameSession` 位于应用层，管理当前牌局、交互状态、撤销/重做、计时、设置与保存。它接收“把这几张牌从这里移到那里”的请求，调用 `Rules` 验证和生成新状态，再更新历史并安排显示反馈。

这条路径的重要之处是：会话可以协调很多功能，但合法性仍由单一规则实现决定。点击、拖拽和双击最后都进入同一套规则。这样可以避免“拖拽允许、双击不允许”之类的规则分叉。

存档写入则交给后台 actor 串行处理，并附带修订号，防止较慢的旧写入覆盖较新的牌局。异步保存与主线程界面职责不同，因此也有清晰边界。

以下为项目源码节选，依赖所在文件的类型与上下文。出处：[GameSession.swift](https://github.com/fengcms/freecell-swift/blob/7732b5f82f2ea50b805a66366c1a9b1bcc9ef246/Sources/FreeCellApp/GameSession.swift#L247)。

```swift
func doubleClick(cardID: Int) -> Bool {
    guard !paused else { return false }
    guard let move = Rules.automaticMove(for: cardID, in: state, priority: settings.values.automaticMovePriority) else {
        selection = cardID; hintMove = nil
        message = "这张牌目前没有可用目标。"
        return false
    }
    return self.move(cardID: cardID, to: move.destination, animated: true, automatic: true)
}
```

会话先处理暂停与无目标反馈，再委托规则选择目标，最后统一进入 move 提交。这条调用链避免双击自行修改牌数组；函数返回值还可供牌桌决定是否展示失败反馈。

## 顺着一次移动读代码

理解分层最直接的方法，是从一次真实操作进入代码。玩家在 AppKit 牌桌松开鼠标后，视图根据几何位置得到目标 `Location`，再把纸牌身份和目标交给 `GameSession.move`。会话重新查找该牌当前所在位置及后缀长度，构造 `Move`，交给 `Rules.applying` 验证。

这里有两次看似相近的查找：视图知道鼠标落在哪里，会话知道牌当前在哪里。它们不能合并。拖动开始到结束之间可能发生新局或撤销，最初记住的数组下标未必还有效；鼠标坐标也不该进入核心规则，成为合法性的依据。

规则返回新局面后，会话按偏好计算安全收牌，提交一条历史，清除旧交互，生成动画请求，更新统计并安排保存。AppKit 随后读取状态或动画时间线绘制纸牌。这个方向明确以后，就可以分别检查“移动是否合法”和“移动看起来是否连贯”。

```text
鼠标位置 → BoardLayout 定位 → GameBoard 解释手势
    → GameSession 组织一次操作
    → Rules 生成合法的新局面
    → GameArchive 提交历史
    → 显示请求、统计更新、保存请求
```

这是调用关系示意，不是声称所有末端操作构成一个跨文件事务。尤其统计文件和牌局存档有不同写入路径，不能因为它们来自同一次点击，就默认一起成功或一起失败。

<!-- fc-image:figure-02 -->

![一次移动如何穿过应用](images/inline/FC02-figure-02.png)

*图 2：视图提供落点，会话重新查找牌的当前位置，规则核心决定是否合法。*

<!-- /fc-image -->

## 主线程隔离与文件串行各解决什么

`GameSession` 使用 `@MainActor`，让界面相关状态有明确的执行隔离。后台保存由 `SaveWriter` actor 负责，输入是已经编码的 `Data`、目标 URL 和修订号。它不需要直接持有整个会话，也不需要回头询问正在变化的牌桌。

这相当于在提交时拍下一份数据快照，再交给写入器。假设保存请求对应修订 12 和 13，即使较新的请求先进入 actor，修订检查也能拒绝随后到来的旧请求。串行访问解决同时写的问题，业务修订解决新旧顺序的问题，两者不能互相替代。

不过，并非项目中的每一条磁盘路径都使用这个 actor。统计存储目前位于主线程隔离的对象中，采用自己的同步编码和原子写入逻辑。文章讨论既有实现时，应保留这种差异；将来要不要把统计写入搬到后台，需要根据实际文件规模和卡顿证据决定。

## 牌桌为何使用自定义 NSView

牌桌不是传统表格。每张牌可能压住下一张牌的一部分，鼠标点击暴露区域需要命中对应纸牌；拖动时要隐藏原位牌组，在同一个视图中绘制完整、不透明的牌龙；动画还要让多张牌保持相对间距。

自定义 `NSView` 给了项目直接处理这些事件的空间：

- 根据鼠标坐标寻找最上层可见纸牌；
- 跟踪按下、移动、抬起，区分点击、双击和拖拽；
- 在原牌桌坐标系中绘制拖动预览；
- 控制键盘焦点及辅助功能元素；
- 根据游戏状态执行增量重绘。

这不是说 SwiftUI 做不到任何一项，而是当这些细节集中出现时，一个小型 AppKit 视图更容易明确输入顺序和绘制行为。边界也因此保持有限：工具栏、设置和常规文案仍由 SwiftUI 处理。

## 资源和应用包也有边界

扑克牌 PNG、音频、图标和翻译目录作为应用资源打包。加载资源时通过 bundle 查找，而不是依赖开发机器上的绝对文件路径。这样开发构建和最终 `.app` 使用相同资源入口。

应用发行还会检查实际包结构：主程序、Swift Package 资源 bundle、牌面、音频、图标和第三方声明都必须在应用包中。仅仅“本机能跑”并不能说明一个独立下载的应用包含了所有资源。

## 分层不是为了目录好看

模块划分只有在减少耦合时才有价值。这个工程里，分层解决了几件具体事情：规则可脱离 UI 检查；布局可以用尺寸输入输出测试；AppKit 输入代码集中在牌桌；应用资源可以跟着包发布；用户偏好不会污染核心牌局模型。

如果只是把代码按文件夹拆开，却继续让规则读取窗口状态、让界面自行判断合法性，那并没有得到真正的边界。判断标准很简单：改动画时是否需要动规则？改牌桌交互时是否能复用原有规则？用一个固定状态能否验证容量算法？在这个项目中，这些问题的答案都应该是明确的。

## 用依赖方向检查新功能该放哪里

假设要增加一种移动动画。若它只改变起止坐标之间的插值，通常属于呈现模型；如果需要监听系统减少动态效果，则平台值从应用层传入；它不应修改 `Rules.canStack`。

再假设增加一种自动移牌优先级。偏好选项可以放在设置中，但目标枚举和规则验证必须有确定的顺序，不能由视图子控件的排列偶然决定。纯枚举与策略进入适合测试的模块，设置负责让用户选择，会话负责应用选择。

最后是假设增加云同步。当前三个模块并不能自动解决冲突合并、用户身份或多设备时钟。这些是新的需求，需要新的数据契约。分层的价值是让扩展点清楚，而不是证明所有未来需求都已经被提前设计好了。

对读者自己的小应用，可以先问三个问题：这段逻辑是否依赖窗口？是否改变业务事实？能否只给输入就验证输出？答案通常比照搬目录名称更能帮助划分代码。

## 适合小型原生应用的取舍

一个纸牌游戏不需要复杂的服务端架构，也不需要为了“未来扩展”先搭一套通用插件系统。这个项目选择了三个清楚的模块、一套状态模型和一个局部 AppKit 牌桌。功能增加后，再把确实变重的职责继续拆分。

工程结构不是一次性设计出来的完美答案，而是让当前问题容易处理、让后续迭代不互相绊脚的工作边界。接下来先进入独立规则核心，看看固定的牌局编号怎样产生可重放的局面。

## 延伸阅读

- [成为全栈·Flutter App 篇·从 React 到 Flutter：声明式 UI 相似，状态与布局模型哪里不同](https://blog.csdn.net/fungleo/article/details/167266219)：对照声明式 UI 的状态与布局模型，理解换框架时哪些经验能复用。
- [成为全栈·Flutter App 篇·Riverpod 状态边界：会话、服务端数据和表单草稿](https://blog.csdn.net/fungleo/article/details/167476932)：从另一套客户端实现看会话、数据与局部状态的职责划分。

**本系列回顾：**

- 第 01 篇《用 Swift 开发空当接龙，如何定义范围与验收》。

各位看官，如果本文介绍的SwiftUI 与 AppKit 的职责划分对你有帮助，欢迎点赞、收藏，也欢迎关注我的博客。有什么不同的做法或踩过的坑，欢迎在评论区交流，谢谢大家！

> **本文由 FungLeo 主导，Deepseek 优化校阅，转发请注明首发地址，谢谢大家！**
