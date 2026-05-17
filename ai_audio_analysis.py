#!/usr/bin/env python3
"""
AI Audio Analysis Tool for Earnings Calls

This tool fetches earnings call transcripts from Yahoo Finance (via web scraping)
or similar sources, analyzes the content, and generates a spoken briefing.

Note: Yahoo Finance does not provide an official API for earnings call transcripts.
This tool uses web scraping as a fallback and supports manual transcript input.
For production use, consider paid APIs like Seeking Alpha, Refinitiv, or Bloomberg.
"""

import os
import re
import json
import argparse
from datetime import datetime
from typing import Optional, Dict, List, Any
from dataclasses import dataclass, asdict

import requests
from bs4 import BeautifulSoup
from gtts import gTTS
import pyttsx3


@dataclass
class EarningsData:
    """Structure for earnings call data."""
    symbol: str
    company_name: str
    quarter: str
    fiscal_year: str
    call_date: str
    transcript: str
    summary: str = ""
    key_points: List[str] = None
    sentiment: str = "neutral"
    
    def __post_init__(self):
        if self.key_points is None:
            self.key_points = []
    
    def to_dict(self) -> Dict:
        return asdict(self)


class EarningsCallFetcher:
    """Fetches earnings call transcripts from various sources."""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    def fetch_from_yahoo_finance(self, symbol: str) -> Optional[EarningsData]:
        """
        Attempt to fetch earnings call info from Yahoo Finance.
        
        Note: Yahoo Finance doesn't provide full transcripts via their API.
        This method retrieves basic earnings data and news related to earnings.
        """
        try:
            # Fetch company info and recent news
            url = f"https://finance.yahoo.com/quote/{symbol}"
            response = self.session.get(url, timeout=10)
            
            if response.status_code != 200:
                print(f"Failed to fetch data for {symbol}: HTTP {response.status_code}")
                return None
            
            soup = BeautifulSoup(response.text, 'lxml')
            
            # Try to extract company name
            title_tag = soup.find('title')
            company_name = title_tag.text.split('-')[0].strip() if title_tag else symbol
            
            # Get recent news about earnings
            news_url = f"https://finance.yahoo.com/quote/{symbol}/news/"
            news_response = self.session.get(news_url, timeout=10)
            
            news_items = []
            if news_response.status_code == 200:
                news_soup = BeautifulSoup(news_response.text, 'lxml')
                articles = news_soup.find_all('article', limit=5)
                for article in articles[:3]:
                    headline = article.find('h3')
                    if headline:
                        news_items.append(headline.text.strip())
            
            # Create a basic earnings data object
            earnings_data = EarningsData(
                symbol=symbol.upper(),
                company_name=company_name,
                quarter="Q" + str((datetime.now().month - 1) // 3 + 1),
                fiscal_year=str(datetime.now().year),
                call_date=datetime.now().strftime("%Y-%m-%d"),
                transcript=self._generate_placeholder_transcript(symbol, news_items),
                summary=f"Earnings information for {company_name} ({symbol}). " + 
                       f"Recent news: {'; '.join(news_items[:2]) if news_items else 'No recent news available.'}",
                key_points=news_items[:5] if news_items else ["No specific key points available"],
                sentiment="neutral"
            )
            
            return earnings_data
            
        except Exception as e:
            print(f"Error fetching from Yahoo Finance: {e}")
            return None
    
    def fetch_from_alpha_vantage(self, symbol: str, api_key: str) -> Optional[EarningsData]:
        """
        Fetch earnings data from Alpha Vantage API (requires API key).
        
        Get a free API key at: https://www.alphavantage.co/support/#api-key
        """
        try:
            # Get earnings overview
            overview_url = f"https://www.alphavantage.co/query?function=OVERVIEW&symbol={symbol}&apikey={api_key}"
            response = self.session.get(overview_url, timeout=10)
            data = response.json()
            
            if 'Note' in data:
                print("API rate limit reached. Please wait a minute.")
                return None
            
            company_name = data.get('Name', symbol)
            
            # Get latest quarterly earnings
            earnings_url = f"https://www.alphavantage.co/query?function=EARNINGS&symbol={symbol}&apikey={api_key}"
            earnings_response = self.session.get(earnings_url, timeout=10)
            earnings_data_json = earnings_response.json()
            
            quarterly_earnings = earnings_data_json.get('quarterlyEarnings', [])
            latest_earnings = quarterly_earnings[0] if quarterly_earnings else {}
            
            earnings_data = EarningsData(
                symbol=symbol.upper(),
                company_name=company_name,
                quarter=latest_earnings.get('fiscalQuarter', 'Q1'),
                fiscal_year=latest_earnings.get('fiscalYear', str(datetime.now().year)),
                call_date=latest_earnings.get('reportDate', datetime.now().strftime("%Y-%m-%d")),
                transcript=self._generate_placeholder_transcript(symbol, []),
                summary=f"{company_name} reported earnings for {latest_earnings.get('fiscalQuarter', 'Q1')} {latest_earnings.get('fiscalYear', '')}. " +
                       f"EPS: {latest_earnings.get('reportedEPS', 'N/A')}, Estimate: {latest_earnings.get('estimatedEPS', 'N/A')}",
                key_points=[
                    f"Reported EPS: {latest_earnings.get('reportedEPS', 'N/A')}",
                    f"Estimated EPS: {latest_earnings.get('estimatedEPS', 'N/A')}",
                    f"Surprise: {latest_earnings.get('surprise', 'N/A')}",
                    f"Surprise Percentage: {latest_earnings.get('surprisePercentage', 'N/A')}"
                ],
                sentiment=self._calculate_sentiment(latest_earnings)
            )
            
            return earnings_data
            
        except Exception as e:
            print(f"Error fetching from Alpha Vantage: {e}")
            return None
    
    def load_transcript_from_file(self, filepath: str, symbol: str, company_name: str) -> Optional[EarningsData]:
        """Load a transcript from a local text file."""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                transcript = f.read()
            
            # Try to extract metadata from transcript
            quarter_match = re.search(r'Q(\d)\s*(?:20\d{2})', transcript, re.IGNORECASE)
            year_match = re.search(r'20(\d{2})', transcript)
            
            earnings_data = EarningsData(
                symbol=symbol.upper(),
                company_name=company_name,
                quarter=f"Q{quarter_match.group(1)}" if quarter_match else "Q1",
                fiscal_year=f"20{year_match.group(1)}" if year_match else str(datetime.now().year),
                call_date=datetime.now().strftime("%Y-%m-%d"),
                transcript=transcript,
                summary="",
                key_points=[],
                sentiment="neutral"
            )
            
            return earnings_data
            
        except Exception as e:
            print(f"Error loading transcript from file: {e}")
            return None
    
    def _generate_placeholder_transcript(self, symbol: str, news_items: List[str]) -> str:
        """Generate a placeholder transcript when real data is unavailable."""
        return f"""
        Earnings Call Transcript Placeholder for {symbol}
        
        This is a placeholder transcript. Yahoo Finance does not provide full 
        earnings call transcripts through their public API.
        
        Recent News Items:
        {chr(10).join(f"- {item}" for item in news_items) if news_items else "- No recent news available"}
        
        For full transcripts, consider:
        1. Visiting the company's investor relations website
        2. Using paid services like Seeking Alpha, Refinitiv, or Bloomberg
        3. Checking SEC filings (10-Q, 10-K)
        """
    
    def _calculate_sentiment(self, earnings_data: Dict) -> str:
        """Calculate sentiment based on earnings surprise."""
        try:
            surprise_pct = float(earnings_data.get('surprisePercentage', 0))
            if surprise_pct > 5:
                return "positive"
            elif surprise_pct < -5:
                return "negative"
            else:
                return "neutral"
        except (ValueError, TypeError):
            return "neutral"


class TranscriptAnalyzer:
    """Analyzes earnings call transcripts and generates insights."""
    
    def __init__(self):
        self.positive_keywords = [
            'growth', 'increase', 'profit', 'revenue', 'exceed', 'beat', 
            'strong', 'record', 'outperform', 'optimistic', 'opportunity',
            'expansion', 'innovation', 'success', 'gain', 'improve'
        ]
        self.negative_keywords = [
            'decline', 'decrease', 'loss', 'risk', 'challenge', 'concern',
            'weakness', 'underperform', 'miss', 'disappoint', 'uncertainty',
            'reduction', 'cutback', 'delay', 'problem', 'issue'
        ]
    
    def analyze(self, earnings_data: EarningsData) -> EarningsData:
        """Analyze the transcript and populate summary and key points."""
        transcript = earnings_data.transcript.lower()
        
        # Calculate sentiment score
        positive_count = sum(transcript.count(word) for word in self.positive_keywords)
        negative_count = sum(transcript.count(word) for word in self.negative_keywords)
        
        total = positive_count + negative_count
        if total > 0:
            sentiment_score = (positive_count - negative_count) / total
            if sentiment_score > 0.1:
                earnings_data.sentiment = "positive"
            elif sentiment_score < -0.1:
                earnings_data.sentiment = "negative"
            else:
                earnings_data.sentiment = "neutral"
        
        # Generate summary
        earnings_data.summary = self._generate_summary(earnings_data)
        
        # Extract key points
        earnings_data.key_points = self._extract_key_points(earnings_data)
        
        return earnings_data
    
    def _generate_summary(self, earnings_data: EarningsData) -> str:
        """Generate a concise summary of the earnings call."""
        summary_parts = [
            f"{earnings_data.company_name} ({earnings_data.symbol}) held their "
            f"{earnings_data.quarter} {earnings_data.fiscal_year} earnings call on "
            f"{earnings_data.call_date}."
        ]
        
        if earnings_data.sentiment == "positive":
            summary_parts.append("The overall tone of the call was positive, with management expressing optimism about future prospects.")
        elif earnings_data.sentiment == "negative":
            summary_parts.append("The overall tone of the call was cautious, with management addressing challenges.")
        else:
            summary_parts.append("The overall tone of the call was balanced, with both achievements and challenges discussed.")
        
        if earnings_data.key_points:
            summary_parts.append(f"Key highlights include: {', '.join(earnings_data.key_points[:3])}.")
        
        return " ".join(summary_parts)
    
    def _extract_key_points(self, earnings_data: EarningsData) -> List[str]:
        """Extract key points from the transcript."""
        # If key points already exist (from API), keep them
        if earnings_data.key_points and len(earnings_data.key_points) > 1:
            return earnings_data.key_points
        
        # Otherwise, try to extract from transcript
        key_points = []
        transcript = earnings_data.transcript
        
        # Look for sentences with numbers (often contain financial metrics)
        sentences = re.split(r'[.!?]', transcript)
        for sentence in sentences:
            sentence = sentence.strip()
            if any(char.isdigit() for char in sentence) and len(sentence) > 20 and len(sentence) < 200:
                if any(keyword in sentence.lower() for keyword in ['revenue', 'eps', 'growth', 'percent', '%', '$']):
                    key_points.append(sentence)
                    if len(key_points) >= 5:
                        break
        
        return key_points if key_points else ["No specific key points extracted"]


class AudioBriefingGenerator:
    """Generates spoken audio briefings from analyzed earnings data."""
    
    def __init__(self, engine: str = 'gtts'):
        """
        Initialize the audio generator.
        
        Args:
            engine: 'gtts' for Google Text-to-Speech (requires internet)
                    'pyttsx3' for offline TTS
        """
        self.engine = engine
    
    def generate_briefing(self, earnings_data: EarningsData, output_path: str) -> str:
        """
        Generate an audio briefing from the earnings data.
        
        Args:
            earnings_data: Analyzed earnings data
            output_path: Path to save the audio file
            
        Returns:
            Path to the generated audio file
        """
        # Create the briefing script
        script = self._create_briefing_script(earnings_data)
        
        print(f"Generating audio briefing using {self.engine}...")
        print(f"Script length: {len(script)} characters")
        
        if self.engine == 'gtts':
            return self._generate_with_gtts(script, output_path)
        else:
            return self._generate_with_pyttsx3(script, output_path)
    
    def _create_briefing_script(self, earnings_data: EarningsData) -> str:
        """Create a spoken script from the earnings data."""
        script_parts = [
            f"Good day. Here's your earnings briefing for {earnings_data.company_name}, "
            f"ticker symbol {earnings_data.symbol}.",
            
            f"The company reported results for {earnings_data.quarter} of fiscal year "
            f"{earnings_data.fiscal_year}. The earnings call took place on "
            f"{earnings_data.call_date}.",
            
            earnings_data.summary,
            
            "Key points from the call include:"
        ]
        
        for i, point in enumerate(earnings_data.key_points[:5], 1):
            script_parts.append(f"Point {i}: {point}")
        
        script_parts.append(
            f"Overall sentiment analysis indicates a {earnings_data.sentiment} outlook. "
            "Thank you for listening to this earnings briefing."
        )
        
        return " ".join(script_parts)
    
    def _generate_with_gtts(self, text: str, output_path: str) -> str:
        """Generate audio using Google Text-to-Speech."""
        try:
            tts = gTTS(text=text, lang='en', slow=False)
            tts.save(output_path)
            print(f"Audio saved to: {output_path}")
            return output_path
        except Exception as e:
            print(f"Error generating audio with gTTS: {e}")
            raise
    
    def _generate_with_pyttsx3(self, text: str, output_path: str) -> str:
        """Generate audio using pyttsx3 (offline)."""
        try:
            engine = pyttsx3.init()
            
            # Configure voice properties
            voices = engine.getProperty('voices')
            engine.setProperty('voice', voices[0].id if voices else None)
            engine.setProperty('rate', 150)  # Speed
            engine.setProperty('volume', 0.9)  # Volume
            
            # Save to file
            engine.save_to_file(text, output_path)
            engine.runAndWait()
            
            print(f"Audio saved to: {output_path}")
            return output_path
        except Exception as e:
            print(f"Error generating audio with pyttsx3: {e}")
            raise


def main():
    """Main entry point for the CLI tool."""
    parser = argparse.ArgumentParser(
        description='AI Audio Analysis Tool for Earnings Calls',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Fetch from Yahoo Finance (basic data only)
  python ai_audio_analysis.py --symbol AAPL --output briefing.mp3
  
  # Fetch from Alpha Vantage (requires API key)
  python ai_audio_analysis.py --symbol MSFT --alpha-vantage-key YOUR_KEY --output briefing.mp3
  
  # Use a local transcript file
  python ai_audio_analysis.py --transcript-file transcript.txt --symbol GOOGL --company "Google Inc." --output briefing.mp3
  
  # Use offline TTS engine
  python ai_audio_analysis.py --symbol TSLA --output briefing.mp3 --engine pyttsx3
        """
    )
    
    parser.add_argument('--symbol', '-s', type=str, help='Stock ticker symbol (e.g., AAPL, MSFT)')
    parser.add_argument('--company', '-c', type=str, help='Company name (required with --transcript-file)')
    parser.add_argument('--transcript-file', '-f', type=str, help='Path to a local transcript file')
    parser.add_argument('--alpha-vantage-key', '-k', type=str, help='Alpha Vantage API key')
    parser.add_argument('--output', '-o', type=str, default='earnings_briefing.mp3',
                       help='Output audio file path (default: earnings_briefing.mp3)')
    parser.add_argument('--engine', '-e', type=str, choices=['gtts', 'pyttsx3'], default='gtts',
                       help='TTS engine to use (default: gtts)')
    parser.add_argument('--json-output', '-j', type=str, help='Optional: Save analysis as JSON')
    
    args = parser.parse_args()
    
    # Validate arguments
    if not args.symbol and not args.transcript_file:
        parser.error("Either --symbol or --transcript-file must be provided")
    
    if args.transcript_file and not args.company:
        parser.error("--company is required when using --transcript-file")
    
    # Initialize components
    fetcher = EarningsCallFetcher()
    analyzer = TranscriptAnalyzer()
    audio_generator = AudioBriefingGenerator(engine=args.engine)
    
    earnings_data = None
    
    # Fetch earnings data
    if args.transcript_file:
        print(f"Loading transcript from: {args.transcript_file}")
        earnings_data = fetcher.load_transcript_from_file(
            args.transcript_file, 
            args.symbol or "UNKNOWN",
            args.company
        )
    elif args.alpha_vantage_key:
        print(f"Fetching from Alpha Vantage for symbol: {args.symbol}")
        earnings_data = fetcher.fetch_from_alpha_vantage(args.symbol, args.alpha_vantage_key)
    else:
        print(f"Fetching from Yahoo Finance for symbol: {args.symbol}")
        earnings_data = fetcher.fetch_from_yahoo_finance(args.symbol)
    
    if not earnings_data:
        print("Failed to fetch earnings data. Exiting.")
        return 1
    
    # Analyze the transcript
    print("\nAnalyzing transcript...")
    earnings_data = analyzer.analyze(earnings_data)
    
    # Display analysis
    print("\n" + "="*60)
    print("EARNINGS ANALYSIS SUMMARY")
    print("="*60)
    print(f"Company: {earnings_data.company_name} ({earnings_data.symbol})")
    print(f"Period: {earnings_data.quarter} {earnings_data.fiscal_year}")
    print(f"Call Date: {earnings_data.call_date}")
    print(f"Sentiment: {earnings_data.sentiment.upper()}")
    print(f"\nSummary:\n{earnings_data.summary}")
    print(f"\nKey Points:")
    for point in earnings_data.key_points[:5]:
        print(f"  • {point}")
    print("="*60)
    
    # Save JSON if requested
    if args.json_output:
        with open(args.json_output, 'w', encoding='utf-8') as f:
            json.dump(earnings_data.to_dict(), f, indent=2)
        print(f"\nAnalysis saved to: {args.json_output}")
    
    # Generate audio briefing
    print(f"\nGenerating audio briefing...")
    try:
        output_file = audio_generator.generate_briefing(earnings_data, args.output)
        print(f"\n✓ Audio briefing successfully generated: {output_file}")
    except Exception as e:
        print(f"\n✗ Failed to generate audio: {e}")
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
