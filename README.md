# AI Audio Analysis Tool for Earnings Calls

An intelligent tool that fetches earnings call data from Yahoo Finance or similar APIs, analyzes the content, and generates spoken audio briefings.

## Features

- **Multiple Data Sources**: 
  - Yahoo Finance (web scraping for basic data and news)
  - Alpha Vantage API (for detailed earnings metrics)
  - Local transcript files (for custom transcripts)

- **AI-Powered Analysis**:
  - Sentiment analysis using keyword detection
  - Automatic summary generation
  - Key point extraction from transcripts

- **Audio Briefing Generation**:
  - Google Text-to-Speech (gTTS) - requires internet
  - pyttsx3 - offline TTS engine
  - Customizable voice properties

## Installation

```bash
pip install yfinance requests gtts pyttsx3 beautifulsoup4 lxml
```

## Usage

### Basic Usage with Yahoo Finance

```bash
python ai_audio_analysis.py --symbol AAPL --output briefing.mp3
```

### Using Alpha Vantage API (Recommended for detailed data)

Get a free API key at [Alpha Vantage](https://www.alphavantage.co/support/#api-key)

```bash
python ai_audio_analysis.py --symbol MSFT --alpha-vantage-key YOUR_API_KEY --output briefing.mp3
```

### Using a Local Transcript File

```bash
python ai_audio_analysis.py --transcript-file transcript.txt --symbol GOOGL --company "Google Inc." --output briefing.mp3
```

### Using Offline TTS Engine

```bash
python ai_audio_analysis.py --symbol TSLA --output briefing.mp3 --engine pyttsx3
```

### Save Analysis as JSON

```bash
python ai_audio_analysis.py --symbol AAPL --output briefing.mp3 --json-output analysis.json
```

## Command-Line Options

| Option | Short | Description |
|--------|-------|-------------|
| `--symbol` | `-s` | Stock ticker symbol (e.g., AAPL, MSFT) |
| `--company` | `-c` | Company name (required with --transcript-file) |
| `--transcript-file` | `-f` | Path to a local transcript file |
| `--alpha-vantage-key` | `-k` | Alpha Vantage API key |
| `--output` | `-o` | Output audio file path (default: earnings_briefing.mp3) |
| `--engine` | `-e` | TTS engine: 'gtts' or 'pyttsx3' (default: gtts) |
| `--json-output` | `-j` | Save analysis as JSON file |

## Output

The tool generates:

1. **Console Output**: Summary of earnings analysis including:
   - Company name and symbol
   - Fiscal period and call date
   - Sentiment analysis (positive/negative/neutral)
   - Summary of the call
   - Key points extracted

2. **Audio File**: MP3 briefing containing:
   - Introduction with company info
   - Period details
   - Summary narration
   - Key points
   - Sentiment conclusion

3. **JSON File** (optional): Structured data including all analysis results

## Example Output

```
============================================================
EARNINGS ANALYSIS SUMMARY
============================================================
Company: Apple Inc. (AAPL)
Period: Q4 2024
Call Date: 2024-10-31
Sentiment: POSITIVE

Summary:
Apple Inc. (AAPL) held their Q4 2024 earnings call on 2024-10-31. 
The overall tone of the call was positive, with management expressing 
optimism about future prospects.

Key Points:
  • Revenue grew 6% year-over-year to $94.9 billion
  • Services revenue reached an all-time high of $24.2 billion
  • EPS was $1.64, beating estimates of $1.60
============================================================

✓ Audio briefing successfully generated: briefing.mp3
```

## Important Notes

### Yahoo Finance Limitations

Yahoo Finance does not provide full earnings call transcripts through their public API. When using Yahoo Finance as the data source:
- You'll get basic company information
- Recent news items related to earnings
- A placeholder transcript with available news

### For Full Transcripts

For complete earnings call transcripts, consider:
1. **Company Investor Relations Websites** - Most companies publish transcripts
2. **Paid Services** - Seeking Alpha, Refinitiv, Bloomberg
3. **SEC Filings** - 10-Q and 10-K reports contain detailed financial information
4. **Alpha Vantage** - Provides earnings metrics but not full transcripts

### Alpha Vantage API Limits

- Free tier: 5 API calls per minute, 500 per day
- If you hit rate limits, wait a minute before retrying

## Architecture

```
┌─────────────────────┐
│  EarningsCallFetcher │
├─────────────────────┤
│ - Yahoo Finance     │
│ - Alpha Vantage     │
│ - Local Files       │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  TranscriptAnalyzer │
├─────────────────────┤
│ - Sentiment Analysis│
│ - Summary Generation│
│ - Key Point Extract │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│ AudioBriefingGenerator│
├─────────────────────┤
│ - gTTS (online)     │
│ - pyttsx3 (offline) │
└──────────┬──────────┘
           │
           ▼
      ┌─────────┐
      │ MP3 File│
      └─────────┘
```

## License

MIT License

## Contributing

Contributions welcome! Please feel free to submit issues and pull requests.
