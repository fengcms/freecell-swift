# Swift macOS 游戏开发实战｜空当接龙 13｜SwiftUI 与 AppKit 应用的多语言切换与 RTL 布局
<!-- fc-image:cover -->

![Swift macOS 游戏开发实战｜空当接龙 13｜SwiftUI 与 AppKit 应用的多语言切换与 RTL 布局，深色技术风封面](images/covers/FC13-cover.png)

<!-- /fc-image -->


> 示例项目：[FreeCell 空当接龙](https://github.com/fengcms/freecell-swift)。代码基线：[7732b5f](https://github.com/fengcms/freecell-swift/commit/7732b5f82f2ea50b805a66366c1a9b1bcc9ef246)（1.6.1 阶段）；历史行为单独说明。代码节选需结合所在文件的类型与上下文阅读，文本流程示意不计入代码段数。

切换到阿拉伯语以后，设置页需要从右往左排，牌桌的第一列却不应该因此搬到另一侧。文字方向与游戏坐标是两件事。

SwiftUI 的语言环境还覆盖不到全部 AppKit 窗口、菜单和自绘文字。下面先处理语言选择与动态参数，再检查 RTL、窗口标题和系统菜单各自怎样更新。

## 语言设置不是只给 SwiftUI 一个 Locale

项目支持英语、简体中文、繁体中文、法语、德语、西班牙语、阿拉伯语、日语和韩语。用户可手动选语言，也可跟随系统首选语言；系统首选语言不在支持范围时回退英语。手动选择立即生效并保留到下次启动。

只设置 SwiftUI 的 `Locale` 不够。游戏还有 AppKit 自绘的牌名、动态状态文字、原生菜单和独立 About 窗口。`GameLocalization` 负责运行时查词与格式化；SwiftUI 环境使用相同语言；原生菜单标题和 About 窗口标题也需要刷新。

## 语言选择先解析意图，再读取词条

系统首选语言可能带地区，也可能带文字体系。简体中文、繁体中文和中文地区标记不能简单按字符串前两个字符一刀切；法语的不同地区则可以匹配到当前支持的法语资源。

`GameLanguage` 把这类匹配做成独立逻辑。中文优先识别 Hans/Hant；没有文字标记时，再参考台湾、香港、澳门等地区；无法匹配的语言回退英语。用户手动选择语言后，则使用明确的应用偏好，而不去修改系统全局设置。

跟随系统也不是把第一项原样当资源文件名。当前只解析首选列表的第一项；第一项不受支持时直接回退英语，不继续寻找后面的受支持语言。这个选择应与界面说明和检查样例保持一致。

这部分适合纯输入输出检查：给定语言标记列表，得到明确枚举。它不依赖真实窗口，也不需要为了验证中文匹配而修改开发机的语言。

以下为项目源码节选，依赖所在文件的类型与上下文。出处：[GameLanguage.swift](https://github.com/fengcms/freecell-swift/blob/7732b5f82f2ea50b805a66366c1a9b1bcc9ef246/Sources/FreeCellPresentation/GameLanguage.swift#L21)。

```swift
public func resolved(preferredLanguages: [String] = Locale.preferredLanguages) -> GameLanguage {
    guard self == .system else { return self }
    // Resolve the primary system language, rather than a lower-priority fallback.
    guard let primary = preferredLanguages.first else { return .english }
    let parts = primary.lowercased().replacingOccurrences(of: "_", with: "-").split(separator: "-")
    switch parts.first {
    case "zh":
        if parts.contains("hant") { return .traditionalChinese }
        if parts.contains("hans") { return .simplifiedChinese }
        return parts.contains("tw") || parts.contains("hk") || parts.contains("mo") ? .traditionalChinese : .simplifiedChinese
    case "en": return .english
    case "fr": return .french
    case "de": return .german
    case "es": return .spanish
    case "ar": return .arabic
    case "ja": return .japanese
    case "ko": return .korean
    default: return .english
    }
}
```

手动选择直接返回，跟随系统只读取 preferredLanguages.first。首项不受支持就回退英语，不继续尝试后面的首选语言；中文文字标记优先于地区判断，读者可用这些分支组织边界检查。

| 选择或输入 | 当前解析结果 | 原因 |
| --- | --- | --- |
| 手动选择德语 | 德语 | 跳过系统首选解析 |
| 跟随系统，首项 zh-Hant | 繁体中文 | 文字体系优先 |
| 跟随系统，首项 zh-HK | 繁体中文 | 没有文字标记时参考地区 |
| 跟随系统，首项不支持、第二项法语 | 英语 | 当前只检查第一项 |
| 跟随系统，首选列表为空 | 英语 | 明确默认回退 |

这里是现有实现的行为表，不将“遍历列表直到命中”作为已经实现的功能。

<!-- fc-image:figure-01 -->

![语言解析先确定用户意图](images/inline/FC13-figure-01.png)

*图 1：当前实现不会继续遍历后续系统首选语言；资源覆盖也不代表已完成人工译文审校。*

<!-- /fc-image -->

## 动态消息要保留变量

像“已选择黑桃 Q”“已移动到第 3 列”这样的状态不是固定字符串。若在界面里用中文短语做正则替换，一旦数字、花色或文案稍有变化，译文就可能断掉。

这个项目将核心规则错误和牌局消息保留在规则/会话层，在界面边界进行本地化，并为动态消息提供带参数的模板。覆盖检查会验证每种语言都有对应文案、格式占位符数量相符，并检查牌名、位置、移动次数、提示和容量等消息能正确渲染。

例如提示中包含来源列、目标列和牌数。若先把中文完整拼好，再按某几个字替换，语序不同的语言很难处理。参数化模板让译文决定词序，变量保留自己的身份。

当前资源以 `%@` 参数组织动态文案，并检查各语言占位符数量。数量一致可以发现漏参，但不能自动发现参数顺序写反：来源和目标都是字符串，反过来仍能正常格式化，却会把移动方向讲错。

因此运行时样例应使用容易区分的值，比如第一列、第四列、三张牌，直接核对结果含义。使用三个相同数字作为测试数据，即使顺序错了也看不出来。

牌名同样不能只替换一个汉字。花色、点数、位置和动作提示各有自己的组合规则。核心模型保持稳定身份，界面边界负责把它们转成人能读懂的语言。

以下为项目源码节选，依赖所在文件的类型与上下文。出处：[Localization.swift](https://github.com/fengcms/freecell-swift/blob/7732b5f82f2ea50b805a66366c1a9b1bcc9ef246/Sources/FreeCellApp/Localization.swift#L23)。

```swift
func text(_ key: String, _ arguments: [String] = []) -> String {
    let format = catalog[key]?[language.rawValue] ?? catalog[key]?["en"] ?? key
    guard !arguments.isEmpty else { return format }
    return String(format: format, locale: Locale(identifier: language.rawValue), arguments: arguments.map { $0 as NSString })
}
```

查词顺序是目标语言、英语、原始键；有参数时再使用相同语言的 Locale 格式化。占位符数与参数含义仍需检查，这个函数不会自动判断“来源”和“目标”是否放反。

## 当前方案的兼容成本在哪里

项目中已有一些会话消息以自然语言字符串表达，本地化层需要识别并转换。它便于兼容先前实现，却意味着上游改一句中文，可能影响下游的匹配。

一种后续改进是让会话输出结构化消息，例如“已移动”加目标位置，“容量不足”加上限，再由本地化层选择模板。这里描述的是改进方向，当前代码并没有把所有消息全面迁移成这种模型。

这种区分对技术文章很重要。如果只画出理想架构，读者打开源码却看到字符串处理，会以为遗漏了实现；把演进约束讲清楚，反而能学到怎样在已有项目里逐步改进。

## 阿拉伯语带来的布局问题

阿拉伯语使用从右向左的文字方向。SwiftUI 设置和文字视图会响应 RTL，但纸牌列的物理顺序、牌面图片及键盘方向映射应保持稳定，不能因为文字方向变化而把第 1 列悄悄镜像到另一侧。

因此 RTL 应用在文字布局层，牌桌维持既定空间坐标。阿拉伯语界面要检查设置标签对齐、按钮顺序和文本阅读方向，同时确认纸牌列顺序保持一致。

判断哪些内容镜像，不能只依赖全局环境变量。文字对齐、按钮排列、棋盘坐标、数字和快捷键是不同类型的内容。长德语文字还会带来另一种问题：方向没变，但按钮需要更多宽度，因此仍要检查窄窗口与换行。

<!-- fc-image:figure-02 -->

![RTL 的界面方向与规则身份分开](images/inline/FC13-figure-02.png)

*图 2：方向示意：不要把整个牌桌无条件镜像，导致视觉列号与核心位置不一致。*

<!-- /fc-image -->

## 关于窗口和系统菜单的边界

关于窗口用 SwiftUI 绘制，但由独立 AppKit 窗口控制器管理。语言切换时，正文通过可观察的本地化状态更新，标题由控制器主动刷新。macOS 系统菜单由系统创建，项目会重新本地化常用菜单项；系统控制本身的辅助说明仍可能遵循系统语言。

这说明“整个应用都翻译了”需要逐类说明边界：主界面、状态、菜单、确认框、设置、规则和辅助功能牌名属于应用；操作系统管理的输入法、系统安全提示或窗口控制辅助文案则由 macOS 决定。

验收时，分别切换并观察关于窗口正文、窗口标题、应用菜单和牌桌的辅助功能名称。

审查处理记录确认 About 窗口当时已有相应刷新逻辑，因此不能把它写成一个已复现的漏翻译故障。真正可复用的经验是按界面所有者列出更新路径，而不是从某一层能够刷新推断整应用都会刷新。

## 语言完整性和人工审校是两回事

自动检查可以保证目录结构完整、占位符成对、动态消息能被格式化；它不能判断法语是否自然、日语是否礼貌、阿拉伯语是否符合母语表达。项目的九语言覆盖有自动检查和界面验收，但译文尚未经过所有语言母语者审校。

把这个限制写出来，比宣称“完整专业本地化”更诚实。界面可用性和语言质量是两类质量，需要不同的验证方式。

## 资源检查与构建检查要分别报告

本轮整理时，核心检查中的语言匹配等项目通过；独立本地化脚本在构建应用时遇到 `SwiftUIMacros.StateMacro` 插件缺失，未进入后续语言检查。这个结果属于构建环境问题的观察，不能直接归因于翻译目录错误，也不能写成语言检查已通过。

正式验证需要先恢复可构建环境，再运行覆盖、参数格式和动态消息检查，之后在独立窗口逐语言切换，观察窄窗口、RTL、菜单与关于窗口。母语审校则负责表达自然程度，是机器检查无法替代的一层。

九种语言的工程价值，不仅是把字符串翻译九遍。它迫使我们识别消息中的数据、界面的更新来源、文字与空间的关系，以及哪些事实应该永远留在语言之外。

## 延伸阅读

- [成为全栈·Flutter App 篇·主题与可访问性：深浅色、大字号和触控体验](https://blog.csdn.net/fungleo/article/details/168242252)：重点对照长文本、大字号与可访问性验收；它不是本地化教程，但能补充语言切换后的界面检查。

**本系列回顾：**

- 第 12 篇《SwiftUI Settings 与 AVAudioPlayer，管理偏好和声音》。

各位看官，如果本文介绍的多语言与 RTL 的处理对你有帮助，欢迎点赞、收藏，也欢迎关注我的博客。有什么不同的做法或踩过的坑，欢迎在评论区交流，谢谢大家！

> **本文由 FungLeo 主导，Deepseek 优化校阅，归档在 https://fungleo.com ，转发请注明首发地址，谢谢大家！**
