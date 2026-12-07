# 空投 / 免费挖矿风险清单

A practical checklist for evaluating airdrop, points, testnet, and "free mining" projects **before** you participate.

这是一份自用检查清单，用来在投入时间、Gas 或个人信息之前，先把项目看清楚。它不推荐任何项目，也不保证「过关」就安全。

This repo is a personal due-diligence aid. It does not endorse any project, and a "pass" is not a safety guarantee.

## 它是什么 / What this is

面向常见的积分（points）、测试网、邀请任务和「免费挖矿」活动。这些活动经常看起来像空投预热，但官方文件可能写着：积分不是代币、可以取消、没有空投，或 NFT 没有实用功能。

It covers points programs, testnets, invite tasks, and so-called free mining. Marketing may hint at an airdrop while the official terms say the opposite.

完整条目见 [CHECKLIST.md](CHECKLIST.md)。下面的 10 问适合先快速过一遍；细节再用完整清单和评分脚本。

See [CHECKLIST.md](CHECKLIST.md) for the full list. Use the 10 questions below as a first pass, then the full checklist and the scoring script.

## 怎么用 / How to use

1. 只打开官方域名和官方文档，不要从群聊或邀请链接直接连钱包。
2. 用 [CHECKLIST.md](CHECKLIST.md) 逐项打勾，不确定就先停。
3. 可选：用脚本留存一次评估，并算出风险分和红旗：

```bash
python3 score.py
python3 score.py --answers sample-answers.yaml
python3 score.py --answers sample-answers.json
python3 -m unittest test_score
```

分数越高风险越大。出现「致命红旗」时，脚本会直接建议不要参与。

Higher scores mean higher risk. A critical red flag makes the script advise you not to participate.

建议用隔离邮箱和新建钱包，而不是主账户。应用内钱包如果只能导出私钥、不能导出助记词，也绝不要把主钱包密钥导进去。

Use an isolated email and a fresh wallet, not your main accounts. If an in-app wallet can export a private key but not a seed phrase, still never import a main-wallet key.

## 参与前 10 问 / 10-question pre-check

先用是 / 否回答。任何一题让你犹豫，就先不要签名或付款。

Answer yes or no. If any question gives you pause, do not sign or pay yet.

1. 你是从官方文档或已验证账号公布的域名进入的，而不是搜索结果、群聊或邀请链接吗？  
   Did you enter via the official domain published in docs or a verified account, not a search result, group chat, or invite link?
2. 合约地址是否已对照官方文档，并在区块浏览器上打开核对？  
   Did you check contract addresses against official docs and open them on a block explorer?
3. 官方条款是否写明积分 / 游戏内代币「不是代币」，并且可以取消？  
   Do the official terms say points or in-game tokens are not tokens and can be cancelled?
4. 官方经济模型是否写着没有空投，但宣传听起来像会有？  
   Do official tokenomics say there is no airdrop, while marketing implies there will be one?
5. TGE 是否已经延期，或在销售疲软后削减了解锁 / 排放？  
   Has the TGE been postponed, or was the unlock reduced after a weak sale?
6. 参与人数是否很多，个人份额可能被大幅稀释？  
   Are there so many participants that your allocation may be heavily diluted?
7. 是否要求导入主钱包助记词 / 私钥？若是应用内钱包，是否只能导出私钥而不能导出助记词？  
   Are you asked to import a main-wallet seed or key? If the wallet is in-app, can it export only a key and not a seed phrase?
8. 待签名内容是所有权证明或登录消息，而不是转账、授权（approve）或看不懂的数据？  
   Is the signature request an ownership-proof or login message, not a transfer, approval, or unreadable payload?
9. 是否要付费参加链下判定的解谜 / 赏金，或去猜测他人的私钥 / 助记词？  
   Are you asked to pay for a puzzle or bounty that is judged off-chain, or to guess someone else's private key or seed?
10. 你是否使用了与主账户隔离的邮箱和钱包？  
    Are you using an email and wallet isolated from your main accounts?

第 3–6 题若为「是」，先把回报预期降到零，再决定值不值得花时间。第 7 题若要求导入主钱包，或第 9 题涉及猜测私钥 / 助记词：**不要参与**。

If questions 3–6 are yes, assume you may get nothing, then decide whether the time is still worth it. If question 7 asks you to import a main wallet, or question 9 involves guessing keys or seeds: **do not participate**.

## 免责声明 / Disclaimer

**不构成投资建议。Not investment advice.**

本仓库仅供个人核对风险，不构成投资、法律或税务建议，也不保证完整或及时。加密项目可以改规则、延期、取消积分或停止兑付。你自己承担参与、签名和资金损失的责任。

This repository is only a personal risk checklist. It is not investment, legal, or tax advice, and it is not guaranteed to be complete or up to date. Projects can change rules, delay launches, cancel points, or never distribute tokens. You are responsible for your own participation, signatures, and losses.

## 许可 / License

[MIT](LICENSE) © 2026 kkim9751
