# AI Infra Lab

[AI Infra 实战专栏](https://blog.csdn.net/sjdgehi/category_13233773.html)

用合成数据复现 AI 数据工程中容易混淆的行为。每个实验都带断言，失败时请保留堆栈和依赖版本。

## 运行环境

Python 3.11。创建并激活独立虚拟环境后，在仓库根目录运行以下命令。

~~~sh
python -m pip install -r requirements.txt
python lance-benchmark/compare.py
~~~

## 01 · 追加 2000 行，为什么只有 1800 个 ID？

[第 601 篇选型文章](https://blog.csdn.net/sjdgehi/article/details/173057767) · [对照实验](lance-benchmark/compare.py) 写入 0–999 和 800–1799 两批数据。每行含 id 与 text。输出元组依次表示总行数、唯一 ID 数和 ID 900 出现次数。

- Parquet 由应用保存第一批路径列表，假设文件不可变。
- Lance 通过数据集版本读取首批数据。
- Iceberg 使用进程内目录和本地仓库，按快照 ID 读取首批数据，并列出当前快照的数据文件格式。

只比较读写语义，临时目录随实验结束清理。不要用这组小样本推断生产性能。去重规则取决于业务键，三种写法都没有主动执行合并。

## 02 · Kafka 写入 Lance 后跳过提交

[文章](https://blog.csdn.net/sjdgehi/article/details/173057246) · [消费者代码](kafka-lance-pipeline/demo.py)

准备 JDK 17 和 Maven，设置 JAVA_HOME，确认 127.0.0.1 的 39092 与 39093 端口空闲。在同一虚拟环境执行以下命令。

~~~sh
cd kafka-lance-pipeline
mvn dependency:build-classpath -Dmdep.outputFile=cp.txt
python run.py
~~~

脚本在临时目录启动 Kafka 3.9.1 单节点 KRaft 实例，写入四条文档事件，模拟首次写入成功但未提交位点，再由同一消费组重放。正常完成时会关闭本次启动的进程。只在隔离测试环境运行，不需要连接业务集群。

~~~text
3 3 ['A:1', 'A:2', 'B:1'] -1001
append 6
3 3 ['A:1', 'A:2', 'B:1'] 4
~~~

直接追加会重复写入。按版本键合并后仍有三行。实验只覆盖单分区、单写入者，未验证并发写入或跨系统事务。

## 对照实验实测输出

~~~text
Parquet (1000, 1000, 1) (2000, 1800, 2)
Lance (1000, 1000, 1) (2000, 1800, 2)
Iceberg (1000, 1000, 1) (2000, 1800, 2)
Iceberg data files: ['FileFormat.PARQUET', 'FileFormat.PARQUET']
~~~

Windows 下若本地文件 URI 被解析为带前导斜杠的盘符路径，PyArrow 可能报 WinError 123。示例为 PyIceberg 指定 FsspecFileIO，使用不含特殊字符的本地临时路径。

## 03 · Ray Data 清洗与按版本去重

[第 602 篇 Ray Data 实战](https://blog.csdn.net/sjdgehi/article/details/173058662) · [运行说明与边界测试](ray-data-pipeline/README.md) · [流水线源码](ray-data-pipeline/pipeline.py)

两批文档分别清洗后仍有 1080 行。按文档 ID 分组、保留最高有效修订后得到 900 行。此实验使用独立依赖，请按子目录说明运行。
## 04 · PDF 解析与任务恢复

[第 603 篇 PDF 解析系统架构设计](https://blog.csdn.net/sjdgehi/article/details/173058879) · [运行说明](pdf-processing/README.md) · [源码](pdf-processing/pipeline.py)

12 份合成文档演示租约回收、超时退避、异常隔离与旧结果防覆盖。

## 05 · RAG 知识库排错

[四个最小反例与运行说明](rag-lab/README.md) · [Python 源码](rag-lab/lab.py)

- [第 604 篇 · RAG 文档切分实战：chunk overlap 从 0 调到 50，哪一步开始白花成本？](https://blog.csdn.net/sjdgehi/article/details/173101840)
- [第 605 篇 · RAG 评测踩坑：Hit@3 达到 75%，为什么 MRR 反而更低？](https://blog.csdn.net/sjdgehi/article/details/173101864)
- [第 606 篇 · RAG 多租户检索：库里明明有 3 条数据，为什么 Top 2 一条都没返回？](https://blog.csdn.net/sjdgehi/article/details/173101888)
- [第 607 篇 · RAG 知识库增量更新：PDF 已换新版，为什么还能搜到被删除的旧条款？](https://blog.csdn.net/sjdgehi/article/details/173101914)

## 06 · 开发常见问题

[Git、SQL、AI 工作流、Python 环境与接口重试](dev-basics/README.md) · [可执行示例](dev-basics/demo.py)

## 07 · AI 应用与后端实验

[工具调用、记忆、KV 缓存、MySQL 执行计划与 Java 线程采样](everyday-lab/README.md)
