# UniDownload — Development Guide

## Architecture
- Plugin-based extractors: add a file in `extractors/` extending `SourceExtractor`
- UI is PyQt5 with 3 tabs: Input, Downloads, Log
- Queue runs on 1-second timer, downloads in QThread workers

## Conventions
- Type hints for all new code
- Signals: snake_case, first arg always `url: str`
- No bare `except:` — always specify exception type
- No emoji in code — UI text uses emoji only in display strings

## Commands
- Run: `python main.py`
- Install: `pip install -r requirements.txt`

## Backlog [MINOR]
- Multi-segment acceleration (split files into parallel byte-range segments)
- Browser extension integration
- System tray with download progress icon
- Dark/light theme toggle
- Download scheduler (time-of-day limits)
- Bandwidth throttling per download
- Export/import download queue
