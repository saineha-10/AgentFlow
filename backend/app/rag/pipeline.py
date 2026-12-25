"""RAG with LangChain splitters, Ollama embeddings, MongoDB persistence and cosine search."""
import math
from io import BytesIO
from pypdf import PdfReader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from app.database.store import new_id, now

def extract(filename, data):
    if filename.lower().endswith(".pdf"):
        if not data.startswith(b"%PDF"): raise ValueError("Invalid PDF")
        reader=PdfReader(BytesIO(data))
        if reader.is_encrypted: raise ValueError("Encrypted PDFs are not supported")
        if len(reader.pages)>80: raise ValueError("Maximum 80 PDF pages")
        pages=[(i+1, p.extract_text() or "") for i,p in enumerate(reader.pages)]
    elif filename.lower().endswith(".txt"):
        pages=[(1,data.decode("utf-8"))]
    else: raise ValueError("Upload a PDF or UTF-8 text file")
    if not any(t.strip() for _,t in pages): raise ValueError("No readable text; scanned PDFs require OCR outside AgentFlow")
    if sum(len(t) for _,t in pages)>180_000: raise ValueError("Document exceeds text limit")
    return pages

def index_document(store, model, owner, filename, data, embedding_model):
    pages=extract(filename,data)
    splitter=RecursiveCharacterTextSplitter(chunk_size=900, chunk_overlap=120)
    chunks=[{"page":page,"text":chunk} for page,text in pages for chunk in splitter.split_text(text) if chunk.strip()]
    if len(chunks)>260: raise ValueError("Maximum 260 chunks per document")
    vectors=model.embed([c["text"] for c in chunks])
    if len(vectors)!=len(chunks) or not vectors or not vectors[0]: raise RuntimeError("Embedding count mismatch or empty vectors")
    for chunk,vector in zip(chunks,vectors): chunk["embedding"]=vector
    record={"_id":new_id(),"owner_id":owner,"filename":filename,"size":len(data),"pages":len(pages),
            "chunk_count":len(chunks),"chunks":chunks,"embedding_model":embedding_model,"created_at":now(),"status":"ready"}
    store.insert("documents",record)
    return document_public(record)

def document_public(doc):
    return {k:v for k,v in doc.items() if k not in ("chunks","owner_id")}

def cosine(a,b):
    if len(a)!=len(b): return 0.0
    na=math.sqrt(sum(x*x for x in a)); nb=math.sqrt(sum(x*x for x in b))
    return sum(x*y for x,y in zip(a,b))/(na*nb) if na and nb else 0.0

def retrieve(store, model, owner, ids, query, embedding_model, k=6):
    if not ids: return []
    q=model.embed_query(query)
    rows=[]
    for id in ids:
        doc=store.get("documents",{"_id":id,"owner_id":owner})
        if not doc: continue
        if doc["embedding_model"]!=embedding_model: raise RuntimeError("Embedding configuration changed; remove and re-upload the document")
        for c in doc["chunks"]:
            score=cosine(q,c["embedding"])
            rows.append({"document_id":id,"source":doc["filename"],"page":c["page"],"text":c["text"],"score":round(score,3)})
    return sorted(rows,key=lambda c:c["score"],reverse=True)[:k]
