from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel
from scraper import fetch_ios_reviews, fetch_android_reviews
import os
import asyncio
from typing import Optional
from datetime import datetime

app = FastAPI(
    title="Scraper API",
    description="API for scraping app reviews",
    version="1.0.0"
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ScrapeRequest(BaseModel):
    appleStore: list[str] = []
    googlePlay: list[str] = []

@app.get("/")
async def root():
    return {"status": "ok"}

@app.post("/scrape")
async def scrape_reviews(request: ScrapeRequest):
    try:
        print(f"收到請求: {request}")

        # 所有 App 與平台的抓取工作平行執行，不再逐一序列等待
        print(f"正在抓取 iOS 評論，來源: {request.appleStore}")
        print(f"正在抓取 Android 評論，來源: {request.googlePlay}")

        ios_results, android_results = await asyncio.gather(
            asyncio.gather(*(run_in_threadpool(fetch_ios_reviews, url) for url in request.appleStore)),
            asyncio.gather(*(run_in_threadpool(fetch_android_reviews, url) for url in request.googlePlay)),
        )

        all_reviews = {
            "ios": dict(zip(request.appleStore, ios_results)),
            "android": dict(zip(request.googlePlay, android_results)),
        }

        for apple_url, ios_reviews in zip(request.appleStore, ios_results):
            print(f"找到 {len(ios_reviews)} 筆 iOS 評論（已依日期排序，最多 150 筆）：{apple_url}")
        for android_url, android_reviews in zip(request.googlePlay, android_results):
            print(f"找到 {len(android_reviews)} 筆 Android 評論（已依日期排序，最多 150 筆）：{android_url}")

        result = {
            "success": True,
            "data": all_reviews
        }
        return result
    except Exception as e:
        print(f"評論抓取過程發生錯誤: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8000"))
    print(f"Starting server on port {port}")
    uvicorn.run(app, host="0.0.0.0", port=port)