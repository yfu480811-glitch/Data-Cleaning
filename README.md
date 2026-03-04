# LLM Data Cleaner

> 一个面向 **LLM 训练数据质量控制** 的工程化清洗管线：
> **可解释过滤 + MinHash-LSH 近似去重 + 可观测统计与可视化**。

如果你只看第一屏，这个项目的价值是：

- 把原始数据从 `raw` 变成可训练的 `clean`，并且每一步都有明确理由与统计。  
- 不只“过滤”，而是“**可解释过滤**”：每条被丢弃的数据都有 `reason`。  
- 不只“去重”，而是“**可扩展去重**”：`SHA1` 精确去重 + `MinHash-LSH` 近似去重，兼顾质量与性能。  
- 不只“跑完”，而是“**可观测**”：输出 summary / 样本 / plots，便于人工复核与面向业务汇报。

---

## 1) 项目概览

完整流程：

`Load -> Adapt -> Normalize -> BasicFilter -> ExactDedup -> NearDedup -> QualityFilter -> Export`

核心能力：

- **LLM 数据质量控制**：基础规则过滤 + 质量分阈值过滤。  
- **可解释过滤**：`too_short_response / low_cjk_ratio / near_duplicate / low_quality_score` 等可追踪原因。  
- **近似去重能力**：基于字符 n-gram 的 MinHash-LSH，避免全量 O(n²) 两两比较。  
- **可观测统计**：每阶段输入/输出、丢弃率、Top reason、质量分分布、长度分布。

---

## 2) 快速开始

### 2.1 运行清洗

```bash
PYTHONPATH=src python -m llm_data_cleaner run --config configs/default.yaml --max-samples 2000
```

### 2.2 运行测试

```bash
pytest -q
```

---

## 3) 输出产物（可直接用于复核/汇报）

运行后默认生成：

- `outputs/normalized.jsonl`：标准化后的中间结果（便于排查前置清洗问题）
- `outputs/cleaned.jsonl`：最终清洗后结果（兼容输出）
- `outputs/clean/clean.jsonl`：最终主导出
- `outputs/clean/samples_kept.jsonl`：保留样本（默认抽样 50）
- `outputs/clean/samples_dropped.jsonl`：丢弃样本（默认抽样 50）
- `outputs/stats/summary.json`：结构化统计摘要
- `outputs/stats/plots/`：
  - `length_distribution.png`
  - `drop_reasons_topn.png`
  - `quality_score_distribution.png`

---

## 4) 设计决策（Why）

### 4.1 为什么用**字符 5-gram**做 near dedup

- 面向中英文混合、无稳定分词边界的数据更稳健。  
- 避免分词器依赖，迁移成本低。  
- 对“微小改写、标点变化、轻微模板噪声”有较好容忍度。

### 4.2 为什么默认阈值取 **0.85**（near dedup 相似度）

- 阈值太低（如 0.6）会误杀语义相关但信息增量仍有价值的样本。  
- 阈值太高（如 0.95）会漏掉大量“几乎重复”的模板化数据。  
- 0.85 是工程上常见折中点：先控误杀，再通过样本复核微调。

> 注：当前 `configs/default.yaml` 里的示例阈值可按业务数据分布调整；建议结合 `samples_dropped.jsonl` 做 A/B 对比后再固化。

### 4.3 为什么必须做 **reason tracking**

- 没有 reason，清洗过程不可解释，团队无法建立信任。  
- 有 reason 才能做迭代：知道是“短答太多”还是“近重复过多”。  
- 能直接支持数据治理与审计：每条丢弃都有来源和依据。

---

## 5) 结果解读模板（可直接复用到报告）

你可以按下面模板解读一次运行结果：

### 5.1 Raw vs Clean

- `raw_count = X`
- `after_quality_filter_count = Y`
- **整体保留率**：`Y / X`

结论示例：
> 本次清洗从 5000 条原始数据保留 3412 条，保留率 68.2%，主要清除重复与低质量短答。

### 5.2 去重比例

- `dedup.before = A`
- `dedup.after = B`
- `dedup.drop_rate = (A-B)/A`

结论示例：
> 去重阶段移除 7.9% 样本，说明上游存在中等强度模板复用。

### 5.3 Top Drop Reasons

关注 `drop_reasons.by_reason` 前 3 项：

- 如果 `too_short_response` 高：说明来源数据答复粒度不足。  
- 如果 `near_duplicate` 高：说明同质化/改写复用严重。  
- 如果 `low_quality_score` 高：说明文本噪声与重复模式明显。

### 5.4 质量分分布怎么看

- 看 `quality.mean / p50 / p90`：整体质量与头部质量。  
- 看 histogram：
  - `0.0~0.4` 占比高：需要提升过滤或上游采样质量。  
  - `0.6~1.0` 占比高：当前策略较稳，可尝试提高阈值追求更高纯度。

---

## 6) 面试可讲点（建议 3~6 分钟版本）

- 我把“数据清洗”做成了**可解释、可观测、可复盘**的流水线，而不是脚本堆叠。  
- 近似去重采用 **MinHash-LSH**，把潜在 O(n²) 问题转为可扩展方案，适合万级以上样本。  
- 每条 drop 都有 `reason`，并输出抽样复核文件，兼顾自动化与人工质检闭环。  
- 质量分不是黑盒模型，而是基于长度/CJK/标点/重复度的可解释特征组合。  
- 统计与图表输出可直接用于周报/项目复盘，支持阈值调参与策略迭代。

---

## 7) 可扩展方向

- **Perplexity filtering**：引入语言模型困惑度，识别不自然文本。  
- **Embedding 去重**：语义级近重复识别（可结合 ANN 索引）。  
- **数据漂移监控**：按时间窗口监控长度分布、质量分、reason 占比变化。  
- **领域规则插件化**：为客服、代码、医疗等垂类提供可插拔过滤器。  
- **主动学习闭环**：把人工复核结果回流为阈值与规则优化信号。

---

## 8) 适合放在简历中的一句话

> 设计并实现了一个面向 LLM 训练数据的可解释清洗系统，集成规则过滤、MinHash-LSH 近似去重、质量评分与可观测统计，将原始数据治理流程产品化并可复盘化。


## 9) 生成清洗报告（REPORT.md）

当 `outputs/stats/summary.json` 与 `outputs/stats/plots/*.png` 已生成后，可执行：

```bash
python scripts/generate_report.py   --summary outputs/stats/summary.json   --plots-dir outputs/stats/plots   --output outputs/stats/REPORT.md   --dataset-name HuggingFaceH4/ultrachat_200k   --split train
```

生成文件：
- `outputs/stats/REPORT.md`

`REPORT.md` 包含：
- 数据集信息
- pipeline 步骤表格（每步 input/output/dropped/drop_rate）
- 关键指标（raw/clean、dedup、quality）
- Top drop reasons
- 自动插入 plots 目录下的 png（相对路径）

