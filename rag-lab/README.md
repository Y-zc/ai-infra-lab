# RAG 知识库排错

从仓库根目录运行 `python rag-lab/lab.py`。Python 3.11 标准库，使用合成数据，不需要模型、网络或密钥。请保留断言，不要加 -O。

|函数|输出与检查|
|---|---|
|windows|重叠字符数、块数、总字符、完整覆盖、遗漏。981 个跨度，遗漏依次为 171、90、0、0、0。|
|metrics|四条查询的宏平均 Hit@3、Recall@3、MRR@3、全部证据命中率。A 命中率更高，B 首个相关结果的平均倒数排名更高。|
|permissions|固定分数，先取全局前 2、4、6 条再过滤，A 分别得到 0、1、2 条。SQL 限定 A 后取前两条得到 D4、D5。|
|versions|模拟原位覆盖残留 XYC。按清单校验后切换版本，三次读取依次为 ABC、XY、XY。|

只测切分几何、已给定排序、精确 SQL 过滤和单库版本切换。没有测向量模型质量、近似索引召回率或分布式一致性。

- [第 604 篇 · RAG 文档切分实战：chunk overlap 从 0 调到 50，哪一步开始白花成本？](https://blog.csdn.net/sjdgehi/article/details/173101840)
- [第 605 篇 · RAG 评测踩坑：Hit@3 达到 75%，为什么 MRR 反而更低？](https://blog.csdn.net/sjdgehi/article/details/173101864)
- [第 606 篇 · RAG 多租户检索：库里明明有 3 条数据，为什么 Top 2 一条都没返回？](https://blog.csdn.net/sjdgehi/article/details/173101888)
- [第 607 篇 · RAG 知识库增量更新：PDF 已换新版，为什么还能搜到被删除的旧条款？](https://blog.csdn.net/sjdgehi/article/details/173101914)
