"""Create CSDN local publishing sidecars, using the established schemaVersion 2."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parent.parent
DATA=[
('以 Swift 空当接龙项目为例，梳理原生 macOS 应用从规则实现到可交付产品的需求边界。结合首版范围、风险排序和可观察的验收行为，说明如何安排输入、动画、存档与发行，避免把“能玩”误当成项目已经完成。',['游戏开发','需求分析','项目管理']),
('围绕一次纸牌移动，分析 SwiftUI 与 AppKit 混合应用的职责划分。介绍规则核心、呈现模型和应用层的依赖方向，以及 GameSession 如何协调输入、历史、动画与保存，让界面实现变化时仍能复用同一套游戏规则。',['SwiftUI','AppKit','软件架构']),
('使用 Swift 实现可复现的空当接龙发牌：从稳定纸牌身份、SplitMix64 随机序列和 Fisher–Yates 洗牌，到拒绝采样与八列分发。说明种子、算法版本和固定样例如何共同保护兼容性，并区分可重放与可解性。',['洗牌算法','随机数','Fisher-Yates']),
('推导空当接龙整组移动的容量公式，并用四张牌的实际搬运说明递归拆分。结合 Swift 规则代码，解释为什么目标空列不能计入中转资源，以及如何用逐张移动见证验证整组动作，同时区分证明步骤与玩家历史步数。',['递归算法','空当接龙','规则设计']),
('拆解 Swift 空当接龙中的自动选目标、安全收牌和提示三种功能。通过稳定候选顺序、红桃 5 的保守收牌条件与连锁收牌过程，说明合法性、策略和局部评分各自负责什么，并明确启发式提示不能保证牌局必胜。',['游戏算法','自动收牌','启发式算法']),
('围绕 macOS 空当接龙的牌面制作，介绍 SVG 与 Node.js 素材加工流程。结合真实叠牌预览，讨论角标、花色、留白、固定尺寸、身份映射与包内资源，并说明如何保留来源记录，让视觉调整可以重复生成和核对。',['SVG','Node.js','游戏素材']),
('分析 Swift 牌桌布局如何在窗口变化和长牌列出现时保持稳定。将牌宽与叠放间距分开计算，让绘制、命中、拖放和动画共用几何模型，并结合边界样例说明数学上放得下与玩家实际点得到为何需要分别验证。',['界面布局','命中检测','游戏开发']),
('从 AppKit 自绘牌桌的鼠标事件出发，分析单击、双击和拖动的时序冲突。结合第二下长按案例，说明完整双击时间窗、延迟单击取消与局面版本校验如何配合，避免一次手势重复提交或旧输入作用于新牌局。',['AppKit','鼠标事件','状态管理']),
('介绍 SwiftUI 与 AppKit 游戏中业务终态和动画过程的分离方式。沿规则提交、状态差异与飞牌时间线分析显示逻辑，再讨论动画中断、减少动态效果、胜利输入和结算去重，保证视觉反馈不改变已经提交的游戏结果。',['SwiftUI','AppKit','动画']),
('用 Swift 快照与历史游标实现撤销、重做和操作分支。通过自动收牌与撤销后新动作的例子，解释一次玩家决定为何应形成一条历史事务，并讨论存档历史链校验，以及步数、辅助次数和耗时各自不同的统计含义。',['撤销重做','状态管理','事务']),
('分析 Swift Actor 自动存档的写入顺序与坏档保护。通过不可变快照、修订号、原子写入和退出保存，说明旧请求如何被拒绝，以及坏档备份失败时为何必须阻断覆盖；同时保留跨进程、独立统计文件和测试隔离的边界。',['Swift并发','Actor','数据持久化']),
('结合原生设置截图，介绍 SwiftUI Settings 与 AVAudioPlayer 在 macOS 游戏中的分工。讨论偏好保存、输入手势切换、快捷键和音频生命周期，解释背景音乐与移动音效为何需要独立控制，以及设置如何影响后续操作。',['SwiftUI','AVAudioPlayer','应用设置']),
('分析 SwiftUI 与 AppKit 混合应用的九语言切换与 RTL 布局。介绍系统首选语言解析、中文文字体系匹配、英语回退、动态消息参数及原生窗口刷新，并说明阅读方向变化时为何仍须保持牌列身份和游戏规则稳定。',['国际化','RTL','SwiftUI']),
('从胜率和重开等具体场景出发，使用 Swift 区分发牌种子、牌局 UUID 与尝试身份。结合真实统计界面，解释首次有效操作、无辅助资格与重复结算的处理，让每个成绩指标都有明确口径，而非直接累加无法解释的数字。',['数据建模','游戏统计','UUID']),
('拆解 Swift JSON 统计导入的校验、冲突判断、候选合并与提交过程。说明已结算记录、修订号、当前牌局保护和外部记录转换如何影响导入结果，并分析规范化后的重复导入与牌局、统计两个文件之间的恢复限制。',['JSON','数据导入','冲突处理']),
('分析 Swift 游戏中的有效用时、累计时长、自然日和时区归属。将单调时钟与日历时间分开，讨论暂停、失活、撤销和重开的不同含义，并通过跨午夜样例说明当前采样归属与精确按日切分之间的差别。',['计时器','时区','日期处理']),
('围绕 Swift 空当接龙建立分层验证思路：用固定输入与反例检查规则，用往返与故障注入检查历史和存档，再以真实应用验证交互与发行。结合现有检查入口，说明测试结果的覆盖范围，以及旧测试为何也需要维护。',['软件测试','回归测试','游戏开发']),
('通过 Swift 项目的代码审查与处理记录，区分已复现缺陷、未复现风险和维护性改进。围绕双击长按、坏档保护与命中逻辑，展示如何核对触发条件、限定修复范围并验证失败后的状态，让审查结论有可追溯的证据。',['代码审查','问题复现','回归测试']),
('介绍 Swift macOS 应用从可执行文件到 App、DMG 和 ZIP 的打包流程。结合脚本说明资源组装、arm64 架构检查、临时签名与 SHA-256 摘要的顺序，并区分平台配置、签名、公证和目标机器运行验收各自的证明范围。',['应用打包','DMG','软件发布']),
('复盘 Swift 空当接龙从规则实现走向桌面产品的过程，回顾输入、布局、历史、存档、统计、多语言与发行中的关键取舍。结合试玩反馈与事实记录，整理哪些边界减少了返工，以及下一个项目值得更早建立的验证方法。',['项目复盘','软件工程','游戏开发']),
]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    articles=sorted(ROOT.glob('FC[0-9][0-9]-*.md'))
    assert len(articles)==len(DATA)==20
    for path in articles:
        if path.with_suffix('.publish.json').exists():raise FileExistsError(path.with_suffix('.publish.json'))
    baseline={str(p.relative_to(ROOT)):digest(p) for p in articles+sorted((ROOT/'images/covers').glob('FC*.*'))+sorted((ROOT/'images/inline').glob('FC*.*'))}
    (ROOT/'publishing/content-baseline.json').write_text(json.dumps(baseline,ensure_ascii=False,indent=2)+'\n')
    for n,(path,(description,tags)) in enumerate(zip(articles,DATA),1):
        dest=path.with_suffix('.publish.json')
        if dest.exists():raise FileExistsError(dest)
        config=dict(schemaVersion=2,id=f'FC{n:02}',platform='csdn',title=path.read_text().splitlines()[0][2:],description=description,tags=['Swift','macOS']+tags,categoryNames=['Swift','macOS 开发'],articleType='original',cover=f'./images/covers/FC{n:02}-cover.png',ready=True)
        dest.write_text(json.dumps(config,ensure_ascii=False,indent=2)+'\n')
    print('Created 20 publishing configurations; article text and images unchanged.')
if __name__=='__main__':main()
