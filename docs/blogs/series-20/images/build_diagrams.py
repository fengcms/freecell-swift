"""Render original technical diagrams, copy unchanged source images, and insert figures.
Requires Pillow. Does not edit or synthesize screenshots / generated cover artwork.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json, shutil, html, re

ROOT = Path(__file__).resolve().parent
SERIES = ROOT.parent
FONT = '/System/Library/Fonts/STHeiti Medium.ttc'
BG, PANEL, LINE = '#071426', '#10263c', '#22465e'
WHITE, MUTED, ORANGE, CYAN = '#f2f5fa', '#a4bbd0', '#ff841e', '#55d5ed'
SPECS = []
def add(n, k, title, anchor, kind, data, note):
    SPECS.append(dict(n=n,k=k,title=title,anchor=anchor,kind=kind,data=data,note=note))

add(1,1,'空当接龙真实牌桌','经典游戏不等于简单项目','screenshot','board.jpg','实机截图：本次采集的应用牌桌，展示四个空当、四个基础堆和八个工作列。')
add(1,2,'把完成定义成可观察的行为','把验收写成可观察的行为','flow',[
 ['操作入口','发牌 / 移牌','撤销 / 恢复'],['规则结果','合法才提交','非法有反馈'],['持续使用','退出再打开','进度仍一致'],['交付验收','独立应用包','资源与说明齐全']], '验收路径示意：每一步都需要明确输入和可观察的结果。')
add(2,1,'三个模块，各自承担一种职责','三个模块，各自负责一件事','layers',[
 ['FreeCellApp','SwiftUI / AppKit · 会话、窗口、音频'],['FreeCellPresentation','BoardLayout / BoardMotion · 几何与时间线'],['FreeCellCore','Card / GameState / Rules · 规则与存档模型']], '依赖方向：App → Presentation、Core；Presentation → Core；Core 不依赖界面框架。')
add(2,2,'一次移动如何穿过应用','顺着一次移动读代码','flow',[
 ['输入','鼠标释放','坐标 → 目标'],['GameSession','纸牌身份','构造 Move'],['Rules','验证合法性','生成新局面'],['提交与反馈','历史 / 动画','统计 / 保存']], '视图提供落点，会话重新查找牌的当前位置，规则核心决定是否合法。')
add(3,1,'从种子到八列牌桌','洗好以后怎样发到八列','flow',[
 ['固定输入','UInt64 种子','算法版本'],['随机序列','SplitMix64','有界拒绝采样'],['交换牌序','Fisher–Yates','固定初始牌组'],['轮流分列','index % 8','7 / 7 / 7 / 7 / 6 / 6 / 6 / 6']], '种子相同还不够：初始牌序、随机推进、交换与分列方式都必须一致。')
add(3,2,'拒绝采样为何能消除取模偏差','为什么不能直接对随机数取模','table',[
 ['示意随机源','映射到 0','映射到 1','映射到 2'],['直接使用 0～7','0、3、6','1、4、7','2、5'],['出现次数','3 次','3 次','2 次'],['丢弃 0、1 后','3、6','4、7','2、5'],['接受区间内次数','2 次','2 次','2 次']], '小范围教学示意：均匀的 8 个输入无法直接均分为 3 组，拒绝多余区间后再取模。')
add(4,1,'空当与中转空列决定搬运容量','空当和空列决定一次能搬几张','capacity',[], 'F 为可用空当数；E 只包含可用中转空列，排除源列与目标列。')
add(4,2,'四张牌的递归搬运见证','把四张牌真正搬一遍','flow',[
 ['初始资源','红 7 / 黑 6','红 5 / 黑 4'],['暂存上半组','红 5 / 黑 4','移至中转列'],['搬运下半组','红 7 / 黑 6','移至黑 8 上'],['接回上半组','红 5 / 黑 4','接到黑 6 上']], '前提：1 个空当、1 个中转空列。每段可拆成 3 次单牌操作；玩家历史仍只记 1 次。')
add(5,1,'三个自动功能，三种承诺','三个自动功能需要三份承诺','table',[
 ['功能','依据','是否改变局面'],['自动选目标','稳定候选顺序 + 合法性','有合法目标时提交'],['安全收牌','基础堆顺序 + 保守条件','逐张推进至无安全动作'],['提示','合法动作 + 局部评分','只显示建议']], '提示不是完整求解器；合法可收，也不等于满足保守自动收牌条件。')
add(5,2,'红桃 5 的保守收牌门槛','保守收牌条件怎样看一个具体例子','table',[
 ['基础堆','所需进度','判断含义'],['红桃','至少 A～4','本花色合法接牌'],['梅花、黑桃','各至少 A～4','异色 ≥ r − 1'],['方块','至少 A～3','另一同色 ≥ r − 2']], '示例 r = 5。先满足合法性，再检查其他花色；点数不大于 2 时有单独分支。')
add(6,1,'源素材到游戏资源的加工链','从源素材到游戏资源要能重做','flow',[
 ['来源与许可','保存原始素材','记录作者与许可'],['SVG 加工','角标与留白','保留调整脚本'],['导出 PNG','固定尺寸','稳定身份映射'],['场景验收','单牌 / 叠牌','缩小后仍清晰']], '素材加工流程示意；公开素材仍需保留对应的来源与许可记录。')
add(6,2,'实际牌面叠放预览','先看一张牌，再看一列牌','asset','stacked-card-review.png','项目已有牌面叠放预览，展示角标与露出区域；素材来源与许可见项目第三方声明。')
add(7,1,'一份几何模型服务多个消费者','一份几何服务多个消费者','layers',[
 ['输入约束','窗口宽高 / 列数 / 牌面比例 / 最小露出'],['BoardLayout','计算稳定牌宽、列位置、叠放间距和落点区域'],['共享消费者','绘制 / 点击命中 / 拖拽落点 / 焦点框 / 动画']], '同一套几何数据同时驱动显示与交互，避免看得到却点不到。')
add(7,2,'叠牌命中与可见区域一致','命中区域必须和可见牌面一致','hit',[], '概念图：上层牌遮挡下层牌时，下层牌只在露出的条带中接受点击。')
add(8,1,'第二次长按为何不算双击','第二下按住不放为什么不是普通双击','timeline',[
 ['0.0 s','第一次按下'],['0.2 s','第二次按下'],['0.5 s','示例判定上限'],['1.1 s','第二次抬起']], '示例间隔 0.5 秒：secondUp − firstDown = 1.1 秒，超时；不只比较两次按下。')
add(8,2,'输入意图在何时变成移动','把一次按下当作尚未完成的意图','flow',[
 ['按下','记录命中牌','位置 / 时间 / 版本'],['等待意图','点击计时','检查拖动阈值'],['释放时复核','对象 / 时间','局面版本'],['提交或取消','有效才提交','失效则清理']], '拖动跨过阈值时取消待处理单击；新局、暂停等会使旧输入意图失效。')
add(9,1,'实机胜利界面','胜利界面还有输入职责','screenshot','victory.jpg','实机截图：用户已完成的牌局胜利界面；本次没有重新求解或模拟这场胜局。')
add(9,2,'业务终态和动画过程分开','最终局面和动画过程是两件事','flow',[
 ['规则计算','玩家移动','安全收牌序列'],['业务提交','先记录终态','历史与统计'],['显示过程','读取中间状态','生成飞牌时间线'],['结束或中断','清理动画','显示业务终态']], '动画速度为零也走完整业务路径；动画取消不能改变已经提交的规则结果。')
add(10,1,'撤销后的新动作形成分支','用分支案例验证，而不只点一次撤销','history',[], '示例：执行 A、B、C 后撤销到 B，再提交 D，旧的 C 重做分支被丢弃。')
add(10,2,'一次决定对应一条历史事务','自动收牌应该属于哪一次操作','flow',[
 ['操作前','快照 S0','玩家准备移动'],['玩家移动','规则返回 S1','尚未单独入历史'],['自动收牌','S2 → … → Sn','供动画逐步展示'],['一次历史','S0 → Sn','撤销回到 S0']], '玩家移动及其连锁安全收牌合为一笔历史；中间显示步骤不拆成多次撤销。')
add(11,1,'修订号阻止旧请求覆盖新状态','保存请求的先后不能只靠直觉','flow',[
 ['会话编码','不可变 Data','递增 revision'],['SaveWriter','串行处理','比较已写修订号'],['通过条件','revision 更大','才尝试原子写入'],['成功之后','更新 latestRevision','失败不标记成功']], '这是会话内的写入排序，不是跨进程文件锁；原子写入也不替代内容校验。')
add(11,2,'坏档恢复：显示与写入资格分开','恢复失败后为何还会出现新牌局','table',[
 ['加载 / 备份结果','界面局面','后续牌局写入'],['原档有效','恢复原局','允许'],['原档无效，备份成功','新局 + 备份提示','允许'],['原档无效，备份失败','内存新局 + 错误提示','阻断本次会话写入']], 'archiveWritesBlocked 控制写入；提示文案不承担保护逻辑。统计文件另有保存状态。')
add(12,1,'原生设置窗口','像 macOS 应用一样打开设置','screenshot','settings.jpg','实机截图：自动移牌、动画、声音与语言设置；本次采集没有更改这些偏好。')
add(12,2,'偏好与音频各有生命周期','音乐与音效有不同的生命周期','table',[
 ['对象','触发 / 生命周期','需要保持的边界'],['应用偏好','设置变更时保存','普通撤销不回退偏好'],['背景音乐','偏好开启且允许播放','暂停 / 失活时暂停'],['移动音效','有效操作触发','独立于背景音乐开关'],['输入手势','双击 / 右击切换','清理尚未完成的输入']], '生命周期检查示意：设置控制行为，但不能绕开规则或破坏当前交互状态。')
add(13,1,'语言解析先确定用户意图','语言选择先解析意图，再读取词条','flow',[
 ['语言偏好','手动选择','或跟随系统'],['解析语言','只看系统首项','中文先看文字体系'],['查词与格式化','动态参数保留','不支持回退英语'],['刷新显示','SwiftUI / AppKit','菜单与原生窗口']], '当前实现不会继续遍历后续系统首选语言；资源覆盖也不代表已完成人工译文审校。')
add(13,2,'RTL 的界面方向与规则身份分开','RTL 不应该悄悄改变游戏规则','table',[
 ['可以随语言变化','必须保持稳定'],['文字方向与对齐','纸牌身份与花色点数'],['设置表单与局部布局','种子与确定性牌序'],['按钮与说明文案','工作列编号及移动目标'],['菜单与原生窗口标题','规则合法性与存档含义']], '方向示意：不要把整个牌桌无条件镜像，导致视觉列号与核心位置不一致。')
add(14,1,'真实统计总览','从指标开始，先定义边界','screenshot','statistics.jpg','实机截图：已安装应用中的历史统计，仅用于展示界面，数值不是本文的测试结果。')
add(14,2,'种子、牌局与尝试不是同一身份','种子相同，仍然可以是两次不同挑战','layers',[
 ['种子 + 算法版本','描述发牌内容：同一编号可重现同一初始局面'],['牌局 UUID','描述一次统计挑战：同种子也可有不同牌局身份'],['尝试与事件','重开等行为产生尝试记录；有效事件支撑摘要']], '首次有效操作才开始登记；同一牌局的胜利不能因重复通知而重复结算。')
add(15,1,'导入在候选副本上完成','先写文件，再公布新的数据库','flow',[
 ['读取与校验','大小 / JSON','身份与引用关系'],['构造候选','合并或替换','冲突则拒绝'],['原子写入','候选数据库','失败不公布候选'],['更新内存','database = value','显示提交结果']], '候选导入路径示意；普通游戏 persist 的提交顺序不同，不可泛化为所有修改自动回滚。')
add(15,2,'合并规则：身份相同不等于内容相同','合并不是按修改时间随便挑一个','table',[
 ['候选情况','处理'],['已结算同 ID，完全相同','保留现有记录'],['已结算同 ID，内容不同','拒绝本次合并'],['未结算，候选修订更高','按规则接纳'],['同修订或同事件 ID，内容不同','拒绝本次合并']], '首次导入会规范化来源与状态；重复导入原文件仍可能冲突，不能宣称任意重复导入都幂等。')
add(16,1,'牌局暂停状态','屏幕上的时间究竟在计什么','screenshot','paused.jpg','实机截图：本次新开的示范牌局已暂停；用时数字是采集时状态，不是计时精度实验。')
add(16,2,'时间字段回答不同的问题','牌桌用时不等于统计累计时间','table',[
 ['字段 / 概念','回答的问题','重开或时区变化'],['archive.elapsed','当前尝试玩了多久','重开清零'],['cumulativeSeconds','累计投入多久','保留已记录片段'],['timestamp','事件何时发生','过去事件不重写'],['localDay + timeZone','当时属于哪一天','保留当时日期与时区']], '当前实现未按午夜精确切分跨日采样；自然日统计与单调时长计算是两套信息。')
add(17,1,'验证对象决定测试层次','每种测试只承诺它实际证明的事情','layers',[
 ['规则与纯模型','固定种子 / 容量边界 / 历史往返 / 几何计算'],['会话与持久化','故障注入 / 原字节保护 / 隔离存储与偏好'],['真实应用与发行','鼠标时序 / 原生窗口 / 资源 / 下载后独立启动']], '下层通过不代替上层验收；本图是验证策略，不是新增测试全部通过的报告。')
add(17,2,'边界样例要能指出错误','选择容易暴露错误的样例','table',[
 ['对象','正向样例','反向 / 边界样例'],['整组移动','恰好达到容量','容量加一拒绝'],['双击判定','恰好等于时间上限','第二下长按超时'],['存档恢复','合法状态与历史一致','重复牌 / 历史断链'],['坏档保护','正常新局可以保存','备份失败原字节不变']], '先定义期望，再比较输出与失败后的状态；故障注入使用独立数据目录。')
add(18,1,'代码审查的证据闭环','一个可以复用的审查闭环','flow',[
 ['审查假设','明确触发条件','定位代码路径'],['复现与核对','固定输入','记录实际行为'],['分类处理','已复现 / 风险','或不成立'],['修改与回归','最小修复范围','证明后置状态']], '审查意见需要证据；没有复现的风险不能写成已经发生的数据事故。')
add(18,2,'不同审查结论可以同时成立','用证据表帮助不同结论共存','table',[
 ['问题','证据结论','处理方向'],['双击第二下长按','确有时序边界问题','按完整时间窗口判定'],['坏档覆盖风险','当时未复现覆盖事故','改为显式写入阻断状态'],['命中逻辑','未复现报告中的错误','可改善表达与覆盖'],['关于窗口','需要核对原生行为','不为修改而修改']], '修复结果、维护性改进与尚未验证的边界分别记录，不合并成一句“全部修好了”。')
add(19,1,'从源码到发行附件','签名后改资源，会改变验证对象','flow',[
 ['构建','arm64 主程序','收集资源'],['组装应用','Info.plist / 图标','资源与许可'],['签名与检查','ad-hoc 签名','架构 / 完整性'],['制作附件','ZIP / DMG','最终 SHA-256']], '先完成包内容再签名；修改或重新打包后需要重新验证对应对象与摘要。')
add(19,2,'发行声明必须与证据对应','平台声明要分开写配置与实测','table',[
 ['信息','实际含义','不能推出'],['macOS 14 下限','工程平台配置','已在 macOS 14 实机通过'],['arm64','当前输出架构','Intel 或通用二进制支持'],['ad-hoc 签名','本地签名完整性','Developer ID 身份或公证'],['SHA-256','附件字节一致性','代码安全性或作者身份']], '发行检查还需独立启动、资源、音频、保存以及最终下载附件的实际验收。')
add(20,1,'从规则实现走向可交付产品','最初的“完成”太狭窄','flow',[
 ['规则正确','发牌 / 接牌','容量与历史'],['操作可信','布局 / 输入','动画与反馈'],['持续可用','存档 / 统计','设置与语言'],['交付完整','资源 / 许可','安装与复验']], '复盘主线：可玩是起点，稳定使用和独立交付共同决定产品是否完成。')
add(20,2,'把经验变成下一次的检查点','如果重新开始，先建立一份事实账本','table',[
 ['尽早建立','记录什么','减少什么返工'],['固定样例','输入、版本、预期状态','算法与兼容性争议'],['状态边界','规则 / 显示 / 历史 / 偏好','交互与业务互相污染'],['失败样例','失败后文件与内存状态','成功路径掩盖恢复漏洞'],['事实账本','已实现 / 已测 / 未验证','计划被误写成完成']], '带走的是可复用的验证方法；项目限制和未验证范围也应留在交付记录里。')

def font(size): return ImageFont.truetype(FONT,size)
def text(d,xy,s,size=30,color=WHITE,maxw=None):
    f=font(size)
    if maxw:
        while d.textlength(s,font=f)>maxw and size>18:
            size-=1; f=font(size)
        assert d.textlength(s,font=f)<=maxw, s
    d.text(xy,s,font=f,fill=color)
def base(spec):
    im=Image.new('RGB',(1600,900),BG);d=ImageDraw.Draw(im)
    for x in range(0,1600,48): d.line((x,0,x,900),fill='#0c2034')
    for y in range(0,900,48): d.line((0,y,1600,y),fill='#0c2034')
    text(d,(72,45),f"SWIFT macOS  /  {spec['n']:02}  /  FIG {spec['k']:02}",25,CYAN)
    text(d,(72,105),spec['title'],49,maxw=1456)
    d.line((72,185,1528,185),fill=LINE,width=2)
    d.rounded_rectangle((72,754,1528,833),radius=14,fill=PANEL)
    # Wrap the note deterministically at measured width.
    lines=['']
    for c in spec['note']:
        if d.textlength(lines[-1]+c,font=font(25))>1390: lines.append('')
        lines[-1]+=c
    assert len(lines)<=2, spec['title']
    for j,line in enumerate(lines): text(d,(96,768+j*31),line,25,MUTED)
    text(d,(72,853),'FungLeo  ·  SwiftUI / AppKit / FreeCell',21,MUTED)
    text(d,(1330,853),'技术示意图',21,CYAN)
    return im,d
def arrow(d,x,y,x2,y2,color=CYAN):
    d.line((x,y,x2,y2),fill=color,width=4)
    if y==y2:d.polygon([(x2,y2),(x2-12,y2-8),(x2-12,y2+8)],fill=color)
    else:d.polygon([(x2,y2),(x2-8,y2-12),(x2+8,y2-12)],fill=color)
def render(spec):
    im,d=base(spec);data=spec['data'];kind=spec['kind']
    if kind=='flow':
        for j,node in enumerate(data):
            x=72+j*372
            d.rounded_rectangle((x,296,x+340,604),radius=22,fill=PANEL,outline=LINE,width=2)
            text(d,(x+24,319),f'0{j+1}',32,ORANGE)
            text(d,(x+24,385),node[0],34,maxw=292)
            for k,line in enumerate(node[1:]):text(d,(x+24,462+k*48),line,27,MUTED,maxw=292)
            if j<3:arrow(d,x+344,451,x+368,451)
    elif kind=='layers':
        for j,(title,desc) in enumerate(data):
            y=236+j*163
            d.rounded_rectangle((120,y,1480,y+125),radius=18,fill=PANEL,outline=LINE,width=2)
            d.rectangle((120,y+20,126,y+105),fill=ORANGE if j==0 else CYAN)
            text(d,(154,y+18),title,34,maxw=1280)
            text(d,(154,y+70),desc,29,MUTED,maxw=1280)
            if j<2:arrow(d,800,y+130,800,y+158)
    elif kind=='table':
        cols=len(data[0]); width=1456/cols;rowh=min(98,480/len(data));top=235
        for r,row in enumerate(data):
            y=top+r*rowh
            d.rounded_rectangle((72,y,1528,y+rowh-3),radius=8,fill=('#173a50' if r==0 else PANEL))
            for c,value in enumerate(row):text(d,(94+c*width,y+24),value,30 if r==0 else 28,CYAN if r==0 else WHITE,maxw=width-44)
    elif kind=='capacity':
        formula='容量 = (F + 1) × 2'
        text(d,(360,235),formula,67,ORANGE,maxw=1050)
        text(d,(360+d.textlength(formula,font=font(67))+4,230),'E',35,ORANGE)
        for j,(e,cap) in enumerate([(0,2),(1,4),(2,8)]):
            x=120+j*480
            d.rounded_rectangle((x,365,x+400,660),radius=22,fill=PANEL,outline=LINE,width=2)
            text(d,(x+35,394),f'F = 1，E = {e}',35,CYAN)
            text(d,(x+130,462),str(cap),95,WHITE)
            text(d,(x+110,585),'张牌容量',34,MUTED)
    elif kind=='hit':
        for j,label in enumerate(['红 7','黑 6','红 5']):
            x=210;y=245+j*100
            d.rounded_rectangle((x,y,x+310,y+250),radius=16,fill='#f4ebd9',outline=ORANGE if j<2 else CYAN,width=4)
            text(d,(x+24,y+18),label,40,'#c13939' if j!=1 else '#192331')
            if j<2:d.rectangle((x+8,y+72,x+302,y+94),fill='#ffb75c')
            arrow(d,550,y+40,700,y+40)
            text(d,(730,y+18),'仅露出条带可命中' if j<2 else '最上层牌：完整可见区域',35,maxw=700)
    elif kind=='timeline':
        d.line((155,410,1440,410),fill=CYAN,width=5)
        for j,(t,label) in enumerate(data):
            x=170+float(t.split()[0])/1.1*1230
            d.ellipse((x-12,398,x+12,422),fill=ORANGE if j==3 else CYAN)
            text(d,(x-45,300),t,40,ORANGE if j==3 else WHITE)
            text(d,(x-80,460),label,29,maxw=250)
        text(d,(260,605),'时间条件 + 同一目标 + 有效版本，缺一不可',41,ORANGE,maxw=1150)
    elif kind=='history':
        for j,label in enumerate(['S0','A','B','C']):
            x=170+j*340
            d.rounded_rectangle((x,270,x+210,390),radius=18,fill=PANEL,outline=LINE,width=3)
            text(d,(x+75,300),label,50,MUTED if j==3 else WHITE)
            if j<3:arrow(d,x+220,330,x+320,330)
        text(d,(800,212),'撤销后游标',27,ORANGE)
        arrow(d,955,400,955,510,ORANGE)
        d.rounded_rectangle((850,520,1060,640),radius=18,fill=PANEL,outline=ORANGE,width=3)
        text(d,(925,550),'D',50,ORANGE)
        d.line((1190,280,1390,380),fill='#ed7b84',width=5)
        text(d,(1120,545),'C 不再可重做',32,MUTED)
    else:raise ValueError(kind)
    return im

def main():
    (ROOT/'inline').mkdir(exist_ok=True)
    for n in range(1,21):
        article=next(SERIES.glob(f'FC{n:02}-*.md')).read_text()
        figures=sorted([s for s in SPECS if s['n']==n],key=lambda s: article.index('## '+s['anchor']+'\n'))
        for k,s in enumerate(figures,1):s['k']=k
    SPECS.sort(key=lambda s:(s['n'],s['k']))
    for s in SPECS:
        stem=f"FC{s['n']:02}-figure-{s['k']:02}"
        if s['kind'] in ('screenshot','asset'):
            source=ROOT/'screenshots'/s['data'] if s['kind']=='screenshot' else SERIES.parent.parent/'previews'/s['data']
            dest=ROOT/'inline'/(stem+source.suffix)
            shutil.copy2(source,dest)
        else:
            dest=ROOT/'inline'/(stem+'.png');render(s).save(dest)
        s['file']=str(dest.relative_to(SERIES))
    (ROOT/'image-plan.json').write_text(json.dumps(SPECS,ensure_ascii=False,indent=2)+'\n')
    print(f'Rendered / copied {len(SPECS)} inline images.')

if __name__=='__main__':main()
