# Intellico user guide

## Start and upload

1. Start MongoDB and the Flask backend, then run the Next.js frontend. Open `http://localhost:2600`. [Setup](README.md)
2. Choose **New Upload**, then drop a dental research PDF or choose it from disk. Use a paper with selectable text and permission to process it. If text cannot be selected, run OCR on a copy first.
3. Wait for indexing and metadata extraction. Processing time depends on the PDF, storage, model and hardware. The sidebar retains a browser-local list. Select a paper to reopen its workspace or select **New Upload** for a separate paper.

## Summary and sections

Open **Summary**. A new result shows progress as the server gathers section summaries and key findings. The **Short** and **Medium** views display the first sentences of the **Detailed** summary. **Copy** copies the detailed text. Scroll below the overview to see any extracted section summaries, typically abstract, introduction, methodology, results, discussion and conclusion. Which sections appear depends on the headings detected in the file.

## Questions and keywords

Open **Q&A**, enter a question about the selected paper, and send it. Ask about study design, population, dental outcomes or stated limitations. The displayed chunk count indicates how many retrieved portions informed the model. It does not identify citations. If a question is refused, include the dental topic and connect the question to the selected paper.

Open **Keywords** to view and search terms extracted during metadata processing. Terms can be absent if the model could not recover them. Check relationships in **Flowchart**.

## Flowchart

Open **Flowchart** and wait for extraction and rendering. The nodes are model-extracted terms and edges are inferred relationships. Use **Download SVG** to save the diagram. Review the terms and edge labels against the original paper. The default renderer sends generated terms and relationship labels to Mermaid Ink. Use only documents permitted for that processing.

## Interpreting results and recovering from errors

- Compare figures, conclusions and units against the PDF before using a generated answer.
- If a scanned, encrypted or malformed file fails, try a permission-cleared PDF with selectable text and recognizable headings.
- When the document is rejected for topic, use a file whose opening text clearly identifies its dental or oral-health subject.
- If processing fails, confirm backend health, MongoDB and model access. Reopen the relevant paper after a transient outage. A failed upload may need to be uploaded again.
- If the sidebar is empty after switching browsers or clearing site data, re-upload the original PDF. Browser history and server persistence have different lifecycles.

[Common issues](TROUBLESHOOTING.md)
