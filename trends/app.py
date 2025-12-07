import time
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, HTTPException, Request, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from pytrends.request import TrendReq
from datetime import datetime
import pandas as pd
from contextlib import asynccontextmanager
import logging

from .config import get_settings, Settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Pydantic Models
class TrendRequest(BaseModel):
    keyword: str = Field(..., description="The keyword to search for", min_length=1)
    timeframe: Optional[str] = Field(None, description="Timeframe for data (e.g., 'now 1-d', 'now 7-d')")
    geo: Optional[str] = Field(None, description="Geographic location (e.g., 'US', 'GB')")
    hl: Optional[str] = Field(None, description="Host language (e.g., 'en-US')")
    tz: Optional[int] = Field(None, description="Timezone offset in minutes")

class KeywordData(BaseModel):
    query: str
    value: int

class TrendResponse(BaseModel):
    keyword: str
    timeframe: str
    geo: str
    top_queries: List[KeywordData]
    rising_queries: List[KeywordData]
    timestamp: str

# Application Setup
settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Logic to check connection if needed
    logger.info("Starting PyTrends API Service")
    yield
    # Shutdown
    logger.info("Shutting down PyTrends API Service")

app = FastAPI(
    title="PyTrends API",
    description="API to fetch Google Trends data for n8n workflows",
    version="1.0.0",
    lifespan=lifespan,
    root_path="/trends"  # Path prefix for subdirectory deployment
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security Dependency
async def verify_api_key(
    x_api_key: Optional[str] = Header(None, alias=settings.API_KEY_HEADER),
    settings: Settings = Depends(get_settings)
):
    if settings.API_KEY and x_api_key != settings.API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")
    return x_api_key

# Helper Functions
def format_trend_data(df: Optional[pd.DataFrame]) -> List[KeywordData]:
    if df is None or df.empty:
        return []
    
    results = []
    # Reset index to make query a column if it's the index, though usually related_queries returns dict of dfs
    # The structure of pytrends.related_queries()[keyword]['top'] is a DataFrame with 'query' and 'value' columns
    
    if 'query' in df.columns and 'value' in df.columns:
        for _, row in df.iterrows():
            results.append(KeywordData(query=str(row['query']), value=int(row['value'])))
            
    return results

@app.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.post("/api/trends", response_model=TrendResponse, dependencies=[Depends(verify_api_key)])
async def get_trends(request: TrendRequest, settings: Settings = Depends(get_settings)):
    try:
        # Use provided values or defaults
        timeframe = request.timeframe or settings.DEFAULT_TIMEFRAME
        geo = request.geo or settings.DEFAULT_GEO
        hl = request.hl or settings.DEFAULT_HL
        tz = request.tz or settings.DEFAULT_TZ
        
        logger.info(f"Fetching trends for keyword: {request.keyword}, timeframe: {timeframe}, geo: {geo}")
        
        # Initialize pytrends
        # Note: requests_args is optional, could add proxy support here if needed later
        pytrends = TrendReq(hl=hl, tz=tz, retries=2, backoff_factor=0.1)
        
        # Build payload
        kw_list = [request.keyword]
        pytrends.build_payload(kw_list, cat=0, timeframe=timeframe, geo=geo, gprop='')
        
        # Get Related Queries
        related_queries = pytrends.related_queries()
        
        if not related_queries or request.keyword not in related_queries:
            logger.warning(f"No related queries found for {request.keyword}")
            return TrendResponse(
                keyword=request.keyword,
                timeframe=timeframe,
                geo=geo,
                top_queries=[],
                rising_queries=[],
                timestamp=datetime.now().isoformat()
            )
            
        keyword_data = related_queries[request.keyword]
        
        top_df = keyword_data.get('top')
        rising_df = keyword_data.get('rising')
        
        top_queries = format_trend_data(top_df)
        rising_queries = format_trend_data(rising_df)
        
        return TrendResponse(
            keyword=request.keyword,
            timeframe=timeframe,
            geo=geo,
            top_queries=top_queries,
            rising_queries=rising_queries,
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        logger.error(f"Error processing request: {str(e)}", exc_info=True)
        # Check for specific pytrends errors (e.g., 429 Too Many Requests)
        error_msg = str(e)
        if "429" in error_msg:
            raise HTTPException(status_code=429, detail="Google Trends API rate limit exceeded. Please try again later.")
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {error_msg}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)

