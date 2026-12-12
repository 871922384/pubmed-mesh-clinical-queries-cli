"""Catalogue of the ten clinical study designs and their search filters.

The ten design keys mirror the public MeSH x design matrix published at
``global.jikeyan.cn``. Each design carries two NLM Clinical Queries style
presets: ``broad`` favours sensitivity and ``narrow`` favours specificity.

Every PubMed fragment is written as a single parenthesised block so it can be
safely combined with concept groups by :mod:`pubmed_queries_cli.queries`.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class ReportingStandard:
    """A reporting guideline associated with one or more designs."""

    key: str
    name_zh: str
    name_en: str
    items: int

    def as_dict(self) -> dict[str, object]:
        return {
            "key": self.key,
            "name_zh": self.name_zh,
            "name_en": self.name_en,
            "items": self.items,
        }


@dataclass(frozen=True)
class Design:
    """A study design, its reporting standards and its search filters."""

    key: str
    name_zh: str
    name_en: str
    family_zh: str
    family_en: str
    standards: tuple[str, ...]
    pubmed_broad: str
    pubmed_narrow: str
    europepmc_broad: str
    europepmc_narrow: str
    openalex_types: tuple[str, ...]
    note_zh: str
    note_en: str

    def pubmed(self, scope: str) -> str:
        return self.pubmed_narrow if scope == "narrow" else self.pubmed_broad

    def europepmc(self, scope: str) -> str:
        return self.europepmc_narrow if scope == "narrow" else self.europepmc_broad

    def as_dict(self) -> dict[str, object]:
        return {
            "key": self.key,
            "name_zh": self.name_zh,
            "name_en": self.name_en,
            "family_zh": self.family_zh,
            "family_en": self.family_en,
            "standards": list(self.standards),
            "pubmed": {
                "broad": self.pubmed_broad,
                "narrow": self.pubmed_narrow,
            },
            "europepmc": {
                "broad": self.europepmc_broad,
                "narrow": self.europepmc_narrow,
            },
            "openalex_types": list(self.openalex_types),
            "note_zh": self.note_zh,
            "note_en": self.note_en,
        }


STANDARDS: Mapping[str, ReportingStandard] = {
    "CONSORT": ReportingStandard(
        key="CONSORT",
        name_zh="CONSORT 2010 随机对照试验报告规范",
        name_en="CONSORT 2010 statement for randomised trials",
        items=25,
    ),
    "PRISMA": ReportingStandard(
        key="PRISMA",
        name_zh="PRISMA 2020 系统综述报告规范",
        name_en="PRISMA 2020 statement for systematic reviews",
        items=27,
    ),
    "PRISMA-P": ReportingStandard(
        key="PRISMA-P",
        name_zh="PRISMA-P 2015 系统综述方案规范",
        name_en="PRISMA-P 2015 statement for systematic review protocols",
        items=26,
    ),
    "STROBE": ReportingStandard(
        key="STROBE",
        name_zh="STROBE 观察性研究报告规范",
        name_en="STROBE statement for observational studies",
        items=22,
    ),
    "STARD": ReportingStandard(
        key="STARD",
        name_zh="STARD 2015 诊断准确性研究报告规范",
        name_en="STARD 2015 statement for diagnostic accuracy studies",
        items=30,
    ),
    "TRIPOD": ReportingStandard(
        key="TRIPOD",
        name_zh="TRIPOD 2015 临床预测模型报告规范",
        name_en="TRIPOD 2015 statement for prediction models",
        items=27,
    ),
    "CARE": ReportingStandard(
        key="CARE",
        name_zh="CARE 2013 病例报告报告规范",
        name_en="CARE 2013 statement for case reports",
        items=13,
    ),
}


DESIGNS: dict[str, Design] = {
    "rct": Design(
        key="rct",
        name_zh="随机对照试验",
        name_en="Randomised controlled trial",
        family_zh="干预性研究",
        family_en="Interventional study",
        standards=("CONSORT",),
        pubmed_broad=(
            'Randomized Controlled Trial[ptyp] OR "randomized controlled trial"[tiab] '
            "OR randomised[tiab] OR randomized[tiab] OR \"random allocation\"[tiab] "
            'OR placebo[tiab] OR "controlled clinical trial"[ptyp]'
        ),
        pubmed_narrow=(
            'Randomized Controlled Trial[ptyp] OR "randomized controlled trial"[tiab]'
        ),
        europepmc_broad=(
            '(PUB_TYPE:"Randomized Controlled Trial" '
            'OR TITLE_ABS:"randomized controlled trial" OR TITLE_ABS:randomised '
            "OR TITLE_ABS:randomized OR TITLE_ABS:placebo)"
        ),
        europepmc_narrow=(
            '(PUB_TYPE:"Randomized Controlled Trial" '
            'OR TITLE_ABS:"randomized controlled trial")'
        ),
        openalex_types=("article",),
        note_zh="适用于平行组、交叉与析因设计的随机对照试验，优先检索注册平台记录。",
        note_en="Covers parallel-group, crossover and factorial randomised trials; check trial registries as well.",
    ),
    "meta-analysis": Design(
        key="meta-analysis",
        name_zh="系统综述与 Meta 分析",
        name_en="Systematic review and meta-analysis",
        family_zh="二次研究",
        family_en="Evidence synthesis",
        standards=("PRISMA", "PRISMA-P"),
        pubmed_broad=(
            'Meta-Analysis[ptyp] OR "systematic review"[ptyp] OR "meta-analysis"[tiab] '
            'OR "meta-analyses"[tiab] OR "systematic review"[tiab] '
            'OR "pooled analysis"[tiab]'
        ),
        pubmed_narrow=(
            'Meta-Analysis[ptyp] OR "meta-analysis"[tiab] OR "meta-analyses"[tiab]'
        ),
        europepmc_broad=(
            '(PUB_TYPE:"Meta-Analysis" OR PUB_TYPE:"Systematic Review" '
            'OR TITLE_ABS:"meta-analysis" OR TITLE_ABS:"systematic review" '
            'OR TITLE_ABS:"pooled analysis")'
        ),
        europepmc_narrow=(
            '(PUB_TYPE:"Meta-Analysis" OR TITLE_ABS:"meta-analysis")'
        ),
        openalex_types=("review",),
        note_zh="定量合并研究；若只做叙述性综合，请改用 systematic-review。",
        note_en="Quantitative pooling; use systematic-review when the synthesis is narrative only.",
    ),
    "systematic-review": Design(
        key="systematic-review",
        name_zh="系统综述（不含 Meta 分析）",
        name_en="Systematic review without meta-analysis",
        family_zh="二次研究",
        family_en="Evidence synthesis",
        standards=("PRISMA", "PRISMA-P"),
        pubmed_broad=(
            '"Systematic Review"[ptyp] OR "systematic review"[tiab] '
            'OR "systematic reviews as topic"[MeSH Terms] OR PRISMA[tiab] '
            'OR "scoping review"[tiab]'
        ),
        pubmed_narrow=(
            '"Systematic Review"[ptyp] OR "systematic review"[tiab]'
        ),
        europepmc_broad=(
            '(PUB_TYPE:"Systematic Review" OR TITLE_ABS:"systematic review" '
            "OR TITLE_ABS:PRISMA OR TITLE_ABS:\"scoping review\")"
        ),
        europepmc_narrow=(
            '(PUB_TYPE:"Systematic Review" OR TITLE_ABS:"systematic review")'
        ),
        openalex_types=("review",),
        note_zh="适用于叙述性综合、范围综述与未做定量合并的系统综述。",
        note_en="For narrative synthesis, scoping reviews and systematic reviews without pooling.",
    ),
    "cohort": Design(
        key="cohort",
        name_zh="队列研究",
        name_en="Cohort study",
        family_zh="观察性研究",
        family_en="Observational study",
        standards=("STROBE",),
        pubmed_broad=(
            "Cohort Studies[MeSH Terms] OR cohort[tiab] OR longitudinal[tiab] "
            'OR prospective[tiab] OR retrospective[tiab] OR "follow-up study"[tiab]'
        ),
        pubmed_narrow=(
            '"Cohort Studies"[MeSH Terms] OR "cohort study"[tiab] OR "cohort studies"[tiab]'
        ),
        europepmc_broad=(
            "(TITLE_ABS:cohort OR TITLE_ABS:longitudinal OR TITLE_ABS:prospective "
            "OR TITLE_ABS:retrospective OR TITLE_ABS:\"follow-up study\")"
        ),
        europepmc_narrow=(
            '(TITLE_ABS:"cohort study" OR TITLE_ABS:"cohort studies")'
        ),
        openalex_types=("article",),
        note_zh="前瞻或回顾性随访设计；需同时检索暴露测量与失访描述。",
        note_en="Prospective or retrospective follow-up; also search for exposure measurement and loss to follow-up.",
    ),
    "case-control": Design(
        key="case-control",
        name_zh="病例对照研究",
        name_en="Case-control study",
        family_zh="观察性研究",
        family_en="Observational study",
        standards=("STROBE",),
        pubmed_broad=(
            'Case-Control Studies[MeSH Terms] OR "case-control"[tiab] '
            'OR "case control"[tiab] OR "odds ratio"[tiab] OR "matched controls"[tiab]'
        ),
        pubmed_narrow=(
            '"Case-Control Studies"[MeSH Terms] OR "case-control"[tiab] '
            'OR "case control"[tiab]'
        ),
        europepmc_broad=(
            '(TITLE_ABS:"case-control" OR TITLE_ABS:"case control" '
            'OR TITLE_ABS:"odds ratio" OR TITLE_ABS:"matched controls")'
        ),
        europepmc_narrow=(
            '(TITLE_ABS:"case-control" OR TITLE_ABS:"case control")'
        ),
        openalex_types=("article",),
        note_zh="匹配设计需报告匹配因素与对照来源，避免生存偏倚。",
        note_en="Matched designs should report matching factors and control source to avoid survival bias.",
    ),
    "cross-sectional": Design(
        key="cross-sectional",
        name_zh="横断面研究",
        name_en="Cross-sectional study",
        family_zh="观察性研究",
        family_en="Observational study",
        standards=("STROBE",),
        pubmed_broad=(
            '"Cross-Sectional Studies"[MeSH Terms] OR "cross-sectional"[tiab] '
            'OR "cross sectional"[tiab] OR "prevalence study"[tiab] OR survey[tiab]'
        ),
        pubmed_narrow=(
            '"Cross-Sectional Studies"[MeSH Terms] OR "cross-sectional study"[tiab] '
            'OR "cross sectional study"[tiab]'
        ),
        europepmc_broad=(
            '(TITLE_ABS:"cross-sectional" OR TITLE_ABS:"cross sectional" '
            "OR TITLE_ABS:prevalence OR TITLE_ABS:survey)"
        ),
        europepmc_narrow=(
            '(TITLE_ABS:"cross-sectional study" OR TITLE_ABS:"cross sectional study")'
        ),
        openalex_types=("article",),
        note_zh="用于患病率与横断面关联；不能单独推断时序或因果。",
        note_en="For prevalence and cross-sectional association; cannot establish temporality on its own.",
    ),
    "diagnostic": Design(
        key="diagnostic",
        name_zh="诊断准确性研究",
        name_en="Diagnostic accuracy study",
        family_zh="诊断研究",
        family_en="Diagnostic study",
        standards=("STARD",),
        pubmed_broad=(
            '"Diagnostic Techniques and Procedures"[MeSH Terms] '
            'OR "Sensitivity and Specificity"[MeSH Terms] '
            'OR "diagnostic accuracy"[tiab] OR sensitivity[tiab] '
            'OR specificity[tiab] OR "ROC curve"[tiab]'
        ),
        pubmed_narrow=(
            '"Sensitivity and Specificity"[MeSH Terms] '
            'OR "diagnostic accuracy"[tiab]'
        ),
        europepmc_broad=(
            '(TITLE_ABS:"diagnostic accuracy" OR TITLE_ABS:sensitivity '
            "OR TITLE_ABS:specificity OR TITLE_ABS:\"ROC curve\")"
        ),
        europepmc_narrow=(
            '(TITLE_ABS:"diagnostic accuracy" OR TITLE_ABS:"sensitivity and specificity")'
        ),
        openalex_types=("article",),
        note_zh="需同时检索参考标准、阈值预设与不确定结果的处理。",
        note_en="Also search for the reference standard, prespecified thresholds and indeterminate results.",
    ),
    "survival": Design(
        key="survival",
        name_zh="生存与时间-事件分析",
        name_en="Survival and time-to-event analysis",
        family_zh="时间-事件研究",
        family_en="Time-to-event study",
        standards=("STROBE", "CONSORT"),
        pubmed_broad=(
            '"Survival Analysis"[MeSH Terms] OR "Kaplan-Meier"[tiab] '
            'OR "hazard ratio"[tiab] OR "proportional hazards"[tiab] '
            'OR survival[tiab] OR "time-to-event"[tiab]'
        ),
        pubmed_narrow=(
            '"Survival Analysis"[MeSH Terms] OR "Kaplan-Meier"[tiab] '
            'OR "hazard ratio"[tiab]'
        ),
        europepmc_broad=(
            '(TITLE_ABS:"Kaplan-Meier" OR TITLE_ABS:"hazard ratio" '
            'OR TITLE_ABS:"proportional hazards" OR TITLE_ABS:survival '
            'OR TITLE_ABS:"time-to-event")'
        ),
        europepmc_narrow=(
            '(TITLE_ABS:"Kaplan-Meier" OR TITLE_ABS:"hazard ratio")'
        ),
        openalex_types=("article",),
        note_zh="需定义时间起点、事件与删失规则；非比例风险时补充 RMST。",
        note_en="Define time origin, events and censoring; add RMST when hazards are non-proportional.",
    ),
    "prediction-model": Design(
        key="prediction-model",
        name_zh="临床预测模型",
        name_en="Clinical prediction model",
        family_zh="预测研究",
        family_en="Prediction study",
        standards=("TRIPOD",),
        pubmed_broad=(
            '"Models, Statistical"[MeSH Terms] OR "prediction model"[tiab] '
            'OR "clinical prediction rule"[tiab] OR "risk prediction"[tiab] '
            'OR "risk score"[tiab] OR nomogram[tiab] OR "machine learning"[tiab]'
        ),
        pubmed_narrow=(
            '"prediction model"[tiab] OR "clinical prediction rule"[tiab] '
            'OR "risk score"[tiab] OR nomogram[tiab]'
        ),
        europepmc_broad=(
            '(TITLE_ABS:"prediction model" OR TITLE_ABS:"clinical prediction rule" '
            'OR TITLE_ABS:"risk prediction" OR TITLE_ABS:"risk score" '
            "OR TITLE_ABS:nomogram)"
        ),
        europepmc_narrow=(
            '(TITLE_ABS:"prediction model" OR TITLE_ABS:"clinical prediction rule" '
            "OR TITLE_ABS:nomogram)"
        ),
        openalex_types=("article",),
        note_zh="区分开发集与验证集；报告区分度、校准度与决策曲线。",
        note_en="Separate development from validation; report discrimination, calibration and decision curves.",
    ),
    "case-report": Design(
        key="case-report",
        name_zh="病例报告",
        name_en="Case report",
        family_zh="病例描述",
        family_en="Case description",
        standards=("CARE",),
        pubmed_broad=(
            '"Case Reports"[ptyp] OR "case report"[tiab] OR "case series"[tiab] '
            'OR "case reports as topic"[MeSH Terms]'
        ),
        pubmed_narrow=(
            '"Case Reports"[ptyp] OR "case report"[tiab]'
        ),
        europepmc_broad=(
            '(PUB_TYPE:"Case Reports" OR TITLE_ABS:"case report" '
            'OR TITLE_ABS:"case series")'
        ),
        europepmc_narrow=(
            '(PUB_TYPE:"Case Reports" OR TITLE_ABS:"case report")'
        ),
        openalex_types=("article",),
        note_zh="单个或少量病例的描述性报告；不用于推断疗效或因果。",
        note_en="Descriptive reports of one or a few cases; not for inferring efficacy or causation.",
    ),
}

DESIGN_KEYS: tuple[str, ...] = tuple(DESIGNS)

SCOPES: tuple[str, ...] = ("broad", "narrow")


def get_design(key: str) -> Design:
    """Return a design by key, raising ``KeyError`` with the valid keys."""

    try:
        return DESIGNS[key]
    except KeyError as exc:
        raise KeyError(
            f"unknown design {key!r}; choose one of: {', '.join(DESIGN_KEYS)}"
        ) from exc


def standards_for(design: Design) -> tuple[ReportingStandard, ...]:
    return tuple(STANDARDS[key] for key in design.standards)
