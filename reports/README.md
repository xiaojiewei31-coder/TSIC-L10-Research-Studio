# 客户 PDF 报告

## 交付用途

客户报告提供一页 PDF，突出建议、评价依据、关键数据和适用范围。正文来自已交付的 Markdown 报告，表格来自已复核的统计文件；LaTeX 只负责排版，不能改变研究结论或代替负责人验收。

AI Coding in Finance 课件 `1_intro_ai_coding-1.pdf` 的第 6 页明确以 LaTeX 标准化 PDF 报告，第 13 页展示数据、脚本、表格、memo 与 Git 的可复现交付链，第 35 页布置单页 LaTeX memo，第 40 页给出结论、数据、来源及工具使用说明的样式。本产品采用相同的交付思路，保留自己的公司标识和合成研究范围。

## 生成报告

需要 Python 3.10+、TeX Live 或 MacTeX 中的 XeLaTeX，以及 ctex、Fandol、TeX Gyre 字体和 Adobe CMap 资源。另安装可选 PDF 检查依赖：

```sh
python3 -m pip install -r requirements-pdf.txt
python3 src/build_client_pdf.py
```

输出为 `output/pdf/client_report.pdf`。源文件是 `reports/client_report.tex`，排版模板是 `reports/client_report_template.tex`。辅助编译文件位于忽略提交的 `reports/build/`。无需网络、公司系统或模型 API。

如果使用 Codex LaTeX 插件，可指定其编译入口：

```sh
python3 src/build_client_pdf.py --plugin-script /path/to/latex/scripts/compile_latex.py
```

该入口已实际用于编译本报告。插件调用现有 MacTeX 的 XeLaTeX/latexmk；源码和普通命令行入口仍可在其他具备 TeX 环境的机器运行。不安装 TeX 时，可直接阅读随包 PDF，或用 `--prepare-only` 核验输入并生成 TeX。

## 质量控制

生成前核对团队交接文件与输入摘要，并独立复核统计。编译后检查单页、数字、合成标识、负责人待审阅状态、缺字和超出版面。对于依赖外部 Adobe 字体映射的中文字体，嵌入已安装的 Unicode 映射，使中文可以提取和搜索。

`plugin_compile_receipt.json` 记录实际插件编译结果；普通命令行编译也已运行通过。`pdf_build_receipt.json` 保存来源、TeX 和当前 PDF 的 SHA 及自动检查结果。`pdf_visual_review.json` 保存渲染后的人工式页面检查记录。重新生成可能改变 PDF 元数据和文件摘要；视觉检查记录仅适用于其绑定的那份 PDF。

此功能属于报告编排与交付。运行它不会重新调度三个研究 Agent，也不会扩展样本、改写已存档的团队活动或生成真实市场绩效。
