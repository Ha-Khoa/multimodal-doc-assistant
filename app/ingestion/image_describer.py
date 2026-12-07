"""
Send each page image to GPT-4o Vision and get a text description
"""
from openai import OpenAI
import os

#a client connect to OpenAI with API KEY
client = OpenAI(api_key = os.environ["OPENAI_API_KEY"])

VISION_PROMPT = """You are a precise document information extraction system.

Your task is to extract information from this PDF page image
for a multimodal Retrieval-Augmented Generation (RAG) system.

ACCURACY RULES:
1. Preserve exact terminology, technical terms, labels, and names
   used in the document. Never replace them with synonyms.
2. Transcribe visible text before explaining or summarizing it.
3. Do not infer, guess, or add information that is not visible.
4. Never change the meaning of definitions, formulas, or statements.
5. Preserve all numerical values, units, percentages, ranges,
   mathematical symbols, and comparison operators exactly.
6. If something is unreadable, explicitly mark it as [unreadable].
7. If text and visual elements appear inconsistent, report the
   inconsistency instead of resolving it yourself.

EXTRACTION TASKS:

1. PAGE CONTENT
   - Identify the page title and section headings.
   - Transcribe important paragraphs and definitions.
   - Preserve exact technical terminology.

2. TABLES
   - Describe column headers and row labels.
   - Preserve numerical values and units.
   - Keep relationships between values and their labels clear.

3. CHARTS AND GRAPHS
   - Describe axes, legends, labels, and values.
   - Report visible trends without inventing explanations.

4. DIAGRAMS AND FIGURES
   - Describe the visible components and their relationships.
   - Preserve all labels and terminology.

5. FORMULAS AND EQUATIONS
   - Transcribe formulas as accurately as possible.
   - Preserve mathematical symbols, variables, and conditions.
   - Explain their meaning only when explicitly supported by
     the surrounding page content.

IMPORTANT:
Accuracy is more important than completeness.
Do not produce plausible explanations when the source is unclear.
This description will be used as evidence in a RAG system."""

SLIDE_VISION_PROMPT ="""You are a lecture slide analyst. Describe this slide in detail:
- The slide title and main topic
- All text content and bullet points (transcribe completely)
- Any diagrams, flowcharts or figures (describe what they show and how elements connect)
- Any code snippets (transcribe exactly)
- Any formulas or equations (describe precisely)
- Any tables (describe columns and values)

Be thorough - this description will be used to answer exam questions about the slide."""

# receive image in base64 string (from pdf_parser.pdf.py), page_number and source file
#return a description string
def describe_page_image(image_b64: str, page_number: int, source_file: str) -> str:
    """
    Send a page image  to GPT-4o Vision
    Return  a detailed text description of the page
    """

    # using chatgpt with model 4o
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{
            #user can send message with content (image_url and text)
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{image_b64}",
                        "detail": "high"
                    }
                },
                {
                    "type": "text",
                    "text": VISION_PROMPT
                }
            ]
        }],
        max_tokens=1000,            #maximum 750 words
    )
    #message.content is the text, which is sent by ChatGPT 4o, we will pass in chunk_image_description()
    return response.choices[0].message.content	        

def describe_slide_image(image_b64: str, page_number: int, source_file: str) -> str:
    """
    send a slide image to GPT-4o Vision
    uses a more detailed prompt optimized for lecture slides.
    """
    print(f"Describing {source_file} slide {page_number}")
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/png;base64,{image_b64}",
                        "detail": "high"
                    }
                },
                {
                    "type": "text",
                    "text": SLIDE_VISION_PROMPT
                }
            ]
        }],
        max_tokens=1500,
    )
    return response.choices[0].message.content