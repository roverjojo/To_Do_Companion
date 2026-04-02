from .embedder import get_embedding
from api.models import LogEmbedding
from pgvector.django import CosineDistance

def retrieve_relevant_patterns(user_id: str, query_text: str, top_k: int = 5) -> str:
    query_embedding = get_embedding(query_text)
    
    # Use CosineDistance for measuring nearest neighbors.
    # pgvector order_by: lower distance = higher similarity.
    results = LogEmbedding.objects.filter(user_id=user_id).annotate(
        distance=CosineDistance('embedding', query_embedding)
    ).order_by('distance')[:top_k]
    
    if not results:
        return ""
        
    context_lines = []
    for r in results:
        context_lines.append(f"- {r.content}")
        
    return "\n".join(context_lines)
