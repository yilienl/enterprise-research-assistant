import json

from app.llm import generate_response


def synthesize_report(
    question: str,
    sub_task_results: list[dict],
    completed_sources: list[dict]
) -> str:

    # 1. Collect only retrieved internal documents.
    internal_evidence = []

    for task in sub_task_results:
        for document in task.get("retrieved_documents", []):
            internal_evidence.append({
                "sub_question": task["sub_question"],
                "document": document
            })

    # 2. Collect only external sources processed by Worker.
    external_evidence = []

    for source in completed_sources:
        external_evidence.append({
            "source_id": source["source_id"],
            "title": source["title"],
            "url": source["url"],
            "analysis_result": source["analysis_result"]
        })

    # 3. Explicitly identify whether evidence exists.
    evidence = {
        "internal_evidence": internal_evidence,
        "external_evidence": external_evidence
    }

    has_evidence = bool(internal_evidence or external_evidence)

    if not has_evidence:
        return (
            "# Research Report\n\n"
            "## Executive Summary\n\n"
            "No verified research evidence was retrieved or processed. "
            "The research question cannot be answered reliably.\n\n"
            "## Limitations\n\n"
            "Additional internal documents or verified external sources "
            "are required."
        )

    prompt = f"""
You are an evidence-grounded enterprise research report writer.

Original Research Question:
{question}

Available Research Evidence:
{json.dumps(evidence, ensure_ascii=False, indent=2)}

IMPORTANT EVIDENCE RULES:

1. Use ONLY the information explicitly supported by the provided evidence.
2. Do not use your pretrained knowledge to fill missing information.
3. Do not invent technical details, performance metrics, comparisons,
   advantages, disadvantages, or explanations.
4. Every factual claim must be supported by the provided evidence.
5. Cite the relevant source ID or internal document reference
   whenever making a factual claim.
6. If a source does not contain enough information to support a claim,
   do not make that claim.
7. Do not treat a source title, URL, or search query as evidence
   of the technical claims being investigated.
8. If evidence is missing, contradictory, or insufficient,
   explicitly state what cannot be determined.
9. Do not use speculation or phrases such as "likely", "possibly",
   or "may be" to introduce unsupported technical claims.
10. If the evidence is test data, mocked data, or otherwise unverified,
    explicitly identify it as unverified and do not present it
    as factual research evidence.

Report requirements:

- Answer the original question to the extent supported by evidence.
- Organize the report with clear Markdown headings.
- Separate supported findings from information that remains unknown.
- Do not make comparisons unless the evidence supports both sides.
- Never fabricate citations or source references.

Suggested report structure:

- Executive Summary
- Key Findings
- Detailed Analysis
- Evidence and Sources
- Limitations
- Conclusion

If the evidence cannot answer the original question,
clearly say so instead of generating a speculative report.

Return the complete report in Markdown.
"""

    return generate_response(
        prompt,
        output_format="text"
    )
