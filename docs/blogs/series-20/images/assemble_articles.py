"""Insert the approved image set, validate local assets, and build an offline gallery."""
from pathlib import Path
from PIL import Image
import json, re, hashlib, html

ROOT=Path(__file__).resolve().parent
SERIES=ROOT.parent
specs=json.loads((ROOT/'image-plan.json').read_text())
covers=json.loads((ROOT/'cover-generation.json').read_text())
audit=[]
gallery=[]
rows=[]
strip=lambda s:re.sub(r'\n<!-- fc-image:[\s\S]*?<!-- /fc-image -->\n','',s)
for n in range(1,21):
    path=next(SERIES.glob(f'FC{n:02}-*.md'))
    original=strip(path.read_text())
    title=original.splitlines()[0][2:]
    cover=f'images/covers/FC{n:02}-cover.png'
    figures=[s for s in specs if s['n']==n]
    assert len(figures)==2
    firstend=original.index('\n')
    block=f'\n<!-- fc-image:cover -->\n\n![{title}，深色技术风封面]({cover})\n\n<!-- /fc-image -->\n'
    content=original[:firstend]+block+original[firstend:]
    for s in figures:
        anchor='## '+s['anchor']+'\n'
        start=content.index(anchor)
        end=content.find('\n## ',start+len(anchor))
        assert end!=-1
        imageblock=f"\n<!-- fc-image:figure-{s['k']:02} -->\n\n![{s['title']}]({s['file']})\n\n*图 {s['k']}：{s['note']}*\n\n<!-- /fc-image -->\n"
        content=content[:end]+imageblock+content[end:]
    assert strip(content)==original,path
    links=re.findall(r'!\[[^\]]*\]\(([^)]+)\)',content)
    assert len(links)==3,(path,len(links))
    dimensions=[]
    for link in links:
        file=SERIES/link
        with Image.open(file) as im:
            dimensions.append(list(im.size));im.verify()
    path.write_text(content)
    audit.append(dict(article=path.name,images=links,dimensions=dimensions,body_unchanged=True,body_sha256=hashlib.sha256(original.encode()).hexdigest()))
    entries=[(cover,'封面 · '+covers['topics'][n-1],'AI 风格插画，非应用截图')]+[(s['file'],f"内图 {s['k']} · "+s['title'],s['note']) for s in figures]
    cards=''.join(f'<figure><a href="../{html.escape(file)}" target="_blank"><img src="../{html.escape(file)}" loading="lazy" alt="{html.escape(name)}"></a><figcaption><b>{html.escape(name)}</b><p>{html.escape(note)}</p></figcaption></figure>' for file,name,note in entries)
    gallery.append(f'<section id="fc{n:02}"><h2>{html.escape(title)}</h2><a href="../{html.escape(path.name)}">文章 Markdown</a><div class="figures">{cards}</div></section>')
    rows.append(f"| {n:02} | {covers['topics'][n-1]} | {figures[0]['title']} | {figures[1]['title']} |")

css='''body{margin:0;background:#071426;color:#edf4fa;font:16px/1.6 -apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif}main{max-width:1500px;margin:auto;padding:48px 24px}h1{font-size:36px}h2{font-size:23px}a{color:#55d5ed}nav{display:flex;gap:12px;flex-wrap:wrap;margin:24px 0}nav a{background:#10263c;padding:5px 14px;border-radius:8px}section{border-top:1px solid #22465e;padding:24px 0;scroll-margin-top:20px}.figures{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:20px;margin-top:20px}figure{margin:0;background:#10263c;border-radius:14px;overflow:hidden}img{display:block;width:100%;height:285px;object-fit:contain;background:#05101f}figcaption{padding:18px}figcaption p{color:#a4bbd0;font-size:14px}header p{color:#a4bbd0}@media(max-width:850px){.figures{grid-template-columns:1fr}img{height:auto;max-height:600px}}'''
nav=''.join(f'<a href="#fc{n:02}">{n:02}</a>' for n in range(1,21))
(ROOT/'index.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Swift macOS 开发实战 · 60 张配图总览</title><style>'+css+'</style><main><header><h1>Swift macOS 开发实战 · 配图总览</h1><p>20 张统一封面 + 40 张正文配图。点击图片查看原图；实机截图与技术示意图分别标注。</p><nav>'+nav+'</nav></header>'+''.join(gallery)+'</main></html>')
(ROOT/'validation.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
plan='''# Swift macOS 开发实战 · 配图规划与交付

采用用户确认的 C 深色技术风：深蓝网格、橙色 Swift 标识、青色工程线、macOS 窗口和绿色牌桌。每篇一张封面、两张正文图，共 60 张文章用图。

[打开全部图片总览](images/index.html)。封面在 `images/covers/`，正文图在 `images/inline/`，原始截图在 `images/screenshots/`。

## 逐篇配图

| 篇目 | 封面短标题 | 正文图 1 | 正文图 2 |
| --- | --- | --- | --- |
'''+ '\n'.join(rows)+'''

## 制作与来源

- 20 张封面采用内置 image_gen：第 01 张沿用已确认模板，其余 19 张以该模板为参照编辑期数和标题。完整提示词的公共部分、各篇标题和原始输出位置见 [cover-generation.json](images/cover-generation.json)。封面牌桌是风格插画，不作为规则或实际 UI 的证据。
- 34 张原创技术图使用确定性绘图程序输出 1600×900 PNG，便于校对公式、箭头与中文字。可编辑内容和绘制程序见 [build_diagrams.py](images/build_diagrams.py)；逐图主题、位置和图注见 [image-plan.json](images/image-plan.json)。
- 5 张截图由 CUA 从用户已运行的 `/Applications/FreeCell.app` 采集，日期为 2026-11-29。截图保留原始内容，未用生成图替代真实界面；安装版本没有另行核验，不将截图当作文章代码基线的重新构建证明。
- 截图覆盖牌桌、胜利、设置、统计和暂停。胜局是打开应用时已有的用户胜局；随后只新开了一局用于展示，结束时留在暂停状态。没有改动设置、导入或重置统计。
- 1 张叠牌图沿用 `docs/previews/stacked-card-review.png`，未修改原文件。牌面作者 Byron Knoll，来源 Vector-Playing-Cards；项目记录为公共领域及适用情况下的 WTFPL 备用许可。完整来源见 [第三方素材与许可](../../../THIRD_PARTY_NOTICES.md)。

## 插入与检查

20 篇文章的封面位于标题后，正文图放在对应小节末尾，图号按阅读顺序编号。真实截图注明来源与数值含义，技术图注明为示意，不把历史统计或概念流程写成测试结果。

检查覆盖每篇恰好 3 个图片引用、全部本地文件存在且能够解码、图号与段落对应。插入前后去掉图片块比较正文完全一致，代码、原有链接、延伸阅读和结尾署名均保留。检查结果见 [validation.json](images/validation.json)。封面与内图另经视觉检查。

本轮未上传或发布文章，未修改游戏代码，未重新构建应用或宣称旧构建问题已解决。
'''
(SERIES/'配图规划与交付.md').write_text(plan)
print('Validated: 20 articles, 20 covers, 40 inline figures; all original article text preserved.')
