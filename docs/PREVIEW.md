# First preview · 首次预览

**One goal.** Check whether Muse can show the planned changes before it writes any of them. You do not need a ChatGPT login or a paid Codex call. Running a Muse conversation still uses the Muse service.

**本轮只做安装预览。** 确认 Muse 能在写入前说明计划改动。无需登录 ChatGPT 或调用 Codex。通过 Muse 对话仍会使用 Muse 服务。

For guided setup, use the message on the [project home page](../README.md). This page covers the optional preview-only test. The download is the original beta.7 snapshot. The prompt below explicitly requests every module.

想让 Muse 带你装好全部功能，请直接复制[首页](../OVERVIEW.zh-CN.md)那段话。本页只用于预览。下载包保留了发布时的文档，下面的指令已明确要求包含共享记忆。

## 1 · Get the source / 获取源码

Open **Releases** on the repository page, select **v0.1.0-beta.7** and download **Source code (zip)**. Keep the original archive. A side chat may share an existing workspace. Use a fresh, independent workspace for first-install feedback. Keep active setups untouched.

在仓库的 **Releases** 中打开 **v0.1.0-beta.7**，下载 **Source code (zip)**。首次体验请用独立的新工作区。侧聊可能共用原来的文件和规则。已有安装时请先看[迁移说明](INSTALL-PRESETS.md)。

## 2 · Attach the ZIP and send one message / 附上原始压缩包并发送

> Use only the attached source for v0.1.0-beta.7. Extract regular files into a fresh private temporary folder. Check the source and follow INSTALL_FOR_MUSE.md. Confirm the active skills and MEMORY locations and my budget timezone. Preview all four modules, including shared memory. Run only --preset full --dry-run --json. Stop if this workspace already has an installation or if permissions, source or paths are uncertain. Report version, modules, planned count, timezone, CLI status and blockers without personal paths or notes. No installation, login, model calls, task changes or Space access.

> 只用附件中的 v0.1.0-beta.7 源码。将常规文件解压到空的私有临时目录，审阅源码和 INSTALL_FOR_MUSE.md，确认当前技能目录、MEMORY 位置及我的预算时区。预览包含共享记忆的四项功能，只运行一次 --preset full --dry-run --json。已有安装或权限、来源、路径不明确时停下。只报告版本、模块、计划改动数、时区、CLI 状态和阻碍，隐去私人路径和笔记。不安装、不登录、不调用模型、不改任务、不访问 Space。

If your host asks for execution approval, review the exact operation. Declining is a valid stopping point. Never bypass a refusal. The installer reads local settings and memory to plan changes. It should leave the workspace unchanged. Do not approve further steps as part of the preview.

若平台要求执行审批，请核对具体操作。拒绝后就停止，不要绕过限制。安装器需读取本机设置和记忆来计算改动，预览应保留工作区原状。不要一并批准后续操作。

## 3 · Compare the result / 核对结果

This abridged result comes from a synthetic home with no CLI. The host used UTC and the preview explicitly selected Tokyo. Choose your own budget timezone. The change count can vary.

以下为临时目录的模拟结果摘要。主机使用 UTC，预览指定东京时区。请核对自己的预算时区。实际改动数可能不同。

| Field / 字段 | Simulated full preview / 模拟结果 |
|---|---|
| Version / 版本 | `0.1.0-beta.7` |
| Exit / 退出码 | `0` |
| Status / 状态 | `preview`, `dry_run=true` |
| Modules / 模块 | `codex-advisor`, `quota-manager`, `scheduled-advisor`, `shared-memory` |
| Budget timezone / 预算时区 | `Asia/Tokyo` |
| Planned changes / 计划改动 | 34 |
| CLI | `missing` |
| Sign-in, quota, Space / 登录、额度、Space | `unverified` |

A missing CLI can coexist with a valid preview. This result does not confirm installation or live access. If anything changed unexpectedly, stop. In **Issues → New issue**, choose the installation report and share only redacted observations. Use the [security policy](SECURITY.md) for suspected data exposure.

缺少 CLI 仍可完成预览。安装与真实调用需要另行验证。若发现意外写入，请立即停止。在 **Issues → New issue** 选择安装反馈，只提供脱敏结果。疑似泄露请按[安全说明](SECURITY.md)私下报告。

[Installer guide](../INSTALL_FOR_MUSE.md) · [Troubleshooting](TROUBLESHOOTING.md) · [Run offline tests](../CONTRIBUTING.md)
