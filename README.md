# OSINT AI Agent

An automated Open Source Intelligence (OSINT) tool designed to investigate images. It combines metadata extraction, reverse image search, and LLM-based reasoning to identify the location and subject of an image.

## Features

- **Metadata Extraction**: Extracts EXIF and GPS data from images.
- **AI Planning**: Uses Llama 3.3 (via Groq) to formulate an investigation strategy based on image data.
- **Visual Search**: Performs reverse image searches using Yandex (via Playwright).
- **Text Search**: Conducts supplementary text searches using DuckDuckGo.
- **Reporting**: Synthesizes all findings into a comprehensive Markdown report.

## Prerequisites

- Python 3.8+
- [Groq API Key](https://console.groq.com/) for LLM access.

## Installation

1.  Clone the repository:
    ```bash
    git clone https://github.com/muhammadalireal5-pixel/OSINT-Workflow.git
    cd OSINT-Workflow
    ```

2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

3.  Install Playwright browsers:
    ```bash
    playwright install chromium
    ```

4.  Set up environment variables:
    Create a `.env` file in the root directory and add your Groq API key:
    ```env
    GROQ_API_KEY=your_groq_api_key_here
    ```

## Usage

1.  Place your target image in the project directory (e.g., `test1.jpeg`).
2.  Update the `target_image` variable in `main.py` if necessary.
3.  Run the agent:
    ```bash
    python main.py
    ```

## How It Works

The agent follows a graph-based workflow managed by `langgraph`:
1.  **Extract**: Reads metadata from the image file.
2.  **Plan**: Analyze metadata to decide whether to focus on location (GPS) or visual features.
3.  **Execute**: Runs Yandex image search and DuckDuckGo text search.
4.  **Report**: Generates a final summary of the findings.

## Disclaimer

This tool is for educational and ethical safety testing purposes only. Do not use it for doxxing, stalking, or any illegal activities.
