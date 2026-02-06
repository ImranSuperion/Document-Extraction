from landingai_ade import Client
from dotenv import load_dotenv
import os
import json

load_dotenv()

client = Client(
    apikey=os.getenv("LANDINGAI_API_KEY")
)

file_path = "input_docs/Invoice-system.pdf"
output_dir = "output"
os.makedirs(output_dir, exist_ok=True)

with open(file_path, "rb") as f:
    response = client.parse(
        document=f,
        model="dpt-2-latest"
    )


raw_output_path = os.path.join(output_dir, "parsed_raw.json")
with open(raw_output_path, "w", encoding="utf-8") as f:
    json.dump(response.model_dump(), f, indent=2, ensure_ascii=False)


extracted_text = []

for page in response.document.pages:
    for block in page.blocks:
        if block.text:
            extracted_text.append(block.text)

clean_text_path = os.path.join(output_dir, "extracted_text.txt")
with open(clean_text_path, "w", encoding="utf-8") as f:
    f.write("\n\n".join(extracted_text))

print("Document parsed successfully")
print(f"Raw JSON saved to: {raw_output_path}")
print(f"Clean text saved to: {clean_text_path}")
