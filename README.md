# pubmed-mesh-clinical-queries-cli

**One command, a balanced and reproducible literature search — for ten clinical study designs, with NLM Clinical Queries style presets and a PRISMA-S record.**

`pubmed-query` turns a MeSH term, an optional PICO sketch and a study design
into three copy-ready searches: a PubMed Boolean string, a Europe PMC query and
an OpenAlex filter URL. Every string is built from parenthesised blocks, so the
output can be pasted, archived and re-run without silent precedence errors.

The ten design keys mirror the public MeSH × design matrix at
<https://global.jikeyan.cn/en/mesh/> — the same 30,956 MeSH descriptors ×
10 designs published by the site. The API behind that matrix is at
<https://global.jikeyan.cn/api/v1/mesh/search>.

Zero third-party runtime dependencies. Python 3.10 or newer.

> **Scope.** This is a literature-search and methods-teaching aid. It is not a
> substitute for professional clinical judgement, does not provide diagnosis or
> treatment decisions, does not circumvent publisher access controls, and
> carries no citation metrics or patient records. Verify every strategy with a
> second reviewer before using it in a review.

---

## Why this tool

A search string that looks right often is not. Missing parentheses change
precedence, lowercase `and` is read as a word, an invented field tag makes the
whole line fail, and an unreported limit makes the search impossible to
reproduce. This CLI removes those failure modes:

- **Balanced by construction.** Concept groups, design filters and limits are
  each wrapped before they are joined, so the query is always well formed.
- **Two documented presets.** `--scope broad` favours sensitivity;
  `--scope narrow` favours specificity. Both are local, transparent
  approximations of the NLM Clinical Queries idea, not official NLM filters.
- **Three databases at once.** PubMed, Europe PMC and OpenAlex are generated
  from the same concept structure, so the records stay comparable.
- **PRISMA-S ready.** The Markdown output includes the search date, databases,
  interface, limits, deduplication plan, peer-review step and the full strings.
- **Static validation.** `pubmed-query validate` checks parentheses, quotes,
  Boolean operator case and field-tag spelling before anything is sent to a
  database.

## Install

```bash
python3 -m pip install .
pubmed-query --version
```

From a checkout without installing:

```bash
PYTHONPATH=src python3 -m pubmed_queries_cli --version
```

## Quick start

### Build a search for one design

```bash
pubmed-query build \
  --design rct \
  --mesh "Atrial Fibrillation" \
  --synonyms "AFib,AF" \
  --intervention "Apixaban" \
  --comparator "Warfarin" \
  --outcome "Stroke" \
  --scope broad \
  --years 2020:2026 \
  --humans-only \
  --oa-only \
  --lang en \
  --md
```

The Markdown report contains:

1. the concept blocks and their Boolean groups;
2. the full PubMed query and a direct PubMed link;
3. the Europe PMC query and a direct Europe PMC link;
4. the OpenAlex filter URL;
5. the MeSH matrix page and API links;
6. a PRISMA-S search record with the full strings.

Add `--json` instead of `--md` for a stable `pubmed-query/v1` document.

### Combine PICO concepts

```bash
pubmed-query pico \
  --design diagnostic \
  --p "adults|elderly" \
  --i "point-of-care ultrasound" \
  --c "computed tomography" \
  --o "pulmonary embolism" \
  --years 2018:2026 \
  --json
```

Each P/I/C/O element becomes one parenthesised group. A vertical bar separates
synonyms inside an element; groups are joined with `AND`.

### List designs and reporting standards

```bash
pubmed-query designs
pubmed-query designs --json
```

### Validate any PubMed string

```bash
pubmed-query validate '("Sepsis"[MeSH Terms]) AND ("cohort study"[tiab])'
pubmed-query validate 'heart and lung' --json
```

Exit code `0` means valid, `1` means the query has at least one error, `2` is an
argument-parsing error.

## The ten designs

| Key | 中文 | English | Reporting standard |
| --- | --- | --- | --- |
| `rct` | 随机对照试验 | Randomised controlled trial | CONSORT 2010 |
| `meta-analysis` | 系统综述与 Meta 分析 | Systematic review and meta-analysis | PRISMA 2020 + PRISMA-P |
| `systematic-review` | 系统综述（不含 Meta 分析） | Systematic review without meta-analysis | PRISMA 2020 + PRISMA-P |
| `cohort` | 队列研究 | Cohort study | STROBE |
| `case-control` | 病例对照研究 | Case-control study | STROBE |
| `cross-sectional` | 横断面研究 | Cross-sectional study | STROBE |
| `diagnostic` | 诊断准确性研究 | Diagnostic accuracy study | STARD 2015 |
| `survival` | 生存与时间-事件分析 | Survival and time-to-event analysis | STROBE + CONSORT |
| `prediction-model` | 临床预测模型 | Clinical prediction model | TRIPOD 2015 |
| `case-report` | 病例报告 | Case report | CARE 2013 |

## Broad and narrow presets

| Scope | Intent | Typical effect |
| --- | --- | --- |
| `broad` | sensitivity-weighted | more records, more screening |
| `narrow` | specificity-weighted | fewer records, higher precision |

Every filter is a plain OR block of MeSH terms, publication types and title or
abstract phrases. Nothing is hidden: use `pubmed-query designs --json` to read
the exact block for each design and scope.

## Query anatomy

A generated PubMed query has four layers:

```text
(population block) AND (intervention block) AND (design filter) AND (limits)
```

The population block uses `[MeSH Terms]` for the primary term and `[tiab]` for
synonyms. Intervention, comparator and outcome blocks use `[tiab]`. Limits add
publication years `[dp]`, language `[la]`, human studies `[MeSH Terms]` and
open-access full text `[filter]`/`[sb]`.

Europe PMC receives the same concepts with `MESH:`, `TITLE_ABS:` and `PUB_TYPE:`
fields. OpenAlex receives a plain-text `search` plus a structured `filter`
covering work type, publication dates, open-access status and language.

## PRISMA-S record

The generated Markdown table records the elements a reproducible search needs:

- search date and database set;
- interface and tool version;
- design, scope and reporting standard;
- limits and restrictions, written out in words;
- deduplication order (DOI, then PMID/PMCID, then normalised title and year);
- peer-review step;
- update rule (never overwrite an earlier record);
- reproducibility note and the three full strings.

## JSON output

`--json` emits a stable document:

```json
{
  "schema": "pubmed-query/v1",
  "design": {"key": "rct", "standards": ["CONSORT"]},
  "scope": "broad",
  "concepts": {"population": "..."},
  "pubmed": {"query": "...", "url": "...", "filter": "..."},
  "europepmc": {"query": "...", "url": "...", "filter": "..."},
  "openalex": {"url": "..."},
  "filters": {"years": ["2020", "2026"], "humans_only": true, "oa_only": true, "language": "en"},
  "links": {"mesh": "...", "api": "..."},
  "prisma_s": {"...": "..."},
  "disclaimer": "..."
}
```

Field names and shapes are part of the public contract; new optional fields may
be added, existing fields are not renamed within `pubmed-query/v1`.

## Development

```bash
python3 -m unittest discover -s tests -v
python3 -m build
```

The suite covers the ten designs × two scopes, PICO composition, parenthesis,
quote and field-tag validation, PRISMA-S rendering, CLI exit codes and a
repository-wide red-line scan. CI runs Python 3.10–3.13 and a built-wheel smoke
test.

## 中文说明

`pubmed-query` 是一个零依赖 Python 命令行工具，把 MeSH 主题词、PICO 要素与
研究设计组合成三条可直接复制的检索式：PubMed 布尔式、Europe PMC 检索式与
OpenAlex 过滤 URL，并附一份可归档的 PRISMA-S 检索记录。

十种研究设计（`rct`、`meta-analysis`、`systematic-review`、`cohort`、
`case-control`、`cross-sectional`、`diagnostic`、`survival`、
`prediction-model`、`case-report`）与
<https://global.jikeyan.cn/en/mesh/> 的 30,956 × 10 MeSH × 设计矩阵一一对应。

常用命令：

```bash
pubmed-query build --design cohort --mesh "Sepsis" --years 2020:2026 --humans-only
pubmed-query pico --design diagnostic --p "adults" --i "index test" --o "diagnosis"
pubmed-query designs --json
pubmed-query validate '("Sepsis"[MeSH Terms]) AND (cohort[tiab])'
```

- `--scope broad` 偏敏感度，`--scope narrow` 偏特异度；两者都是本地透明的
  NLM Clinical Queries 风格近似，不是 NLM 官方过滤器。
- 所有括号在拼接前成对包裹，避免优先级错误；`validate` 可离线检查括号、
  引号、布尔算符大小写与字段标签。
- 仅作文献检索与方法学教学辅助，不构成临床诊疗依据，不绕过出版方访问控制，
  不包含任何引文指标或患者记录。

## License

MIT. See [LICENSE](LICENSE).
