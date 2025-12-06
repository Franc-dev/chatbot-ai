"""
Main FastAPI application entry point
Gemini Chatbot API Server
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from fastapi import Request
import os

from api.routes import router
from config import config

# Create FastAPI app
app = FastAPI(
    title="Gemini Chatbot API",
    description="""
    A full-featured chatbot API powered by Google's Gemini AI.
    
    ## Features
    - 💬 **Conversation Memory**: Maintains context across messages
    - 🎭 **Multiple Personas**: Switch between different chatbot personalities
    - ⚙️ **Configurable**: Adjust temperature, tokens, and sampling parameters
    - 🛡️ **Safety Filters**: Built-in content safety and error handling
    - 📝 **Commands**: Built-in commands (help, clear, exit)
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(router, prefix="/api")

# Setup templates
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

# Mount static files
static_dir = os.path.join(BASE_DIR, "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", response_class=HTMLResponse, tags=["UI"])
async def home(request: Request):
    """Serve the main chat interface"""
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "title": "Gemini Chatbot",
            "api_configured": config.validate()
        }
    )


@app.on_event("startup")
async def startup_event():
    """Run on application startup"""
    print("=" * 50)
    print("🤖 Gemini Chatbot API Server Starting...")
    print(f"📦 Model: {config.GEMINI_MODEL}")
    print(f"🔑 API Key Configured: {config.validate()}")
    if not config.validate():
        print("⚠️  Warning: No valid API key. Set GEMINI_API_KEY in .env")
    print("=" * 50)
    print("📚 API Docs: http://localhost:8000/docs")
    print("💬 Chat UI:  http://localhost:8000/")
    print("=" * 50)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
