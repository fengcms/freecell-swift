# FreeCell 1.6.2 GitHub 发布

## 发行方式

通过 [GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) 分发可直接运行的 macOS 应用，不要求 Apple 开发者会员。GitHub 负责托管下载，不提供 Apple Developer ID 签名或公证。本项目使用临时签名，首次下载打开时 macOS 可能要求用户在“隐私与安全性”中确认。

v1.6.2 附件：`FreeCell-1.6.2-macOS-AppleSilicon.dmg`（推荐）、ZIP 备用包和 `SHA256SUMS.txt`。使用 `scripts/package-release.sh` 构建应用、生成 DMG/ZIP 和 SHA-256 校验值。

## 支持范围与安装说明

- 仅支持搭载 M 系列芯片的 Apple Silicon Mac（arm64），要求 macOS 14 或更新版本；不支持 Intel Mac 或 Windows。
- 从 [GitHub Releases](https://github.com/fengcms/freecell-swift/releases) 下载正式版本附件；Source code 压缩包是源码，不能直接运行。
- 推荐下载 DMG，打开后将 FreeCell.app 拖入窗口中的“应用程序”快捷方式；也可下载 ZIP 并解压应用。
- 如果系统阻止首次启动，在确认下载来源和版本后，打开“系统设置 → 隐私与安全性”，找到拦截提示并点击“仍要打开”，按系统要求认证并确认。具体提示因 macOS 版本而异，参考 [Apple 官方说明](https://support.apple.com/guide/mac-help/open-a-mac-app-from-an-unknown-developer-mh40616/mac)。无需关闭系统安全保护。

## 1.6.2 更新内容

- 胜利后先播放最后一次移牌及安全收牌动画，再显示庆祝界面。
- 动画覆盖普通移牌、自动收牌、手动收牌以及撤销后重做获胜的情况；动画关闭或系统减少动态效果时直接显示庆祝界面。
- 胜利期间牌桌输入立即锁定，旧牌局的延迟动画回调不会影响新牌局。

## 发布验收与后续事项

- 使用 Xcode 27.2 完成 Debug、Release 构建；用户已在本机试玩并确认测试通过。
- 本次 Release 应用为 arm64，保留临时签名、全部游戏资源和第三方声明；DMG、ZIP 均附 SHA-256 校验值。
- 历史提交仍保留早期牌面文件；本次不重写公共 Git 历史。
- 最低 macOS 14 来自工程配置，尚未在 macOS 14 实机验收；正式说明保留此限制。
- `.build` 和本机构建目录不纳入 Git。

## Release 文案

标题：FreeCell 1.6.2 · macOS 空当接龙

胜利后，游戏会先播放最后一段牌面飞入基础堆的动画，再展开庆祝界面。动画适用于普通移牌触发胜利、自动或手动安全收牌以及重做获胜；关闭动画或系统减少动态效果时会直接显示庆祝界面。胜利状态会立即锁定，动画完成回调不会干扰随后开始的新牌局。

游戏还提供整组拖牌、自动移牌、安全收牌、撤销与重做、原生全屏、动画、背景音乐、九种语言和本地统计。

仅支持 M 系列 Apple Silicon Mac，要求 macOS 14 及以上（macOS 14 尚未实机验证）。本应用使用临时签名，未经过 Apple Developer ID 签名与公证。首次打开若被阻止，请根据 README 的“隐私与安全性 → 仍要打开”步骤操作。

作者：Fungleo

键鼠轻游戏人间 风流谈笑傲江湖

博客：http://fungleo.com

源码：https://github.com/fengcms/freecell-swift

源码许可：MIT；第三方素材按 `THIRD_PARTY_NOTICES.md` 中的各自许可分发。

附件：`FreeCell-1.6.2-macOS-AppleSilicon.dmg`（推荐）及 ZIP；SHA-256 见同版本的 `SHA256SUMS.txt`。发布页：https://github.com/fengcms/freecell-swift/releases/tag/v1.6.2 。本机已通过实际试玩验收，其他机器和 macOS 14 尚未验证。
