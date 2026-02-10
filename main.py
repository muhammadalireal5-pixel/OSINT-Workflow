import os
import json
from typing import TypedDict, List, Optional
from dotenv import load_dotenv
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, END
from tools import text_search_tool, yandex_image_search
load_dotenv()

OSINT_SYSTEM_PROMPT = """
You are an expert OSINT (Open Source Intelligence) Investigator. 
Your goal is to locate where a specific image appears on the public web and identify the subject.

You have access to:
1. Metadata extracted from the image file (GPS, dates, camera info).
2. Reverse Image Search results (URLs where this image appears).

YOUR PROCESS:
1. Analyze the metadata for physical clues (location, time).
2. Analyze the search results for context (websites, names, social media handles).
3. Synthesize this into a final report on where this image is public.

Keep your reasoning professional, concise, and fact-based.
"""

class AgentState(TypedDict):
    image_path: str
    metadata_dump: str
    investigation_plan: str
    found_links: List[str]
    final_report: str

def get_image_metadata(image_path: str) -> str:
    """Extracts EXIF and GPS data from the image."""
    try:
        image = Image.open(image_path)
        exif_data = {}
        info = image._getexif()
        
        if not info:
            return "No metadata found in image."

        # Decode EXIF
        for tag, value in info.items():
            decoded = TAGS.get(tag, tag)
            # Filter out binary data
            if isinstance(value, (bytes, bytearray)) or len(str(value)) > 500:
                continue
            exif_data[decoded] = value

        # Decode GPS if present
        if "GPSInfo" in exif_data:
            gps_data = {}
            for t in exif_data["GPSInfo"]:
                sub_tag = GPSTAGS.get(t, t)
                gps_data[sub_tag] = exif_data["GPSInfo"][t]
            exif_data["GPSInfo"] = gps_data

        return json.dumps(exif_data, indent=2, default=str)
    except Exception as e:
        return f"Error reading metadata: {str(e)}"

llm = ChatGroq(
    model="llama-3.3-70b-versatile",
    temperature=0,
    groq_api_key=os.getenv("GROQ_API_KEY")
)

def extract_node(state: AgentState):
    """Step 1: Look at the file itself."""
    print(f"🔍 [1/4] Extracting metadata from: {state['image_path']}")
    data = get_image_metadata(state['image_path'])
    return {"metadata_dump": data}

def plan_node(state: AgentState):
    """Step 2: Think about the data."""
    print("🧠 [2/4] Analyzing data and building plan...")
    
    msg = f"""
    TARGET IMAGE: {state['image_path']}
    EXTRACTED METADATA: 
    {state['metadata_dump']}
    
    Based on this, what is our investigation strategy? 
    Do we prioritize location search (GPS) or visual match (Reverse Search)?
    """
    
    response = llm.invoke([
        SystemMessage(content=OSINT_SYSTEM_PROMPT),
        HumanMessage(content=msg)
    ])
    return {"investigation_plan": response.content}

def execution_node(state: AgentState):
    """Step 3: Use the Tools (The 'Arms')."""
    print("🚀 [3/4] Executing Visual Search (this may take 10-20s)...")
    
    # 1. Visual Search (Yandex)
    links = yandex_image_search(state['image_path'])

    # 2. Text Search (DuckDuckGo)
    print("🔎 [3.5/4] Executing Text Search...")
    
    # Extract a search query 
    query_gen_msg = f"Based on this plan: {state['investigation_plan']}, what is ONE concise google search query to find more info? Output ONLY the query."
    query = llm.invoke([SystemMessage(content="You generate search queries."), HumanMessage(content=query_gen_msg)]).content.strip().replace('"', '')
    
    text_results = text_search_tool(query)
    
    # Combine findings (Links + Text Snippets)
    combined_findings = links + [f"--- TEXT SEARCH FOR '{query}' ---\n{text_results}"]

    if not links and "No results" in text_results:
        print("⚠️  No visual or text matches found.")
    else:
        print(f"✅  Found {len(links)} visual matches and text results for '{query}'.")
        
    return {"found_links": combined_findings}

def reporting_node(state: AgentState):
    """Step 4: Write the Final Report."""
    print("📝 [4/4] Writing Final Report...")
    
    msg = f"""
    INVESTIGATION COMPLETE.
    
    1. ORIGINAL PLAN: {state['investigation_plan']}
    2. FOUND LINKS: {json.dumps(state['found_links'], indent=2)}
    
    Please write a comprehensive Markdown report summarizing:
    - Where this image appears on the web.
    - Any likely identity, location, or context found in the URLs.
    - Safety/Privacy warnings if personal info was found.
    """
    
    response = llm.invoke([
        SystemMessage(content=OSINT_SYSTEM_PROMPT),
        HumanMessage(content=msg)
    ])
    return {"final_report": response.content}

workflow = StateGraph(AgentState)

# Add Nodes
workflow.add_node("extract", extract_node)
workflow.add_node("plan", plan_node)
workflow.add_node("execute", execution_node)
workflow.add_node("report", reporting_node)

# Set Flow
workflow.set_entry_point("extract")
workflow.add_edge("extract", "plan")
workflow.add_edge("plan", "execute")
workflow.add_edge("execute", "report")
workflow.add_edge("report", END)

app = workflow.compile()


if __name__ == "__main__":
    target_image = "test1.jpeg"
    
    if not os.path.exists(target_image):
        print(f"❌ Error: File '{target_image}' not found.")
        exit()

    print(f"--- 🕵️ STARTED OSINT AGENT ON {target_image} ---")
    
    inputs = {
        "image_path": target_image, 
        "metadata_dump": "", 
        "investigation_plan": "", 
        "found_links": [], 
        "final_report": ""
    }
    
    # Run the graph
    result = app.invoke(inputs)
    
    print("\n" + "="*40)
    print("FINAL INTELLIGENCE REPORT")
    print("="*40)
    print(result['final_report'])
    print("="*40)