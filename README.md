# 拾话 · AI 海外用户研究工作台

出海团队输入一个业务问题，拾话梳理海外社区的公开讨论，生成带原帖出处的中文研究简报。团队可以从用户遇到的问题和已经试过的办法出发，继续访谈和验证。

**[打开在线演示](https://shihua.krismakestools.com/)** · [查看实测简报](https://shihua.krismakestools.com/?research=b826e941-127c-46c4-83db-3db4662d4ab5) · [回查一条 GitHub 原帖](https://github.com/jgm/pandoc/discussions/12056) · [查看真实群聊简报](https://shihua.krismakestools.com/group-review.html)

![拾话研究工作台，支持选择研究方向并查看带原帖的简报](preview.webp)

## 一条可核对的发现

写作出版的一次实测读取了 25 个公开主题，生成了 3 条发现。比如，Pandoc 用户发现放在列表内部的缩进 Markdown 网格表格导出 DOCX 后变成普通文本。社区复现了问题，并讨论了升级版本和调整缩进的办法。[查看 Pandoc 原帖](https://github.com/jgm/pandoc/discussions/11967)

## 试一次公开研究

1. 在首页选择「写作出版」，直接使用默认问题，或输入你想验证的问题。
2. 点「开始研究」发起新任务。也可以点「打开最近一期」直接查看已有结果。
3. 从简报的证据入口打开原帖，核对当时的讨论以及页面标记的读取时间。

公开演示无需登录 GPT。上面的单次简报链接可能到期，可在首页查看该方向最近一期。

## 公开来源

| 研究方向 | GitHub 讨论区 |
| --- | --- |
| 写作出版 | [Pandoc Discussions](https://github.com/jgm/pandoc/discussions) |
| 家谱研究 | [GeneWeb Discussions](https://github.com/geneweb/geneweb/discussions) |
| 天文摄影 | [DeepSkyStacker Discussions](https://github.com/deepskystacker/DSS/discussions) |

研究流程读取公开 Atom 订阅，用模型按研究问题筛选主题，再校验主题编号与原帖链接。一次公开验收跑通了三个方向，逐条回查了三份简报中的九条引用。

## 在本地预览公开讨论

使用 macOS 或 Linux 上的 Python 3.9+，只需标准库。

```sh
python3 -B preview.py --list
python3 -B preview.py pandoc --limit 3
```

`--list` 离线列出配置中的来源。第二条命令联网读取公开讨论，输出读取时间、主题标题和原帖链接。线上研究简报可在演示站生成。
