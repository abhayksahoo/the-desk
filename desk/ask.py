"""Answers a question about stored briefs via retrieval-augmented generation:
embed the question, pull the 5 closest briefs from Supabase (desk.supabase_client's
pgvector search), hand those to Gemini as context, and return its answer plus which
briefs it was given -- so a caller can sanity-check what the answer is grounded in.
"""

from . import embeddings, gemini_client, supabase_client

MATCH_COUNT = 5

PROMPT_TEMPLATE = """You are a financial markets analyst. Answer the question using ONLY \
the context below -- do not use any outside knowledge. If the context doesn't contain \
enough information to answer, say so plainly instead of guessing.

Context (most relevant headlines first):
{context}

Question: {question}

Answer in a few plain sentences.
"""


def _build_context(sources):
    blocks = []
    for i, source in enumerate(sources):
        blocks.append(
            f"{i + 1}. [{source['Asset Class']}] {source['Headline']}\n"
            f"   {source['Market Relevance']}"
        )
    return "\n".join(blocks)


def answer_question(question):
    query_embedding = embeddings.embed_query(question)
    sources = supabase_client.search_similar(query_embedding, limit=MATCH_COUNT)

    prompt = PROMPT_TEMPLATE.format(context=_build_context(sources), question=question)
    answer, _ = gemini_client.call_generate_content(prompt)

    return {"answer": answer.strip(), "sources": sources}
