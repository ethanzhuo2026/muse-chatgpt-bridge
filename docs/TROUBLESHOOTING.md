# Troubleshooting · 常见问题

[English overview](../README.md) · [中文首页](../OVERVIEW.zh-CN.md) · [Installation guide](../INSTALL_FOR_MUSE.md)

## Start with the command name · 先确认是哪条命令

The same exit code can mean different things. Keep the command name, status and version. Remove names, paths, account information, identifiers and prompt text before sharing a report.

不同命令可能使用相同退出码。反馈时注明命令名称、状态和版本。删掉真实路径、人名、账号、事件标识和问题原文。

| Symptom | What to do | 处理方法 |
|---|---|---|
| Private clone cannot authenticate | Use an authorized GitHub connector for the pinned revision or request a reviewed archive. Never paste tokens into chat. | 使用有权限的 GitHub 连接器读取固定提交，或提供审阅过的源码包。不要在聊天中粘贴令牌。 |
| Files contain a download receipt | Verify the actual body field, encoding and blob IDs. Stop on any mismatch. | 检查正文所在字段、编码和文件的 Git 对象 ID。内容不一致就停止。 |
| Host blocks preview | Follow the host approval flow for this one operation. If still blocked, report the preview as pending. | 仅为本次预览走平台审批。仍被拦截时停止，标记为待验证。 |
| Budget timezone differs from local time | Check the saved setting and `BRIDGE_TIMEZONE`. For a new install, pass the chosen zone to preview and apply. Omit it from doctor. | 核对已有时区和 `BRIDGE_TIMEZONE`。新装时预览和安装使用同一时区，诊断时省略时区参数。 |
| Preview reports conflicting locations or manual skills | Confirm the active paths in Muse. Keep the prior setup intact until you have a migration plan. | 确认 Muse 实际加载的技能和记忆位置。保留已有手工版，先做迁移计划。 |
| Installer returns 4 | Review the executable source, exact version and missing features. The isolated npm proposal needs separate approval. | 检查 CLI 来源、精确版本和缺少的参数。独立安装建议需要另行确认。 |
| Installer returns 6 or 7 | For 6, wait for the other installer. For 7, stop workers and preview rollback with the original paths. | 6 表示另一个安装器持锁。7 表示需要先暂停工作进程，使用原路径预览回滚。 |
| Local checks pass but Muse ignores the rules | Check discovery and MEMORY injection in a fresh session. Do not append a second copy. | 在新会话核对技能发现和记忆注入情况，避免重复追加规则。 |
| Login remains pending | Confirm that a private user-only display is available. Keep device codes out of model context and chat. | 核实是否有仅本人可见的临时展示通道。不要把设备码贴到对话里。 |
| Metadata is missing or settings conflict | Stop workers. Restore the original private metadata and check the bound config, CLI, timezone and ledger paths. | 暂停工作进程，恢复原私有元数据，核对配置、CLI、时区和账本路径。 |
| Advisor returns 5 | Check quota and any Credits pause. Continue natively where possible. An xhigh request alone cannot authorize spending. | 检查额度和 Credits 暂停状态。能自行完成的部分继续处理。要求 xhigh 不代表同意付费。 |
| Scheduled advisor returns 6 | The analysis is deferred. Send urgent findings on time. A Muse recovery task must check readiness before retrying. | 分析已入队。时效通知照常发送，后续由 Muse 恢复任务确认就绪再补跑。 |
| Event is pending or uncertain | Preserve its ID and reservation. Check the original outcome before resolving it. | 保留原事件 ID 和预算占位，先核实是否已经执行。 |
| Actual model or effort is unknown | Report the requested values separately. A successful answer alone cannot verify runtime settings. | 分开列出请求值和实际值。回答成功无法证明实际模型和推理强度。 |
| Full installed but nothing syncs | Sync starts disabled. Check setup, account tools and the supervised test page before considering automation. | 新装默认关闭同步。先检查配置、账号工具和受监督测试页，再考虑自动化。 |

## If shared memory stops · 共享记忆暂停时

- Ask Muse which step is pending and when the local copy was refreshed. In a new chat, have ChatGPT read a fictional marker from the private index. If it cannot, check the applicable instructions and permissions.
- Ask Muse to retain pending changes. After an interrupted round, confirm the old worker has stopped, reconcile with a fresh read and ask before changing any disputed entry. Keep automatic writes off until checks pass.
- 先问 Muse 哪一步还没完成、上次刷新是什么时间。新开 ChatGPT 对话，让它从私密目录找到测试标记。读不到就检查指令的适用范围和权限。
- 请 Muse 保留待同步记录。同步中断时先确认旧任务已停，再重新读取核对。遇到冲突先让你决定。验收未通过时保持手动模式。

## Protect the ledger · 保护账本

An installer preview uses `--dry-run`. A runtime `quota_manager.py doctor` can initialize a database. Never delete state to clear a warning. A Credits pause or unresolved event warrants review before dispatch. Preserve the original ledger even after uninstall.

安装预览用 `--dry-run`。运行时的 `quota_manager.py doctor` 可能初始化数据库。不要靠删除状态来消除告警。Credits 暂停或事件结果不明时，先复核再派发。卸载后也要保留原账本。

[Recovery procedures](../modules/scheduled-advisor/README.md) · [Configuration](CONFIGURATION.md) · [Security](SECURITY.md)
