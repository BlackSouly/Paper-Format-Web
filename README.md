# Paper Format Skill

一个面向论文格式规范化的本地项目。当前核心能力包括：

- 基于规则包对 `.docx` 进行严格规范化
- 自动将 `.doc` 转为 `.docx` 后继续处理
- 输出规范化文档、严格修改报告、红字标注版
- 提供 CLI、批量处理入口，以及本机 Windows 网页入口
- 提供“解析论文结构”网页能力，只上传论文即可查看结构预览
- 提供“提取学校规范 `.docx` 候选规则”网页能力，只做候选提取与展示

## 快速入口

- [最简使用流程](docs/最简使用流程.md)
- [表格规则说明](docs/表格规则说明.md)
- [性能基准说明](docs/性能基准说明.md)
- [网页项目使用说明](docs/网页项目使用说明.md)
- [网页项目设计 Spec](docs/superpowers/specs/2026-04-21-paper-format-webapp-design.md)
- [网页项目实现计划](docs/superpowers/plans/2026-04-21-paper-format-webapp.md)
- [结构预览设计 Spec](docs/superpowers/specs/2026-04-21-document-structure-preview-design.md)
- [结构预览实现计划](docs/superpowers/plans/2026-04-21-document-structure-preview.md)
- [学校规范 `.docx` 候选规则提取 Spec](docs/superpowers/specs/2026-04-21-spec-docx-rule-candidate-extraction-design.md)
- [学校规范 `.docx` 候选规则提取计划](docs/superpowers/plans/2026-04-21-spec-docx-rule-candidate-extraction.md)

## 当前输出

每次规范化默认会生成：

- `xxx_规范化.docx`
- `xxx_规范化_修改报告.csv`
- `xxx_规范化_红字标注版.docx`

如果开启 `benchmark`，还会额外生成：

- `benchmark_summary.csv`

如果使用网页“解析论文结构”能力，还会额外生成：

- `document_structure_summary.json`

如果使用网页“提取学校规范 .docx 候选规则”能力，还会额外生成：

- `rule_candidate_summary.json`

## 项目目录

```text
输入文档/                    待处理的 .doc / .docx
规则化文件夹/                当前使用的规则 CSV
输出文档/                    处理结果和 benchmark 汇总
docs/                       项目说明文档
rules/                      已整理好的规则包
src/                        核心规范化引擎
templates/                  规则模板
tests/                      自动化测试
webapp/                     本机 Windows 网页项目
运行批量规范化.ps1          默认批量入口
```

## 核心规则包

一个有效规则包由 6 个 CSV 组成：

- `document_rules.csv`
- `paragraph_rules.csv`
- `numbering_rules.csv`
- `table_rules.csv`
- `special_object_rules.csv`
- `report_schema.csv`

模板见：

- `templates/paper-format-rules/`

已整理规则包示例见：

- `rules/njnu_news_phase1/`
- `rules/zhuhuanqin_phase1/`

## CLI 最小使用方式

### 单文件

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand\src'
python -c "from paper_format_normalizer.cli import main; main()" normalize --input "C:\Users\admin\Desktop\JJBand\输入文档\你的文档.docx"
```

默认会读取：

- `C:\Users\admin\Desktop\JJBand\规则化文件夹`

默认会写入：

- `C:\Users\admin\Desktop\JJBand\输出文档`

### 批量

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand\src'
python -c "from paper_format_normalizer.cli import main; main()" normalize-batch
```

也可以直接运行：

- `C:\Users\admin\Desktop\JJBand\运行批量规范化.ps1`

## Benchmark

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand\src'
python -c "from paper_format_normalizer.cli import main; main()" benchmark --input "C:\Users\admin\Desktop\JJBand\输入文档\你的文档.docx" --rules C:\Users\admin\Desktop\JJBand\规则化文件夹 --output-dir C:\Users\admin\Desktop\JJBand\输出文档 --repeat 3
```

benchmark 会输出这些指标：

- `prepare_input_seconds`
- `load_rules_seconds`
- `parse_docx_seconds`
- `classify_document_seconds`
- `load_document_seconds`
- `apply_rules_seconds`
- `save_normalized_docx_seconds`
- `write_report_seconds`
- `build_annotation_plan_seconds`
- `write_annotated_docx_seconds`
- `total_seconds`

详细解释见 [性能基准说明](docs/性能基准说明.md)。

## 网页项目最小说明

网页项目第一版定位是：

- 仅限本机 Windows
- 上传 1 个论文文档
- 上传 1 个规则包 zip
- 同步执行规范化
- 返回下载结果

同时提供两个独立入口：

- `解析论文结构`
- `提取学校规范 .docx 候选规则`

### 解析论文结构

这个入口只需要上传论文文档，不需要规则包。系统会：

- 解析文档结构
- 返回网页结构预览
- 生成 `document_structure_summary.json`

### 提取学校规范 `.docx` 候选规则

这个入口只需要上传学校规范 `.docx`，不需要规则包。系统会：

- 解析规范文档结构
- 提取候选规则并按 6 个规则域分组展示
- 生成 `rule_candidate_summary.json`

这个入口当前只做候选提取，不做以下事情：

- 不生成正式规则包
- 不直接生成 6 个正式 CSV
- 不直接进入规范化执行

启动命令：

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand;C:\Users\admin\Desktop\JJBand\src'
uvicorn webapp.app:app --reload
```

网页能力说明见 [网页项目使用说明](docs/网页项目使用说明.md)。

## 结构预览会展示什么

当前“解析论文结构”页面会展示：

- 标题候选
- 正文段落总数
- 页眉摘要
- 页脚摘要
- 表格摘要
- 样式分布
- `document_structure_summary.json` 下载链接

这项能力只做“解析并展示”，不自动生成规则，不修改原文档。

## 学校规范候选规则提取会展示什么

当前“提取学校规范 `.docx` 候选规则”页面会展示：

- `document_rules` 候选
- `paragraph_rules` 候选
- `numbering_rules` 候选
- `table_rules` 候选
- `special_object_rules` 候选
- `report_schema` 固定输出结构说明
- 候选 metadata 与 domain summary
- `rule_candidate_summary.json` 下载链接

这项能力只做“候选提取并展示”，不把候选直接视为正式规则。

## 边界说明

- `.docx`：原生支持
- `.doc`：自动转 `.docx` 后处理
- `PDF`：当前未接入自动转换链路
- 规则包缺文件、字段不合法、结构错误时会显式报错，不做自动修补
- “解析论文结构”不依赖规则包，也不会自动生成规则包
- “提取学校规范 `.docx` 候选规则”只接受 `.docx`，且不会自动生成正式规则包

## 验证

```powershell
$env:PYTHONPATH='C:\Users\admin\Desktop\JJBand\src'
pytest tests -q
```

## 候选规则勾选与草案导出

网页里的“提取学校规范 `.docx` 候选规则”现在支持继续做一层人工确认：

- 先上传学校规范 `.docx`
- 在候选规则预览页勾选要保留的候选
- 点击“生成草案规则包”
- 下载 `draft_rulepack.zip`

当前边界保持严格：

- 只会导出被勾选的候选
- 只有 `candidate_property` 和 `candidate_value` 都完整的候选才会真正写入草案规则包
- 已勾选但属性或值仍为空的候选会计入导出统计里的 `skipped`
- 生成的是“草案规则包”，不是正式规则包

## 候选字段补全

现在候选规则预览页还支持直接补全这两个字段：

- `candidate_property`
- `candidate_value`

当前设计边界是：

- 只允许编辑这两个可执行字段
- `target_domain` 和 `target_object` 继续保持只读
- 页面提交后会把编辑结果写回当前任务的 `rule_candidate_summary.json`
- 导出草案规则包时会使用最新编辑值

## 草案规则包导出后的 6 个 CSV 直链

当你在候选规则预览页成功点击“生成草案规则包”后，页面现在会直接提供：

- `draft_rulepack.zip`
- `document_rules.csv`
- `paragraph_rules.csv`
- `numbering_rules.csv`
- `table_rules.csv`
- `special_object_rules.csv`
- `report_schema.csv`

这些下载链接直接复用当前任务里已经生成的 CSV 文件，不会再额外生成第二套副本。

这意味着当前链路已经从：

- 上传学校规范 `.docx`
- 提取候选
- 勾选保留

推进到：

- 上传学校规范 `.docx`
- 提取候选
- 勾选保留
- 补全 `candidate_property / candidate_value`
- 导出可写入 6 个 CSV 的草案规则包
## 候选字段自动建议补全

学校规范 `.docx` 候选规则提取页现在会先做一层“确定性自动建议”。

当前只自动建议两个字段：
- `candidate_property`
- `candidate_value`

并且只覆盖明确、无歧义的术语映射，例如：
- `宋体 -> font_name = SimSun`
- `黑体 -> font_name = SimHei`
- `楷体 -> font_name = KaiTi`
- `仿宋 -> font_name = FangSong`
- `Times New Roman -> font_name = Times New Roman`
- `小四 -> font_size = 12pt`
- `三号 -> font_size = 16pt`
- `四号 -> font_size = 14pt`
- `五号 -> font_size = 10.5pt`
- `居中 -> alignment = center`
- `左对齐 -> alignment = left`
- `右对齐 -> alignment = right`
- `加粗 -> bold = true`
- `首行缩进2字符 -> first_line_indent = 0.74cm`
- `1.5倍行距 -> line_spacing = 18pt`
- `上边距 2.54cm -> page_margin_top = 2.54cm`
- `下边距 2.54cm -> page_margin_bottom = 2.54cm`
- `左边距 3.18cm -> page_margin_left = 3.18cm`
- `右边距 3.18cm -> page_margin_right = 3.18cm`

当前边界保持严格：
- 只自动建议 `candidate_property / candidate_value`
- 不改 `target_domain / target_object`
- 不新增候选行
- 已有人工填写值不会被覆盖
- 自动建议后仍需人工确认，再导出 `draft_rulepack.zip`

## 候选规则页本地即时筛选

候选规则预览页现在提供 3 个页面内即时筛选开关：
- `只看已勾选`
- `只看未补全`
- `只看有自动建议`

这 3 个开关支持叠加使用，只影响当前页面里的候选显示范围，方便先聚焦需要处理的候选。

当前边界保持不变：
- 这是页面内即时筛选，不会修改 `rule_candidate_summary.json`
- 不会改变勾选、编辑或导出的规则语义
- 导出 `draft_rulepack.zip` 和 6 个 CSV 时，仍然只取你实际勾选并补全后的候选
