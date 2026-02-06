import json
import os

INPUT_JSON = "output/parsed_raw.json"
OUTPUT_DIR = "output"

os.makedirs(OUTPUT_DIR, exist_ok=True)

with open(INPUT_JSON, "r", encoding="utf-8") as f:
    data = json.load(f)

processed_chunks = []
markdown_blocks = []

for idx, chunk in enumerate(data.get("chunks", [])):
    if chunk.get("type") not in ["text", "table"]:
        continue

    markdown = chunk.get("markdown", "").strip()
    if not markdown:
        continue

    entry = {
        "id": idx,
        "type": chunk["type"],
        "page": chunk.get("grounding", {}).get("page", 0) + 1,
        "content": markdown
    }

    processed_chunks.append(entry)
    markdown_blocks.append(markdown)

# Save LLM-ready JSON
with open(os.path.join(OUTPUT_DIR, "llm_ready.json"), "w", encoding="utf-8") as f:
    json.dump(processed_chunks, f, indent=2, ensure_ascii=False)

# Save Markdown
with open(os.path.join(OUTPUT_DIR, "output.md"), "w", encoding="utf-8") as f:
    f.write("\n\n".join(markdown_blocks))

print("Processing complete")
print("llm_ready.json generated")
print("output.md generated")
