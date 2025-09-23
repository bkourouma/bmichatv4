#!/usr/bin/env python3
"""
Ultra-simple FastAPI app using SQLite + in-memory vector search
"""

from fastapi import FastAPI, HTTPException, Header, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
from loguru import logger

from app.ultra_simple_chat import ultra_chat

# Pydantic models
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    message: str
    session_id: str
    message_id: str
    sources: List[dict]
    context_used: int
    response_time_ms: float
    timestamp: str

class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    message: str

# FastAPI app
app = FastAPI(
    title="BMI Chat API - Ultra Simple",
    description="Ultra-simple chat API using SQLite + in-memory vector search",
    version="3.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_current_tenant(authorization: str = Header(...)):
    """Get current tenant from Authorization header"""
    try:
        # Extract API key from Bearer token
        if not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Invalid authorization header")
        
        api_key = authorization.replace("Bearer ", "")
        
        # Get tenant
        tenant = ultra_chat.get_tenant_by_api_key(api_key)
        if not tenant:
            raise HTTPException(status_code=401, detail="Invalid API key")
        
        return tenant
        
    except Exception as e:
        logger.error(f"❌ Authentication error: {e}")
        raise HTTPException(status_code=401, detail="Authentication failed")

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "version": "3.0.0", "database": "sqlite+vector"}

@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(
    request: ChatRequest,
    tenant = Header(alias="authorization", convert_underscores=False)
):
    """Chat endpoint with document context"""
    try:
        # Get tenant
        tenant_info = get_current_tenant(tenant)
        
        logger.info(f"💬 Chat request from tenant {tenant_info['name']}: {request.message[:50]}...")
        
        response = ultra_chat.chat(
            tenant_id=tenant_info["id"],
            message=request.message,
            session_id=request.session_id
        )
        
        logger.info(f"✅ Chat response generated with {response['context_used']} context chunks")
        return response
        
    except Exception as e:
        logger.error(f"❌ Chat error: {e}")
        raise HTTPException(status_code=500, detail=f"Chat error: {str(e)}")

@app.post("/api/documents", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    tenant = Header(alias="authorization", convert_underscores=False)
):
    """Upload and process a document"""
    try:
        # Get tenant
        tenant_info = get_current_tenant(tenant)
        
        logger.info(f"📄 Document upload from tenant {tenant_info['name']}: {file.filename}")
        
        # Read file content
        file_content = await file.read()
        
        # Extract text based on file type
        if file.filename.lower().endswith('.pdf'):
            text_content = ultra_chat.extract_pdf_text(file_content)
        elif file.filename.lower().endswith(('.txt', '.md')):
            text_content = file_content.decode('utf-8')
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type. Only PDF and TXT files are supported.")
        
        if not text_content.strip():
            raise HTTPException(status_code=400, detail="No text content found in the file")
        
        # Process document
        document_id = ultra_chat.upload_document(
            tenant_id=tenant_info["id"],
            filename=file.filename,
            content=text_content
        )
        
        logger.info(f"✅ Document processed: {document_id}")
        
        return DocumentUploadResponse(
            document_id=document_id,
            filename=file.filename,
            message=f"Document '{file.filename}' uploaded and processed successfully"
        )
        
    except Exception as e:
        logger.error(f"❌ Document upload error: {e}")
        raise HTTPException(status_code=500, detail=f"Document upload error: {str(e)}")

@app.get("/api/test")
async def test_endpoint():
    """Test endpoint without authentication"""
    return {
        "message": "Ultra-simple API is working!",
        "tenant_count": len(ultra_chat.embeddings_cache),
        "database": "sqlite"
    }

if __name__ == "__main__":
    uvicorn.run(
        "app.ultra_simple_api:app",
        host="127.0.0.1",
        port=4000,  # Different port
        reload=True,
        log_level="info"
    )
