
from mistralai.client import MistralClient
from stealth_ai.settings import MISTRAL_API_KEY, DOCKER
from qdrant_client import QdrantClient

class QAChatbot:

    def __init__(self):
        self.client = MistralClient(api_key=MISTRAL_API_KEY)
        

    def get_text_embedding(self, input):
        embeddings_batch_response = self.client.embeddings(
              model="mistral-embed",
              input=input
          )
        return embeddings_batch_response.data[0].embedding

    def query_index(self, question,collection_name):
        question_embeddings = self.get_text_embedding(question)
        url = "http://qdrant:6333" if DOCKER else "http://localhost:6333"
        client = QdrantClient(url=url)
        
        query_response = client.search(collection_name=collection_name,query_vector=question_embeddings,limit=2)

        # retrieved_chunks = [i.payload['text'] for i in query_response]
        retrieved_chunks = ' '.join(i.payload['text'] for i in query_response)
        return retrieved_chunks

