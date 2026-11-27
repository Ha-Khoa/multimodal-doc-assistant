# Sample Documents

This directory is intended to contain PDF documents used to test the Multimodal Document Assistant.

Sample PDFs are excluded from version control to keep the repository lightweight and avoid redistributing documents that may be copyrighted.

To test the application:

1. Add your own PDF document to this directory, or upload a PDF through the Streamlit interface.
2. Process the document to extract text, describe visual content, generate embeddings, and store the resulting chunks.
3. Start a conversation and ask questions about the document.

The evaluation dataset in `eval/questions.json` contains sample questions used to assess the document retrieval and answer-generation pipeline.