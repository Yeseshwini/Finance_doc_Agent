# Finance document agent

An AI agent that answers questions about financial PDFs with page citations, runs calculations with a tool, refuses to guess when the answer isn't in the document, and reports its own accuracy on a test set.

## How it works
Upload PDF → chunk per page → embed into Chroma → Gemini agent (search_document + calculator tools) → cited answer with confidence → evaluation on `eval_set.json`.

## Run it
```bash
pip install -r requirements.txt
export GEMINI_API_KEY=your_key
streamlit run app.py
```
You can also enter the key in the app's sidebar. Create a free-tier Gemini API key at [Google AI Studio](https://aistudio.google.com/apikey). The key is required; the app cannot create one for you.
The default model is `gemini-3.5-flash-lite`; set `GEMINI_MODEL` to override it.

Docker: `docker build -t finance-agent . && docker run -p 8501:8501 -e GEMINI_API_KEY=your_key finance-agent`

## Evaluate
1. Index a public annual report in the app.
2. Replace the questions in `eval_set.json` with 30 of your own (`expected` = text the answer must contain, or `"not_found": true`).
3. Run `python eval.py`. Results appear in the app sidebar.

## Results
Accuracy: _fill in_ · Avg. response: _fill in_ · Test document: _fill in_

## Notes
Use public or dummy documents only. Never upload real client data.
