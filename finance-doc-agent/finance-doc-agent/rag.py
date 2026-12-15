import ast, operator, os, re, time
import chromadb
from google import genai
from google.genai import types
from pypdf import PdfReader

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
col = chromadb.PersistentClient(path="./store").get_or_create_collection(
    "docs", metadata={"hnsw:space": "cosine"})

SYSTEM = """You are a financial document analyst. Always use search_document to find evidence,
including for short or broad questions. If the first search is not useful, search with alternate terms.
Do not treat an incidental keyword mention as an answer; use passages that substantively answer the question.
Use calculator for any arithmetic. Answer ONLY from retrieved passages.
Cite every fact as [p.N]. If the documents do not contain the answer, reply exactly
NOT_FOUND and nothing else. Format answers with bold topic headings or labels, but keep
explanatory sentences in normal weight. End every answer with: CONFIDENCE: high|medium|low"""

SEARCH_EXPANSIONS = (
    (re.compile(r"\bskills?\b", re.I),
     "skills abilities strengths competencies expertise technical tools technologies programming languages frameworks databases"),
    (re.compile(r"\beducation\b", re.I),
     "education academic background academic qualifications degrees college university bachelor masters diploma certificate graduation"),
)
SEARCH_STOPWORDS = {
    "about", "are", "can", "could", "does", "give", "have", "help", "how",
    "is", "me", "of", "please", "show", "tell", "the", "this", "what",
    "which", "who", "would",
}

TOOLS = [{
    "function_declarations": [
        {
            "name": "search_document",
            "description": "Search the uploaded documents.",
            "parameters": {
                "type": "OBJECT",
                "properties": {"query": {"type": "STRING"}},
                "required": ["query"],
            },
        },
        {
            "name": "calculator",
            "description": "Evaluate a math expression, e.g. (470-412)/412*100.",
            "parameters": {
                "type": "OBJECT",
                "properties": {"expression": {"type": "STRING"}},
                "required": ["expression"],
            },
        },
    ],
}]

def ingest(file, name):
    reader = PdfReader(file)
    ids, docs, metas = [], [], []
    for p, page in enumerate(reader.pages, 1):
        text = (page.extract_text() or "").strip()
        for i in range(0, len(text), 700):
            ids.append(f"{name}-{p}-{i}")
            docs.append(text[i:i + 800])
            metas.append({"doc": name, "page": p})
    if docs:
        col.upsert(ids=ids, documents=docs, metadatas=metas)
    return len(reader.pages)

def search(query, k=8):
    count = col.count()
    if not count:
        return "No results."

    queries = [query]
    keywords = {
        word.lower()
        for word in re.findall(r"\b[\w'-]+\b", query)
        if len(word) > 2 and word.lower() not in SEARCH_STOPWORDS
    }
    for pattern, expansion in SEARCH_EXPANSIONS:
        if pattern.search(query):
            queries.append(expansion)
            keywords.update(
                word.lower()
                for word in re.findall(r"\b[\w'-]+\b", expansion)
                if len(word) > 2 and word.lower() not in SEARCH_STOPWORDS
            )

    result_count = min(max(k * 2, 10), count)
    vector_results = col.query(
        query_texts=queries,
        n_results=result_count,
        include=["documents", "metadatas", "distances"],
    )
    candidates = {}
    for query_ids, docs, metas, distances in zip(
        vector_results["ids"],
        vector_results["documents"],
        vector_results["metadatas"],
        vector_results["distances"],
    ):
        for doc_id, text, meta, distance in zip(query_ids, docs, metas, distances):
            current = candidates.get(doc_id)
            if current is None or distance < current[0]:
                candidates[doc_id] = (distance, text, meta)

    if keywords:
        case_variants = {
            variant
            for word in keywords
            for variant in (word, word.capitalize(), word.upper())
        }
        lexical_only_score = max(
            (distance for distance, _, _ in candidates.values()),
            default=0,
        ) + 0.15
        exact_results = col.get(
            where_document={"$or": [{"$contains": word} for word in case_variants]},
            include=["documents", "metadatas"],
        )
        for doc_id, text, meta in zip(
            exact_results["ids"], exact_results["documents"], exact_results["metadatas"]
        ):
            matched_terms = sum(
                bool(re.search(rf"\b{re.escape(word)}\b", text, re.I))
                for word in keywords
            )
            if matched_terms:
                current = candidates.get(doc_id)
                base_score = current[0] if current else lexical_only_score
                score = base_score - min(0.3, 0.1 * matched_terms)
                if current is None or score < current[0]:
                    candidates[doc_id] = (score, text, meta)

    ranked = sorted(candidates.values(), key=lambda item: item[0])[:k]
    return "\n\n".join(
        f"[p.{meta['page']}] ({meta['doc']}) {text}" for _, text, meta in ranked
    ) or "No results."

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg}

def _eval(n):
    if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)): return n.value
    if isinstance(n, ast.BinOp): return OPS[type(n.op)](_eval(n.left), _eval(n.right))
    if isinstance(n, ast.UnaryOp): return OPS[type(n.op)](_eval(n.operand))
    raise ValueError("unsupported expression")

def run_tool(name, args):
    try:
        if name == "search_document": return search(args["query"])
        if name == "calculator":
            return str(round(_eval(ast.parse(args["expression"], mode="eval").body), 4))
    except Exception as e:
        return f"Tool error: {e}"
    return "Unknown tool."

def ask(question, api_key=None):
    api_key = api_key or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("Set GEMINI_API_KEY or enter a Gemini API key in the app.")

    client = genai.Client(api_key=api_key)
    t0, trace = time.time(), []
    contents = [types.Content(role="user", parts=[types.Part.from_text(text=question)])]
    for turn in range(6):
        tool_config = None
        if turn == 0:
            tool_config = types.ToolConfig(function_calling_config=types.FunctionCallingConfig(
                mode="ANY", allowed_function_names=["search_document"]))
        response = client.models.generate_content(
            model=MODEL,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM,
                tools=TOOLS,
                tool_config=tool_config,
            ),
        )
        function_calls = response.function_calls or []
        if not function_calls:
            break
        contents.append(response.candidates[0].content)
        results = []
        for call in function_calls:
            out = run_tool(call.name, call.args)
            trace.append({"tool": call.name, "input": call.args, "output": out[:300]})
            results.append(types.Part.from_function_response(
                name=call.name, response={"result": out}))
        contents.append(types.Content(role="user", parts=results))
    text = (response.text or "").strip()
    conf = re.search(r"CONFIDENCE:\s*(high|medium|low)", text, re.I)
    return {
        "answer": re.sub(r"CONFIDENCE:.*", "", text, flags=re.I).strip(),
        "pages": sorted({int(x) for x in re.findall(r"p\.(\d+)", text)}),
        "confidence": conf.group(1).lower() if conf else "low",
        "not_found": "NOT_FOUND" in text,
        "trace": trace,
        "seconds": round(time.time() - t0, 1),
    }
