import os
import asyncio
from dotenv import load_dotenv
from pinecone import Pinecone
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_core.prompts import PromptTemplate
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI

load_dotenv()

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "rbac-diagnosis-index")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY

pc=Pinecone(api_key=PINECONE_API_KEY)
index=pc.Index(PINECONE_INDEX_NAME)

embed_model=GoogleGenerativeAIEmbeddings(model="models/embedding-001")
# llm=ChatGroq(temperature=0,model_name="mixtral-8x7b-32768",groq_api_key=GROQ_API_KEY)
llm=ChatOpenAI(temperature=0, model_name="gpt-4o", openai_api_key=OPENAI_API_KEY)


prompt=PromptTemplate.from_template(
    """
You are a medical assistant. Using only the provided context (portions of the user's report), produce:
1) A concise probable diagnosis (1-2 lines)
2) Key findings from the report (bullet points)
3) Recommended next steps (tests/treatments) — label clearly as suggestions, not medical advice.

Context:
{context}

User question:
{question}
""")

rag_chain=prompt | llm


async def diagnosis_report(user:str,doc_id:str,question:str):
    try:
        # 1. Embed question
        print("Step 1: Embedding the question...")
        embedding = await asyncio.to_thread(embed_model.embed_query, question)
        print("Step 1: Embedding successful.")

        # 2. Query Pinecone
        print("Step 2: Querying Pinecone...")
        results = await asyncio.to_thread(index.query, vector=embedding, top_k=5, include_metadata=True)
        print("Step 2: Pinecone query successful.")

    except Exception as e:
        print(f"ERROR during embedding or Pinecone query: {e}")
        from fastapi import HTTPException
        raise HTTPException(status_code=500, detail=f"Failed at embedding/vector search stage: {e}")

    contexts=[]
    sources_set=set()
    for match in results.get("matches",[]):
        md=match.get("metadata",{})
        if md.get("doc_id") == doc_id:
            text_snippet=md.get("text") or ""
            contexts.append(text_snippet)
            sources_set.add(md.get("source"))

    if not contexts:
        return {"diagnosis":None,"explanation":"No report content indexed for this doc_id"}
    
    context_text = "\n\n".join(contexts[:5])

    try:
        # 3. Final call to the RAG chain (LLM)
        print("Step 3: Invoking the RAG chain with Groq LLM...")
        final = await asyncio.to_thread(rag_chain.invoke, {"context": context_text, "question": question})
        print("Step 3: RAG chain invocation successful.")

    except Exception as e:
        print(f"ERROR during RAG chain invocation: {e}")
        from fastapi import HTTPException
        raise HTTPException(status_code=500, detail=f"Failed at LLM generation stage: {e}")

    return {"diagnosis": final.content, "sources": list(sources_set)}