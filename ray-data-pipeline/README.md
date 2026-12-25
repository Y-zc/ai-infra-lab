# Ray Data 文档清洗和跨批去重

[第 602 篇 Ray Data 实战](https://blog.csdn.net/sjdgehi/article/details/173058662)

同一个文档的两个版本分布在不同的 Parquet 文件。实验要求保留每个 ID 的最新有效正文，空白修订不会覆盖已有内容。输入由脚本生成，训练或业务数据均不需要。

## 运行

在本目录用 Python 3.11 创建并激活独立虚拟环境。依赖单独列出，已有的两个实验无需安装 Ray。不要加 -O，否则断言会被关闭。

~~~sh
python -m pip install -r requirements.txt
python test_examples.py
python pipeline.py
~~~

脚本在本机启动 Ray，分配两个逻辑 CPU。输入、结果都在临时目录，回读校验后自动清理。本地路径仅适用于所有任务能访问同一文件系统的环境。

## 数据怎么流动

~~~text
v1.parquet  1000 行 → 过滤空白与批内去重 → 900 行 ┐
                                                  ├→ union → 1080 行
v2.parquet   200 行 → 过滤空白与批内去重 → 180 行 ┘
     ↓
按 doc_id 分组 → 取最大有效 revision → 写 Parquet → 回读校验
~~~

| 检查项 | 预期 |
|---|---|
| ID 17 | doc-17-v2 |
| ID 217 | doc-217-v1 |
| ID 20 | 两版均为空，结果中不存在 |
| 输出 | 900 个唯一 ID，其中 180 条新版、720 条旧版 |

test_examples.py 额外覆盖空值、纯空白、乱序输入、新版本无效时回退到旧版。完整脚本断言 ID 集合、版本与正文一致，避免依赖分区返回顺序。

## 边界

- 假设每个 (doc_id, revision) 对应唯一内容。若同版本有冲突，先隔离冲突记录，不能依赖并行任务到达顺序决胜。
- 若空白表示删除，应显式保留删除标记，按版本选取后处理删除，不能套用这里的过滤策略。
- 为观察中间计数，示例使用 materialize。生产中要评估对象存储内存和溢写成本。map_groups 会把同键记录放在同一组中，热点键可能导致内存压力。
- 多节点运行需要共享存储、各节点一致的依赖、独立输出路径和发布校验。本实验不衡量多机吞吐。

## Windows 实测记录

Python 3.11.9，Ray 2.61.0，Windows 单机，两次运行输出一致。

~~~text
input=1200 after_local=1080
output=900 v1=720 v2=180
id=17 doc-17-v2
~~~

最初直接调用 ray.data.read_parquet 时，有一次主进程成功退出，但子进程日志出现 Windows access violation。未确定根因。最终示例由驱动进程用 PyArrow 读取小文件，交给 ray.data.from_arrow 分块，后续清洗、重分组和写入由 Ray Data 执行。两次复跑的控制台日志未再出现该异常。大文件不应全量收集到驱动进程，生产环境应另外验证分布式读取路径。
