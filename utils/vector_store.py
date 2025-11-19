"""
Vector Store - FAISS-based vector similarity search
"""
import faiss
import numpy as np
from typing import List, Dict, Tuple
import pickle
import os


class VectorStore:
    """Simple FAISS vector store for semantic search"""
    
    def __init__(self, dimension: int = 1536):
        """
        Initialize vector store
        
        Args:
            dimension: Embedding dimension (1536 for text-embedding-3-small)
        """
        self.dimension = dimension
        self.index = faiss.IndexFlatL2(dimension)
        self.chunks = []
        self.metadata = []
    
    def add(self, chunks: List[Dict], embeddings: np.ndarray):
        """
        Add chunks and their embeddings to the store
        
        Args:
            chunks: List of chunk dictionaries
            embeddings: Numpy array of embeddings
        """
        # Ensure embeddings are float32
        embeddings = embeddings.astype('float32')
        
        # Add to FAISS index
        self.index.add(embeddings)
        
        # Store chunks and metadata
        self.chunks.extend(chunks)
        
        print(f"✅ Added {len(chunks)} chunks to vector store (total: {len(self.chunks)})")
    
    def search(self, query_embedding: np.ndarray, top_k: int = 5) -> List[Dict]:
        """
        Search for most similar chunks
        
        Args:
            query_embedding: Query embedding vector
            top_k: Number of results to return
            
        Returns:
            List of most similar chunks with scores
        """
        if len(self.chunks) == 0:
            return []
        
        # Ensure query is float32 and 2D
        query_embedding = query_embedding.astype('float32').reshape(1, -1)
        
        # Search
        distances, indices = self.index.search(query_embedding, min(top_k, len(self.chunks)))
        
        # Prepare results
        results = []
        for i, (distance, idx) in enumerate(zip(distances[0], indices[0])):
            if idx < len(self.chunks):
                chunk = self.chunks[idx].copy()
                chunk['similarity_score'] = float(1 / (1 + distance))  # Convert distance to similarity
                chunk['rank'] = i + 1
                results.append(chunk)
        
        return results
    
    def get_all_chunks(self) -> List[Dict]:
        """Get all stored chunks"""
        return self.chunks
    
    def clear(self):
        """Clear the vector store"""
        self.index.reset()
        self.chunks = []
        self.metadata = []
        print("🗑️ Vector store cleared")
    
    def size(self) -> int:
        """Get number of chunks in store"""
        return len(self.chunks)


# Helper function
def create_vector_store(dimension: int = 1536):
    """Factory function to create vector store"""
    return VectorStore(dimension)