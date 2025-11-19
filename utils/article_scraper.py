"""
Article Scraper - Fetches full article content from URLs
"""
import requests
from bs4 import BeautifulSoup
from typing import Optional
import time


class ArticleScraper:
    """Scrapes full article content from news URLs"""
    
    def __init__(self, timeout=10):
        self.timeout = timeout
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
    
    def scrape_article(self, url: str) -> Optional[dict]:
        """
        Scrape full article content from URL
        
        Args:
            url: Article URL
            
        Returns:
            Dictionary with title, content, and metadata
        """
        try:
            response = requests.get(url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extract title
            title = self._extract_title(soup)
            
            # Extract main content
            content = self._extract_content(soup)
            
            if not content:
                return None
            
            return {
                'url': url,
                'title': title,
                'content': content,
                'word_count': len(content.split())
            }
            
        except Exception as e:
            print(f"Failed to scrape {url}: {str(e)}")
            return None
    
    def scrape_multiple(self, urls: list, max_articles: int = 5) -> list:
        """
        Scrape multiple articles with rate limiting
        
        Args:
            urls: List of article URLs
            max_articles: Maximum number of articles to scrape
            
        Returns:
            List of article dictionaries
        """
        articles = []
        
        for i, url in enumerate(urls[:max_articles]):
            print(f"📰 Scraping article {i+1}/{min(len(urls), max_articles)}: {url[:50]}...")
            
            article = self.scrape_article(url)
            
            if article:
                articles.append(article)
                print(f"✅ Scraped {article['word_count']} words")
            else:
                print(f"❌ Failed to scrape")
            
            # Rate limiting - be nice to servers
            if i < len(urls) - 1:
                time.sleep(1)
        
        return articles
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract article title"""
        # Try common title tags
        title_tags = ['h1', 'title']
        
        for tag in title_tags:
            title_elem = soup.find(tag)
            if title_elem:
                return title_elem.get_text().strip()
        
        return "Unknown Title"
    
    def _extract_content(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract main article content"""
        # Remove unwanted elements
        for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside', 'iframe']):
            element.decompose()
        
        # Try to find main content area
        content_selectors = [
            'article',
            '[class*="article"]',
            '[class*="content"]',
            '[class*="post"]',
            'main',
            '.entry-content',
            '#content'
        ]
        
        content_text = ""
        
        for selector in content_selectors:
            content_elem = soup.select_one(selector)
            if content_elem:
                # Get all paragraph text
                paragraphs = content_elem.find_all('p')
                content_text = ' '.join([p.get_text().strip() for p in paragraphs if p.get_text().strip()])
                
                if len(content_text.split()) > 100:  # At least 100 words
                    break
        
        # Fallback: get all paragraphs
        if not content_text or len(content_text.split()) < 100:
            paragraphs = soup.find_all('p')
            content_text = ' '.join([p.get_text().strip() for p in paragraphs if p.get_text().strip()])
        
        # Clean up text
        content_text = ' '.join(content_text.split())
        
        return content_text if len(content_text.split()) > 50 else None


# Helper function
def scrape_articles(urls: list, max_articles: int = 5) -> list:
    """Convenience function to scrape articles"""
    scraper = ArticleScraper()
    return scraper.scrape_multiple(urls, max_articles)