# 开发常见问题实验证据

在普通终端、仓库根目录执行 `python dev-basics/demo.py`。需要 Python 3.11（含 venv、sqlite3）和 Git 2.28 以上。使用临时仓库、两个临时虚拟环境和内存数据库。无需安装第三方包。请勿使用 -O。

|函数|可复现的行为|
|---|---|
|git_demo|MM → 取消暂存 → 保留 v3；软重置后重提，反做提交后读到 v1|
|join_demo|三个用户分别有两笔已付、仅待付、无订单。三种查询返回 1、2、3 个用户|
|report|合成金额 999、1000、缺失分别进入草稿、复核、补数据分支。只演示规则，无模型和 MCP 服务|
|imports|仅在 a 的 site-packages 放置测试模块，a 可见，b 不可见。没有联网安装|
|retries|模拟提交后响应丢失，同键同参数返回旧结果，同键不同参数拒绝，新键创建新记录。未测试跨服务一致性|

## 文章索引

- [第 608 篇 · Git 撤销操作指南：add 错了、commit 早了、已经 push 了分别怎么办？](https://blog.csdn.net/sjdgehi/article/details/173195591)
- [第 609 篇 · SQL 入门：LEFT JOIN 后为什么少了数据？一次看懂 ON、WHERE 和 COUNT 的区别](https://blog.csdn.net/sjdgehi/article/details/173195671)
- [第 610 篇 · MCP、Skill、Agent、Workflow 有什么区别？用一张报销单讲清楚](https://blog.csdn.net/sjdgehi/article/details/173195776)
- [第 611 篇 · pip install 成功，Python 却报 ModuleNotFoundError？按这 4 步排查](https://blog.csdn.net/sjdgehi/article/details/173195879)
- [第 612 篇 · 接口超时后能直接重试吗？从重复下单讲清幂等键、唯一约束和退避策略](https://blog.csdn.net/sjdgehi/article/details/173195931)
