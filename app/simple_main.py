"""
Simplified FastAPI application with PostgreSQL + pgvector
"""

from fastapi import FastAPI, HTTPException, Header, UploadFile, File, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import uvicorn
import os
from loguru import logger
import PyPDF2
import io

from app.simple_database import db
from app.simple_chat_service import chat_service

# Pydantic models
class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    use_history: bool = True
    max_context_chunks: int = 5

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
    chunks_created: int
    message: str

# FastAPI app
app = FastAPI(
    title="BMI Chat API - Simplified",
    description="Simplified chat API using PostgreSQL + pgvector",
    version="2.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency to get tenant from API key
async def get_current_tenant(authorization: str = Header(...)):
    """Get current tenant from Authorization header"""
    try:
        # Extract API key from Bearer token
        if not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Invalid authorization header")
        
        api_key = authorization.replace("Bearer ", "")
        
        # Get tenant
        tenant = await db.get_tenant_by_api_key(api_key)
        if not tenant:
            raise HTTPException(status_code=401, detail="Invalid API key")
        
        return tenant
        
    except Exception as e:
        logger.error(f"❌ Authentication error: {e}")
        raise HTTPException(status_code=401, detail="Authentication failed")

@app.on_event("startup")
async def startup_event():
    """Initialize database on startup"""
    logger.info("🚀 Starting BMI Chat API - Simplified")
    await db.initialize()
    logger.info("✅ Application started successfully")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("🛑 Shutting down BMI Chat API")
    await db.close()

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "version": "2.0.0", "database": "postgresql+pgvector"}

@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(
    request: ChatRequest,
    tenant = Depends(get_current_tenant)
):
    """Chat endpoint with document context"""
    try:
        logger.info(f"💬 Chat request from tenant {tenant['name']}: {request.message[:50]}...")
        
        response = await chat_service.chat(
            tenant_id=tenant["id"],
            message=request.message,
            session_id=request.session_id,
            use_history=request.use_history,
            max_context_chunks=request.max_context_chunks
        )
        
        logger.info(f"✅ Chat response generated with {response['context_used']} context chunks")
        return response
        
    except Exception as e:
        logger.error(f"❌ Chat error: {e}")
        raise HTTPException(status_code=500, detail=f"Chat error: {str(e)}")

@app.post("/api/documents", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    tenant = Depends(get_current_tenant)
):
    """Upload and process a document"""
    try:
        logger.info(f"📄 Document upload from tenant {tenant['name']}: {file.filename}")
        
        # Read file content
        file_content = await file.read()
        
        # Extract text based on file type
        if file.filename.lower().endswith('.pdf'):
            text_content = extract_pdf_text(file_content)
        elif file.filename.lower().endswith(('.txt', '.md')):
            text_content = file_content.decode('utf-8')
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type. Only PDF and TXT files are supported.")
        
        if not text_content.strip():
            raise HTTPException(status_code=400, detail="No text content found in the file")
        
        # Process document
        document_id = await chat_service.process_document(
            tenant_id=tenant["id"],
            filename=file.filename,
            original_filename=file.filename,
            content=text_content,
            file_size=len(file_content)
        )
        
        # Count chunks
        chunks = chat_service.split_text(text_content)
        
        logger.info(f"✅ Document processed: {document_id}")
        
        return DocumentUploadResponse(
            document_id=document_id,
            filename=file.filename,
            chunks_created=len(chunks),
            message=f"Document '{file.filename}' uploaded and processed successfully"
        )
        
    except Exception as e:
        logger.error(f"❌ Document upload error: {e}")
        raise HTTPException(status_code=500, detail=f"Document upload error: {str(e)}")

@app.get("/api/documents")
async def list_documents(tenant = Depends(get_current_tenant)):
    """List documents for the current tenant"""
    try:
        # This would require a new database method
        # For now, return a simple response
        return {"message": "Document listing not implemented yet"}
    except Exception as e:
        logger.error(f"❌ Document listing error: {e}")
        raise HTTPException(status_code=500, detail=f"Document listing error: {str(e)}")

def extract_pdf_text(pdf_content: bytes) -> str:
    """Extract text from PDF content"""
    try:
        pdf_file = io.BytesIO(pdf_content)
        pdf_reader = PyPDF2.PdfReader(pdf_file)
        
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        
        return text.strip()
        
    except Exception as e:
        logger.error(f"❌ PDF extraction error: {e}")
        raise HTTPException(status_code=400, detail="Failed to extract text from PDF")

if __name__ == "__main__":
    uvicorn.run(
        "app.simple_main:app",
        host="127.0.0.1",
        port=3007,  # Use a different port
        reload=True,
        log_level="info"
    )
