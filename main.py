from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
import yt_dlp, os, uuid, re

app = FastAPI(title="YT Downloader API")

# CORS: Frontend URL yahan set hoga deployment ke baad
ALLOWED_ORIGINS = ["*"]  
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

DOWNLOAD_DIR = "/tmp/downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

def cleanup(filepath):
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
    except: pass

@app.get("/health")
async def health():
    return {"status": "ok", "ffmpeg": True}

@app.post("/api/fetch")
async def fetch_metadata(req: dict):
    url = req.get("url", "").strip()
    if not url:
        raise HTTPException(400, "URL required")
    try:
        with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True}) as ydl:
            info = ydl.extract_info(url, download=False)
            return {
                "title": info.get("title", "Unknown"),
                "thumbnail": info.get("thumbnail", ""),
                "duration": info.get("duration", 0),
                "id": info.get("id", "")
            }
    except Exception as e:
        raise HTTPException(400, str(e))

@app.post("/api/download")
async def download_video(req: dict, background_tasks: BackgroundTasks):
    url = req.get("url", "").strip()
    if not url:
        raise HTTPException(400, "URL required")

    job_id = uuid.uuid4().hex
    tmp_path = os.path.join(DOWNLOAD_DIR, f"{job_id}.mp4")
    
    opts = {
        "quiet": True,
        "no_warnings": True,
        "format": "bestvideo[ext=mp4][height<=1080]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "outtmpl": tmp_path,
        "merge_output_format": "mp4",
        "socket_timeout": 30,
        "retries": 3
    }

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
        
        background_tasks.add_task(cleanup, tmp_path)
        return FileResponse(tmp_path, media_type="video/mp4", filename="video.mp4")
    except Exception as e:
        raise HTTPException(500, f"Download failed: {str(e)}")