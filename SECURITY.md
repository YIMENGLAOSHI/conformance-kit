# 安全策略 / Security Policy

## 支持的版本 / Supported versions

本仓库只维护默认分支上的最新提交，历史提交不单独提供安全修复。

Only the latest commit on the default branch is supported.

## 报告漏洞 / Reporting a vulnerability

请**不要**通过公开 issue 报告安全问题。请使用 GitHub Security Advisories 私密报告：

**https://github.com/yimeng2026/conformance-kit/security/advisories/new**

- 我们会在 7 天内确认收到并给出初步判断；
- 修复与公告会通过 advisory 发布；若判定不修复，会记录理由。

Please report vulnerabilities privately through GitHub Security Advisories
(the link above). Do not open a public issue for security problems.

## 范围

本仓库是规范与工具仓库，范围包括：

- `conformance/` 下的检查器与统一 CLI；
- `kits/` 下的样例与期望输出；
- `.github/workflows/` 下的 CI 配置。

**不在范围内**：上游标准文本本身的问题（请向各标准发布机构反馈）、第三方依赖的漏洞（Dependabot 会提示升级）。

## 凭据与令牌

- 本仓库**不包含任何访问令牌**，也不应在代码、日志、提交信息、issue、PR 中出现任何令牌。
- CI 只使用 GitHub Actions 自带的 `GITHUB_TOKEN`，权限在 workflow 中显式收敛为 `contents: read`。
- `tests/test_no_secrets.py` 会在每次 CI 运行中扫描仓库文件与提交信息，发现令牌形态的字符串即失败。
- 如果你不小心提交了令牌：请立刻在对应服务侧撤销该令牌，然后联系维护者；不要仅靠 force-push 掩盖。

## 输入安全

- 检查器只读取 `--input` 指定的本地文件，不联网、不执行输入中的任何内容。
- 样例输入中的路径、URL、哈希都是夹具数据，不构成对外部系统的访问授权。
