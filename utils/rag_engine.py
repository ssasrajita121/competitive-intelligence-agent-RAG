"""
RAG Engine - Handles chunking, embedding, and retrieval
"""
from openai import OpenAI
from config.config import Config
import tiktoken
from typing import List, Dict
import numpy as np
import os


class RAGEngine:
    """Retrieval-Augmented Generation engine"""
    
    def __init__(self):
        # Remove proxy vars
        for proxy_var in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy']:
            os.environ.pop(proxy_var, None)
        
        # Initialize OpenAI client
        import httpx
        self.client = OpenAI(
            api_key=Config.OPENAI_API_KEY,
            http_client=httpx.Client(proxy=None)
        )
        
        # Tokenizer for counting tokens
        self.encoding = tiktoken.encoding_for_model("gpt-3.5-turbo")
        
        # Chunk settings
        self.chunk_size = 500  # words per chunk
        self.chunk_overlap = 50  # overlap between chunks
    
    def chunk_text(self, text: str) -> List[str]:
        """
        Split text into overlapping chunks
        
        Args:
            text: Text to chunk
            
        Returns:
            List of text chunks
        """
        words = text.split()
        chunks = []
        
        for i in range(0, len(words), self.chunk_size - self.chunk_overlap):
            chunk = ' '.join(words[i:i + self.chunk_size])
            if chunk:
                chunks.append(chunk)
        
        return chunks
    
    def chunk_articles(self, articles: List[Dict]) -> List[Dict]:
        """
        Chunk multiple articles
        
        Args:
            articles: List of article dictionaries
            
        Returns:
            List of chunk dictionaries with metadata
        """
        all_chunks = []
        
        for article in articles:
            chunks = self.chunk_text(article['content'])
            
            for i, chunk in enumerate(chunks):
                all_chunks.append({
                    'text': chunk,
                    'source': article['title'],
                    'url': article['url'],
                    'chunk_id': i,
                    'total_chunks': len(chunks)
                })
        
        print(f"📝 Created {len(all_chunks)} chunks from {len(articles)} articles")
        return all_chunks
    
    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """
        Generate embeddings for texts using OpenAI
        
        Args:
            texts: List of texts to embed
            
        Returns:
            Numpy array of embeddings
        """
        print(f"🔄 Generating embeddings for {len(texts)} chunks...")
        
        try:
            # OpenAI embeddings API
            response = self.client.embeddings.create(
                model="text-embedding-3-small",
                input=texts
            )
            
            embeddings = [item.embedding for item in response.data]
            embeddings_array = np.array(embeddings)
            
            print(f"✅ Generated {embeddings_array.shape[0]} embeddings of dimension {embeddings_array.shape[1]}")
            return embeddings_array
            
        except Exception as e:
            print(f"❌ Embedding error: {e}")
            raise
    
    def embed_chunks(self, chunks: List[Dict]) -> tuple:
        """
        Embed all chunks
        
        Args:
            chunks: List of chunk dictionaries
            
        Returns:
            Tuple of (chunks, embeddings)
        """
        # Extract text from chunks
        texts = [chunk['text'] for chunk in chunks]
        
        # Generate embeddings
        embeddings = self.embed_texts(texts)
        
        return chunks, embeddings
    
    def create_query_embedding(self, query: str) -> np.ndarray:
        """
        Create embedding for a search query
        
        Args:
            query: Search query
            
        Returns:
            Query embedding
        """
        embeddings = self.embed_texts([query])
        return embeddings[0]


# Helper functions
def create_rag_engine():
    """Factory function to create RAG engine"""
    return RAGEngine()