# AI 应用与后端实验

在本目录运行。只使用合成数据。

* Python 3.11 执行 `python ai.py`。依次输出订单工具参数校验、按用户和过期时间过滤偏好、KV 缓存理论容量（GiB）。未连接模型、MCP 服务或 GPU。
* MySQL 8.0.44 在独立空练习库用客户端 `source compare.sql`。会建表并写入 1000 人、5001 条购买记录。两种正向查询本次都先去重再查找，末尾三次计数为 0、500、500。计划随版本和统计信息变化。
* JDK 26 实测。运行 `java CpuDemo.java`（单个忙线程约 12 秒），另一个终端用 `jcmd -l` 找到本次示例进程。间隔约两秒执行两次 `jcmd PID Thread.print`，PID 换成该进程号。检查 demo-busy 的 CPU 增量和 CpuDemo.work 调用栈。仅在有余量的本地开发机运行。
