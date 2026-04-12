"""RAG evaluation suite using DeepEval.

Runs real queries against the real pipeline (OpenAI + Milvus), then evaluates
the quality of retrieval and generation using LLM-as-a-judge metrics.

No mocks — this tests the actual RAG system end-to-end.

Metrics used:
- Faithfulness: Is the answer grounded in the retrieved context?
- Answer Relevancy: Is the answer relevant to the question?
- Contextual Relevancy: Is the retrieved context relevant to the question?
- Contextual Precision: Are the most relevant chunks ranked highest?
- Contextual Recall: Does the context cover the expected answer?
- GEval (Correctness): Custom metric — is the answer factually correct?
"""

from __future__ import annotations

import pytest
from deepeval import evaluate
from deepeval.metrics import (
    AnswerRelevancyMetric,
    ContextualPrecisionMetric,
    ContextualRecallMetric,
    ContextualRelevancyMetric,
    FaithfulnessMetric,
    GEval,
)
from deepeval.test_case import LLMTestCase, LLMTestCaseParams

from rag_pipeline.config import Settings
from rag_pipeline.pipeline import RagPipeline

# ---------------------------------------------------------------------------
# Golden test set — questions with expected answers for evaluation
# ---------------------------------------------------------------------------

GOLDEN_SET = [
    {
        "question": "What is artificial intelligence?",
        "expected_answer": "Artificial intelligence is a field of computer science focused on creating systems that can perform tasks requiring human intelligence, such as learning, reasoning, and problem-solving.",
    },
    {
        "question": "What are the key topics covered in the documents?",
        "expected_answer": "The documents cover topics including AI, machine learning, natural language processing, deep learning, and reinforcement learning.",
    },
    {
        "question": "How does the RAG pipeline work?",
        "expected_answer": "The RAG pipeline ingests documents by chunking and embedding them, stores vectors in Milvus, then retrieves relevant chunks for a given question and generates an answer using an LLM.",
    },
]


@pytest.fixture(scope="module")
def pipeline():
    """Shared pipeline for all eval tests — real OpenAI + Milvus."""
    settings = Settings.from_env()
    p = RagPipeline(settings)
    p.store.connect()
    p.store.ensure_collection()
    return p


@pytest.fixture(scope="module")
def rag_results(pipeline):
    """Run all golden set questions through the real pipeline once."""
    results = []
    for item in GOLDEN_SET:
        answer = pipeline.ask(item["question"])
        retrieval_context = [src.chunk.text for src in answer.sources]
        results.append(
            {
                "question": item["question"],
                "expected_answer": item["expected_answer"],
                "actual_answer": answer.answer,
                "retrieval_context": retrieval_context,
            }
        )
    return results


@pytest.fixture(scope="module")
def test_cases(rag_results):
    """Build DeepEval LLMTestCases from real pipeline results."""
    cases = []
    for r in rag_results:
        cases.append(
            LLMTestCase(
                input=r["question"],
                actual_output=r["actual_answer"],
                expected_output=r["expected_answer"],
                retrieval_context=r["retrieval_context"],
            )
        )
    return cases


# ---------------------------------------------------------------------------
# Metric instances
# ---------------------------------------------------------------------------

EVAL_MODEL = "gpt-4o-mini"
# Thresholds — start low as baselines, raise as pipeline improves.
# Retrieval metrics depend heavily on what docs are in Milvus.
GEN_THRESHOLD = 0.5  # Faithfulness, answer relevancy
CTX_THRESHOLD = 0.3  # Contextual metrics (sensitive to doc coverage)
GEVAL_THRESHOLD = 0.2  # Custom GEval (correctness) — low baseline, expected answers are generic


@pytest.fixture(scope="module")
def faithfulness_metric():
    return FaithfulnessMetric(threshold=GEN_THRESHOLD, model=EVAL_MODEL, include_reason=True)


@pytest.fixture(scope="module")
def answer_relevancy_metric():
    return AnswerRelevancyMetric(threshold=GEN_THRESHOLD, model=EVAL_MODEL, include_reason=True)


@pytest.fixture(scope="module")
def contextual_relevancy_metric():
    return ContextualRelevancyMetric(threshold=CTX_THRESHOLD, model=EVAL_MODEL, include_reason=True)


@pytest.fixture(scope="module")
def contextual_precision_metric():
    return ContextualPrecisionMetric(threshold=CTX_THRESHOLD, model=EVAL_MODEL, include_reason=True)


@pytest.fixture(scope="module")
def contextual_recall_metric():
    return ContextualRecallMetric(threshold=CTX_THRESHOLD, model=EVAL_MODEL, include_reason=True)


@pytest.fixture(scope="module")
def correctness_metric():
    return GEval(
        name="Correctness",
        criteria="Determine if the 'actual output' is factually correct and aligns with the 'expected output'. Minor wording differences are acceptable.",
        evaluation_params=[LLMTestCaseParams.ACTUAL_OUTPUT, LLMTestCaseParams.EXPECTED_OUTPUT],
        model=EVAL_MODEL,
        threshold=GEVAL_THRESHOLD,
    )


# ---------------------------------------------------------------------------
# Individual metric tests
# ---------------------------------------------------------------------------


class TestFaithfulness:
    """Is the answer grounded in the retrieved context (no hallucination)?"""

    def test_faithfulness(self, test_cases, faithfulness_metric):
        for case in test_cases:
            faithfulness_metric.measure(case)
            print(
                f"\n[Faithfulness] Q: {case.input[:50]}... Score: {faithfulness_metric.score:.2f}"
            )
            if faithfulness_metric.reason:
                print(f"  Reason: {faithfulness_metric.reason[:200]}")
            assert faithfulness_metric.score >= GEN_THRESHOLD, (
                f"Faithfulness failed for: {case.input[:50]}... "
                f"Score: {faithfulness_metric.score:.2f}"
            )


class TestAnswerRelevancy:
    """Is the answer relevant to the question asked?"""

    def test_answer_relevancy(self, test_cases, answer_relevancy_metric):
        for case in test_cases:
            answer_relevancy_metric.measure(case)
            print(
                f"\n[Answer Relevancy] Q: {case.input[:50]}... Score: {answer_relevancy_metric.score:.2f}"
            )
            assert answer_relevancy_metric.score >= GEN_THRESHOLD


class TestContextualRelevancy:
    """Is the retrieved context relevant to the question?"""

    def test_contextual_relevancy(self, test_cases, contextual_relevancy_metric):
        scores = []
        for case in test_cases:
            if not case.retrieval_context:
                continue
            contextual_relevancy_metric.measure(case)
            scores.append(contextual_relevancy_metric.score)
            print(
                f"\n[Contextual Relevancy] Q: {case.input[:50]}... Score: {contextual_relevancy_metric.score:.2f}"
            )
        avg = sum(scores) / len(scores) if scores else 0
        print(f"\n[Contextual Relevancy] Average: {avg:.2f}")
        assert avg >= CTX_THRESHOLD, f"Average contextual relevancy {avg:.2f} < {CTX_THRESHOLD}"


class TestContextualPrecision:
    """Are the most relevant chunks ranked highest?"""

    def test_contextual_precision(self, test_cases, contextual_precision_metric):
        scores = []
        for case in test_cases:
            if not case.retrieval_context:
                continue
            contextual_precision_metric.measure(case)
            scores.append(contextual_precision_metric.score)
            print(
                f"\n[Contextual Precision] Q: {case.input[:50]}... Score: {contextual_precision_metric.score:.2f}"
            )
        avg = sum(scores) / len(scores) if scores else 0
        print(f"\n[Contextual Precision] Average: {avg:.2f}")
        assert avg >= CTX_THRESHOLD, f"Average contextual precision {avg:.2f} < {CTX_THRESHOLD}"


class TestContextualRecall:
    """Does the retrieved context cover the expected answer?"""

    def test_contextual_recall(self, test_cases, contextual_recall_metric):
        scores = []
        for case in test_cases:
            if not case.retrieval_context:
                continue
            contextual_recall_metric.measure(case)
            scores.append(contextual_recall_metric.score)
            print(
                f"\n[Contextual Recall] Q: {case.input[:50]}... Score: {contextual_recall_metric.score:.2f}"
            )
        avg = sum(scores) / len(scores) if scores else 0
        print(f"\n[Contextual Recall] Average: {avg:.2f}")
        assert avg >= CTX_THRESHOLD, f"Average contextual recall {avg:.2f} < {CTX_THRESHOLD}"


class TestGEvalCorrectness:
    """Custom GEval: Is the answer factually correct?"""

    def test_correctness(self, test_cases, correctness_metric):
        scores = []
        for case in test_cases:
            correctness_metric.measure(case)
            scores.append(correctness_metric.score)
            print(
                f"\n[GEval Correctness] Q: {case.input[:50]}... Score: {correctness_metric.score:.2f}"
            )
        avg = sum(scores) / len(scores) if scores else 0
        print(f"\n[GEval Correctness] Average: {avg:.2f}")
        assert avg >= GEVAL_THRESHOLD, f"Average GEval correctness {avg:.2f} < {GEVAL_THRESHOLD}"


# ---------------------------------------------------------------------------
# Combined evaluation — run all metrics at once
# ---------------------------------------------------------------------------


class TestCombinedEvaluation:
    """Run all RAG metrics together for a summary report."""

    def test_full_rag_evaluation(
        self,
        test_cases,
        faithfulness_metric,
        answer_relevancy_metric,
        contextual_relevancy_metric,
        contextual_precision_metric,
        contextual_recall_metric,
        correctness_metric,
    ):
        results = evaluate(
            test_cases=test_cases,
            metrics=[
                faithfulness_metric,
                answer_relevancy_metric,
                contextual_relevancy_metric,
                contextual_precision_metric,
                contextual_recall_metric,
                correctness_metric,
            ],
        )
        assert results is not None
