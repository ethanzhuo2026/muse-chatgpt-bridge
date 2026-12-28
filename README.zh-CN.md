# muse-chatgpt-bridge

![Public beta](https://img.shields.io/badge/public_beta-0.1.0--beta.7-7157C7) ![Python](https://img.shields.io/badge/Python-3.9%2B-276749) [![MIT](https://img.shields.io/badge/license-MIT-2877A8)](LICENSE)

[English](README.md) · **简体中文** · [给 Muse 的安装指南](INSTALL_FOR_MUSE.md) · [常见问题](docs/TROUBLESHOOTING.md)

让 Muse 在复杂决策中主动向 GPT 征求第二意见。Muse 收集信息，通过官方 Codex CLI 提交必要背景，再核对回答。执行操作仍由 Muse 负责，权限由你决定。

**v0.1.0-beta.7 已通过离线测试。** 真实 Muse 接入、首次登录和账户兼容性仍待验证。本项目独立开发，与 OpenAI 和 Meta 无隶属关系。

**体验 Public Beta**　打开 **Releases → v0.1.0-beta.7 → Source code (zip)**，按[预览指引](docs/PREVIEW.md)把 ZIP 附给 Muse。第一轮只看安装计划，无需安装、登录或调用 Codex。预览被拦截也欢迎反馈。

## 同一个出行场景，三种处理方式

| 场景 | 预期行为 |
|---|---|
| “这两班车哪班更早？” | Muse 直接比较发车时间。 |
| “省 30 美元，但不能退票且换乘很紧，值不值？” | Muse 可请 GPT 比较风险，再核对票务细节。 |
| 监控又发现上次那条优惠 | 后台顾问可在调用前拦截重复事件。 |

[调用流程图](docs/ARCHITECTURE.md) · [安装反馈](docs/PREVIEW.md) · [版本记录](CHANGELOG.md)

是否需要外援由 Muse 根据安装的规则判断。请求进入 Python 程序后，程序负责核对额度、权限和预算。程序无法保证 Muse 每次都能识别出复杂问题。

## 也可以用仓库链接预览

把 v0.1.0-beta.7 标签链接和下面这段话一起发给 Muse。只需日常聊天时，把 **Standard** 换成 **Lite**。

> 允许你从这个链接把源码下载到临时目录。请按 INSTALL_FOR_MUSE.md 核对版本，只运行 Standard 本地安装预览。用中文说明版本、预算时区、计划改动和已有配置冲突。预览后停下，不安装、不登录、不调用模型、不改任务、不访问 Space。

如果希望全程离线，请附上审阅过的源码包，把第一句换成“只使用附件中的源码，不联网”。

公开下载无需 GitHub 令牌。不要把凭据发到聊天里。运行预览时，Muse 可能另行请求执行许可。批准安装前先核对路径和预算时区。请保留审阅过的源码，升级或卸载时还会用到。

| 预设 | 包含功能 | 后续操作 |
|---|---|---|
| Lite | 日常对话委托和额度检查 | 确认 CLI、账号和可用模型 |
| **Standard** | Lite 加定时任务委托与预算 | 在 Muse 中逐项批准并核对任务改动 |
| Full | Standard 加实验性共享记忆 | 单独配置私密 Space 页面并验收读写 |

运行环境需要本地 POSIX 文件系统、Python 3.9+ 和 SQLite 3.30+。Python 部分只用标准库，暂不支持原生 Windows。默认配置要求 Codex CLI 0.180.0。安装器可检查本地程序并建议独立安装方案，不会自行下载 CLI 或登录。

首次登录需要 Muse 能把临时设备码**只展示给你本人**。你在浏览器完成授权。缺少私密展示通道时，登录保持待授权。不要把设备码或凭据发到聊天里。

## 额度、费用和隐私

- **日常对话**由 Muse 处理简单问题。自动委托可使用 medium 或 high。前台 xhigh 需要你明确要求。要求更深推理与同意使用付费 Credits 是两项独立决定。
- **定时任务**中，固定查询和提醒可以完全不调用 GPT。普通监控只在出现需要判断的新事件时才考虑委托。默认后台总上限为每月 15 次，非优先任务每天合计最多 2 次。新安装的后台 xhigh 白名单为空。
- **额度不足**时，以两个支持窗口中剩余比例较低的一个为准。低于默认前台门槛 5% 时，即使你主动要求 GPT，也需要另行明确同意本次可能使用 Credits 才能例外放行。无效的额度数据会阻止调用。Muse 可以继续自行处理，符合条件的后台分析可由 Muse 安排补跑。
- **仍有付费风险。** 其他客户端和正在执行的请求也会消耗额度。余额意外下降或事后核对失败会暂停后续委托，等待复核。完全不能接受付费时，请保持自动委托关闭。
- **只传必要背景。** 本地账本和审计日志不保存问题及答案原文。只读沙盒无法保证屏蔽所有连接工具。不要把凭据、私人安装备份或真实日志贴进公开的问题反馈。

Full 提供共享指定事实的协议和空白页面模板。它不会导入聊天历史，也不会自动打通双方的原生记忆。新安装默认关闭 Space 同步、敏感信息自动记录和自动审批。启用写入前，请查看[实验性功能验收清单](modules/shared-memory/space-templates/08-integration-checklist.md)。

## 如何确认安装成功

请逐项记录验证结果。只完成本地安装时，其余功能仍待验证。

1. 检查本地文件和 CLI 参数。
2. 在新 Muse 会话中确认技能可以被发现，规则只注入一次。
3. 经授权核对账号和额度响应。
4. 经单独授权后用虚构问题验证真实推理。此操作可能消耗额度。
5. 若授权修改定时任务，回读并核对实际变更。
6. 若启用实验性共享记忆，单独验收 Space 同步。

开发者可在项目根目录运行随包离线测试。

```sh
python3 -B -m unittest discover -s tests -v
```

beta.7 源码包包含 88 项测试，使用临时工作区和模拟服务，无需登录真实账号。

[预设与迁移](docs/INSTALL-PRESETS.md) · [配置](docs/CONFIGURATION.md) · [架构](docs/ARCHITECTURE.md) · [安全说明](docs/SECURITY.md) · [任务示例](examples/example-jobs.md) · [MIT 许可证](LICENSE)

[贡献指南](CONTRIBUTING.md) · [社区规范](CODE_OF_CONDUCT.md) · [首次体验](docs/PREVIEW.md)
