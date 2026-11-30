from app.llm import analyze_source
import json

result = analyze_source(
    title="vLLM Documentation",
    url="https://example.com/vllm",
    snippet="An overview of vLLM inference engine."
)

print("Raw LLM response:")
print(result)

# Verify that the response is valid JSON
data = json.loads(result)

print("\nParsed result:")
print("Summary:", data["summary"])
print("Key Findings:", data["key_findings"])
print("Limitations:", data["limitations"])