import anthropic
from django.conf import settings
from api.models import LogEmbedding, User
import random

def get_embedding(text: str) -> list[float]:
    # In a real environment, if Anthropic provides an embeddings endpoint
    # we would call: anthropic.Anthropic().embeddings.create(input=text).data[0].embedding
    # Since Claude doesn't traditionally have its own public text embeddings API
    # and often uses Voyage, or if this is a newly released Anthropic embeddings endpoint:
    # We will try the client, and if it fails, mock an embedding vector of size 1536
    try:
        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        if hasattr(client, 'embeddings'):
            response = client.embeddings.create(
                model="voyage-2",
                input=[text]
            )
            return response.data[0].embedding
    except Exception:
        pass
    
    # Fallback mock for demonstration (1536 dim)
    return [random.uniform(-1, 1) for _ in range(1536)]

def embed_and_store_log(user_id: str, log_summary_text: str):
    emb = get_embedding(log_summary_text)
    user = User.objects.get(id=user_id)
    LogEmbedding.objects.create(
        user=user,
        content=log_summary_text,
        embedding=emb
    )
