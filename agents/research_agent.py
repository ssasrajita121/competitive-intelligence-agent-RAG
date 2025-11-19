"""
Research Agent - Handles data gathering and analysis with RAG
"""
from utils.api_helpers import APIHelpers, DataProcessor
from utils.prompts import Prompts
from utils.article_scraper import ArticleScraper
from utils.rag_engine import RAGEngine
from utils.vector_store import VectorStore
from config.config import Config
from datetime import datetime
from utils.cache_manager import CacheManager
import json


class ResearchAgent:
    """Agent responsible for researching topics with RAG enhancement"""
    
    def __init__(self):
        self.api_helper = APIHelpers()
        self.data_processor = DataProcessor()
        self.cache_manager = CacheManager(ttl_hours=Config.CACHE_TTL_HOURS)
        
        # RAG components
        self.scraper = ArticleScraper()
        self.rag_engine = RAGEngine()
        self.vector_store = VectorStore()
    
    def research_topic(self, topic, research_type="company"):
        """
        Main research function with RAG enhancement
        
        Args:
            topic: The topic to research
            research_type: Type of research
            
        Returns:
            Dictionary with research results
        """
        print(f"🔍 Researching: {topic}")
        
        # CHECK CACHE FIRST
        if Config.CACHE_ENABLED:
            cached_results = self.cache_manager.get(topic, research_type)
            if cached_results:
                print("⚡ Using cached data - instant results!")
                return cached_results
        
        # Cache miss - do fresh research with RAG
        print("🌐 Fetching fresh data with RAG enhancement...")
        
        # Step 1: Get news articles
        news_results = self._search_news(topic)
        
        # Step 2: Scrape full articles (RAG Enhancement!)
        full_articles = self._scrape_full_articles(news_results)
        
        # Step 3: Chunk and embed articles (RAG!)
        if full_articles:
            chunks, embeddings = self._process_articles_with_rag(full_articles)
        else:
            chunks, embeddings = [], None
        
        # Step 4: Generate summary with RAG context
        summary = self._generate_summary_with_rag(topic, news_results, chunks)
        
        # Step 5: Extract insights with RAG
        insights = self._extract_insights_with_rag(topic, chunks)
        
        # Compile results
        results = {
            "topic": topic,
            "research_type": research_type,
            "timestamp": datetime.now().isoformat(),
            "news_articles": news_results,
            "full_articles_count": len(full_articles),
            "chunks_created": len(chunks),
            "summary": summary,
            "insights": insights,
            "key_facts": self._extract_key_facts_with_rag(chunks),
            "sentiment": self._analyze_sentiment(summary),
            "cached": False
        }
        
        # CACHE THE RESULTS
        if Config.CACHE_ENABLED:
            self.cache_manager.set(topic, research_type, results)
        
        return results
    
    def _search_news(self, query):
        """Search for recent news articles"""
        try:
            articles = self.api_helper.search_news(query, days_back=Config.RESEARCH_DAYS_BACK)
            
            processed_articles = []
            for article in articles[:Config.MAX_SEARCH_RESULTS]:
                processed_articles.append({
                    "title": article.get("title", ""),
                    "description": article.get("description", ""),
                    "url": article.get("url", ""),
                    "source": article.get("source", {}).get("name", "Unknown"),
                    "published_at": self.data_processor.extract_date(
                        article.get("publishedAt", "")
                    )
                })
            
            return processed_articles
        except Exception as e:
            print(f"News search error: {e}")
            return []
    
    def _scrape_full_articles(self, news_results):
        """Scrape full content from article URLs (RAG Enhancement)"""
        print("📰 Scraping full articles...")
        
        # Get URLs from news results
        urls = [article['url'] for article in news_results if article.get('url')]
        
        # Scrape articles
        full_articles = self.scraper.scrape_multiple(urls, max_articles=5)
        
        print(f"✅ Successfully scraped {len(full_articles)} full articles")
        return full_articles
    
    def _process_articles_with_rag(self, articles):
        """Chunk and embed articles (RAG Processing)"""
        print("🔄 Processing articles with RAG...")
        
        # Chunk articles
        chunks = self.rag_engine.chunk_articles(articles)
        
        # Embed chunks
        chunks, embeddings = self.rag_engine.embed_chunks(chunks)
        
        # Store in vector database
        self.vector_store.add(chunks, embeddings)
        
        return chunks, embeddings
    
    def _retrieve_relevant_context(self, query, top_k=5):
        """Retrieve most relevant chunks for a query"""
        if self.vector_store.size() == 0:
            return []
        
        # Create query embedding
        query_embedding = self.rag_engine.create_query_embedding(query)
        
        # Search vector store
        relevant_chunks = self.vector_store.search(query_embedding, top_k=top_k)
        
        return relevant_chunks
    
    def _generate_summary_with_rag(self, topic, news_results, chunks):
        """Generate summary using RAG context"""
        
        # Retrieve relevant context
        relevant_chunks = self._retrieve_relevant_context(
            f"Summarize key information about {topic}",
            top_k=5
        )
        
        # Build context from RAG chunks
        rag_context = ""
        if relevant_chunks:
            rag_context = "\n\nDetailed Context from Articles:\n"
            for i, chunk in enumerate(relevant_chunks):
                rag_context += f"\n[Source {i+1}: {chunk['source']}]\n{chunk['text']}\n"
        
        # Combine with news snippets
        content = f"Topic: {topic}\n\n"
        content += "Recent News Headlines:\n"
        for article in news_results[:5]:
            content += f"- {article['title']}\n"
        
        content += rag_context
        
        # Generate summary
        prompt = Prompts.RESEARCH_SUMMARY.format(
            topic=topic,
            content=content[:4000]  # Limit context size
        )
        
        try:
            summary = self.api_helper.call_openai(prompt, max_tokens=800)
            return summary
        except Exception as e:
            print(f"Summary generation error: {e}")
            return content[:1000]
    
    def _extract_insights_with_rag(self, topic, chunks):
        """Extract insights using RAG"""
        
        # Retrieve relevant chunks
        relevant_chunks = self._retrieve_relevant_context(
            f"Key insights and implications about {topic}",
            top_k=5
        )
        
        if not relevant_chunks:
            return "Unable to extract insights"
        
        # Build context
        context = "\n\n".join([chunk['text'] for chunk in relevant_chunks])
        
        prompt = f"""Based on this detailed research about {topic}, 
        identify the 3 most important insights or takeaways.
        
        Research Content:
        {context[:3000]}
        
        Format as:
        1. [First insight with specific details]
        2. [Second insight with specific details]
        3. [Third insight with specific details]
        """
        
        try:
            insights = self.api_helper.call_openai(prompt, max_tokens=400)
            return insights
        except Exception as e:
            print(f"Insight extraction error: {e}")
            return "Unable to extract insights"
    
    def _extract_key_facts_with_rag(self, chunks):
        """Extract key facts using RAG"""
        
        if not chunks or len(chunks) == 0:
            return ""
        
        # Get diverse chunks
        sample_chunks = chunks[:10]  # First 10 chunks
        context = "\n".join([chunk['text'] for chunk in sample_chunks])
        
        prompt = f"""Extract 5 key facts from this content. Include specific numbers, dates, and names.
        
        Content:
        {context[:2000]}
        
        Format as numbered list:
        1. [Fact with specifics]
        2. [Fact with specifics]
        ...
        """
        
        try:
            facts = self.api_helper.call_openai(prompt, max_tokens=300)
            return facts
        except Exception as e:
            print(f"Fact extraction error: {e}")
            return ""
    
    def _analyze_sentiment(self, text):
        """Analyze sentiment"""
        prompt = f"""Analyze the overall sentiment of this text in one word:
        Positive, Negative, or Neutral.
        
        Text: {text[:500]}
        
        Answer with just one word:"""
        
        try:
            sentiment = self.api_helper.call_openai(
                prompt, 
                temperature=0.3,
                max_tokens=10
            ).strip()
            return sentiment
        except Exception as e:
            print(f"Sentiment analysis error: {e}")
            return "Neutral"
    
    def get_research_angles(self, topic, summary):
        """Suggest post angles with RAG enhancement"""
        
        # Retrieve relevant chunks for angle generation
        relevant_chunks = self._retrieve_relevant_context(
            f"Interesting angles and perspectives about {topic}",
            top_k=3
        )
        
        rag_context = ""
        if relevant_chunks:
            rag_context = "\n\nSpecific Details:\n"
            for chunk in relevant_chunks:
                rag_context += f"- {chunk['text'][:200]}...\n"
        
        prompt = f"""Based on this research about {topic}, suggest 5 specific 
        angles for LinkedIn posts. Include concrete details where possible.
        
        Research Summary:
        {summary[:1000]}
        {rag_context}
        
        Format as:
        1. [Specific angle with detail]
        2. [Specific angle with detail]
        3. [Specific angle with detail]
        4. [Specific angle with detail]
        5. [Specific angle with detail]
        """
        
        try:
            angles = self.api_helper.call_openai(prompt, max_tokens=400)
            return angles
        except Exception as e:
            print(f"Angle generation error: {e}")
            return "1. Main news update\n2. Industry impact\n3. Personal take"


def create_research_agent():
    """Factory function to create a research agent"""
    return ResearchAgent()