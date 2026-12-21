"""Build the ADR-079 §9 graded question set (IR-1430) from its authored sources.

    cd backend && python ../docs/evaluation/graded/build_set.py

A source passage is `[record_id, page, quote, grade]`; ids become titles here.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL = HERE.parent
sys.path.insert(0, str(EVAL.parent.parent / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

import django  # noqa: E402

django.setup()

from apps.ai.evaluation import graded_set as gs  # noqa: E402

SET_ID, VERSION = "graded-v1", 1
PAPER_SET_SHA256 = "6793dcadc793c1a3cdd831bc18b9091816e04d519e674e728e864aeef970c3d0"

#: Development-database Record ids of the 40 proxy papers, for authoring only.
RID = {
    20: 'Correlation-Free Transition Path Sampling through Shooting Point Generation Guided by Committor Learning',
    21: 'Expected Hypervolume Maximization for Multiobjective Optimization under Uncertainties',
    22: 'Learning to Solve Hard Problems in RL for LLMs by Never Giving Up',
    23: 'Online Adaptive Kernel Mixing for Gaussian Process Decision Making',
    24: 'Towards Active Cross-View Object Geo-Localization',
    25: 'Diverse Metallicities in Protoclusters at $z sim 3.4$ detected by Deep Learning',
    26: 'Exploring the observed properties of JWST Little Red Dots with cosmological simulations and dust radiative transfer',
    27: 'Extreme MgII Emission in Recently-Quenched Galaxies A New Sample of Intermediate-Redshift Post-Starburst Quasars from the DESI Early Data Release',
    28: 'Far-Ultraviolet diffuse emission as a tracer of Galactic extinction at the North Galactic Pole-with-annotations',
    29: 'From Density to Mass A New Parametrized Framework for Dark Matter Environment Around Black Holes',
    30: 'MATISSE in the era of GRAVITY+',
    31: 'Precise C-N-O Abundances of Individual Galaxies in the First Billion Years from Ultra-Deep, Rest-UV-to-Optical JWST Spectroscopy',
    32: 'Probing Spatial Variations in IGM Transmission Higher Ly$α$ Visibility in an H$α$-Selected Galaxy Overdensity at $zsimeq6.2$-with-annotations',
    33: 'The 2MIG isolated AGNs -- 4. Linking hot-dust reverberation to spectroscopically predicted BLR scales in IC~5287 and Mrk~845-with-annotations',
    34: 'ViCTORIA project A pilot study of the M49 region in the Virgo cluster in polarisation',
    35: 'Alignment-Path Distillation from Non-streaming ASR-LLMs for Streaming Speech Recognition',
    36: 'Multimodal Conversational Context for LLM-Based ASR Data Construction, Training, and Benchmark',
    37: 'Reading Emotions in the Token Space Discriminative Adaptation of SpeechLLMs for Emotion Recognition',
    38: 'State-Space-Based FIR Filtering on a Quantum Computer',
    39: 'TTM-Bench A Framework for Text-to-Music System Performance Benchmarking',
    40: 'Accelerating massive ensembles of ordinary differential equations-with-annotations',
    41: 'Can Fingers of God be Resummed',
    42: 'Empirical determination of the Galactic neutron star--black hole merger rate using StarTrack models-with-annotations',
    43: 'Freeze-in of anapole and charge-radius inelastic dark matter X-ray probes of a decoupled vector portal',
    44: 'GAIA meets LZ a high velocity tail-tale sign for dark matter-with-annotations',
    45: 'Gauge Backreaction in Standard Model Warm Inflation',
    46: 'Localized Enhancements of the Primordial Power Spectrum and the Abundance of Early Bright Galaxies',
    47: 'The abundance and emission of PAHs from the local to early Universe',
    48: 'The separate universe approach with non minimal coupling to gravity',
    49: 'Tide-and-Seek Anisotropic scale-dependent bias in the Lyman-alpha forest and designer samples-with-annotations',
    50: 'Beyond Linearity Semiparametric Solutions to Contamination Bias with Multi-valued Treatments',
    51: 'Cosine metric as a structural economic similarity measure',
    52: 'Noise-adjusted turnover in estimated networks',
    53: 'Stable Policy Learning',
    54: 'Using machine learning metrics to provide deeper insights into the performance of choice models',
    55: 'Evaluating Positive Feedback Adiabatic Logic in 16nm FinFET with a Realistic Power-Clock',
    56: 'Evaluation of Power-Clock Waveforms for Positive Feedback Adiabatic Logic in 16 nm FinFET Technology',
    57: 'HBFlex A Flexible Memory System for Bridging Fine-Grained LLM States and Coarse-Grained HBF Parallel Execution',
    58: 'MeshKV A Network-on-Chip KV Cache Fabric for Scalable Transformer Decoding Accelerators',
    59: 'Nested Parallel von Neumann Architecture and Nested BSP',
}
CORPUS = json.loads((EVAL / "answer-quality/corpus.json").read_text(encoding="utf-8"))
assert sorted(RID.values()) == sorted(p["title"] for p in CORPUS["papers"])
PROXY = {q["id"]: q for q in json.loads(
    (EVAL / "proxy_starter.json").read_text(encoding="utf-8"))["questions"]}


def question(raw: dict) -> dict:
    kind, source = raw["kind"], raw.get("src", "new")
    base = PROXY[source.split(":")[1]] if source.startswith("proxy_starter:") else {}
    q = {"kind": kind, "question": raw.get("q") or base["question"]}
    if kind in gs.FOLLOW_UP_KINDS:
        q["history"] = raw["h"]
        q["resolved_question"] = raw.get("r") or base["resolved_question"]
    q["expected_outcome"] = gs.NO_PASSAGE_KINDS.get(kind, "answer")
    q["passages"] = [{"record": RID[r], "page": p, "quote": text, "grade": g}
                     for r, p, text, g in raw.get("p", [])]
    q["reference_answer"] = raw["a"]
    q["source"] = source
    return q


def build() -> dict:
    raws = [raw for path in sorted((HERE / "sources").glob("*.json"))
            for raw in json.loads(path.read_text(encoding="utf-8"))]
    order = list(gs.KINDS)
    raws.sort(key=lambda raw: order.index(raw["kind"]))
    questions = [{"id": f"g{n:03d}", **question(raw)} for n, raw in enumerate(raws, 1)]
    return {
        "schema_version": gs.SCHEMA_VERSION, "set_id": SET_ID, "version": VERSION,
        "tier": "proxy", "label_status": "ai_drafted",
        "written_by": "claude-opus-5-5 (Claude Code), from the papers' chunk text",
        "notes": "IR-1430, ADR-079 §9. Questions, passages, grades and reference answers "
                 "written by an AI from the development database's chunk text; proxy_starter "
                 "questions were labelled again. Proxy corpus only: never a finding about "
                 "CIT-U research (ADR-023).",
        "corpus": {"snapshot_id": "proxy-arxiv-40",
                   # The same 40 papers answer-quality-v2 pins.
                   "paper_set_sha256": PAPER_SET_SHA256,
                   "titles": sorted(RID.values())},
        "kinds": gs.KINDS,
        "questions": gs.assign_splits(questions),
    }


if __name__ == "__main__":
    data = build()
    out = HERE / f"{SET_ID}.json"
    out.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{out.name}: {len(data['questions'])} questions")
