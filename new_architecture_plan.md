# 🚀 New Simplified Architecture: PostgreSQL + pgvector

## Overview
Replace the complex ChromaDB + SQLite setup with a single PostgreSQL database using the pgvector extension for embeddings.

## Architecture Changes

### 1. Database Schema (PostgreSQL)
```sql
-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Tenants table
CREATE TABLE tenants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    api_key VARCHAR(255) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Documents table
CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID REFERENCES tenants(id) ON DELETE CASCADE,
    filename VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    status VARCHAR(20) DEFAULT 'processed',
    created_at TIMESTAMP DEFAULT NOW()
);

-- Document chunks with embeddings
CREATE TABLE document_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID REFERENCES tenants(id) ON DELETE CASCADE,
    document_id UUID REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    embedding vector(1536), -- OpenAI ada-002 dimensions
    created_at TIMESTAMP DEFAULT NOW()
);

-- Create indexes for performance
CREATE INDEX idx_chunks_tenant_id ON document_chunks(tenant_id);
CREATE INDEX idx_chunks_document_id ON document_chunks(document_id);
CREATE INDEX idx_chunks_embedding ON document_chunks USING ivfflat (embedding vector_cosine_ops);

-- Chat sessions
CREATE TABLE chat_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID REFERENCES tenants(id) ON DELETE CASCADE,
    session_id VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Chat messages
CREATE TABLE chat_messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID REFERENCES chat_sessions(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL, -- 'user' or 'assistant'
    content TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);
```

### 2. Simplified Services

#### A. Database Service (PostgreSQL)
- Single connection pool
- Simple CRUD operations
- Native vector similarity search

#### B. Chat Service (Simplified)
- Direct PostgreSQL queries
- No complex abstraction layers
- Tenant isolation via WHERE clauses

#### C. Document Service (Simplified)
- Store documents directly in PostgreSQL
- Generate embeddings and store in same transaction
- No file system storage needed

### 3. API Endpoints (Simplified)

#### Chat Endpoint
```python
@app.post("/api/chat")
async def chat(request: ChatRequest, api_key: str = Header(...)):
    # 1. Validate API key and get tenant
    tenant = await get_tenant_by_api_key(api_key)
    
    # 2. Generate embedding for user question
    embedding = await generate_embedding(request.message)
    
    # 3. Search similar chunks (single SQL query)
    chunks = await search_similar_chunks(tenant.id, embedding, limit=5)
    
    # 4. Generate response with OpenAI
    response = await generate_ai_response(request.message, chunks)
    
    # 5. Save conversation
    await save_chat_message(tenant.id, request.session_id, request.message, response)
    
    return {"message": response, "sources": chunks}
```

#### Document Upload
```python
@app.post("/api/documents")
async def upload_document(file: UploadFile, api_key: str = Header(...)):
    # 1. Validate API key and get tenant
    tenant = await get_tenant_by_api_key(api_key)
    
    # 2. Extract text from file
    content = await extract_text(file)
    
    # 3. Create document record
    doc_id = await create_document(tenant.id, file.filename, content)
    
    # 4. Split into chunks and generate embeddings
    chunks = split_text(content)
    embeddings = await generate_embeddings(chunks)
    
    # 5. Store chunks with embeddings (single transaction)
    await store_chunks_with_embeddings(tenant.id, doc_id, chunks, embeddings)
    
    return {"document_id": doc_id, "chunks_created": len(chunks)}
```

### 4. Key Implementation Files

#### `app/database.py` - PostgreSQL Connection
```python
import asyncpg
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

DATABASE_URL = "postgresql+asyncpg://user:pass@localhost/bmichat"
engine = create_async_engine(DATABASE_URL)

async def get_db():
    async with AsyncSession(engine) as session:
        yield session
```

#### `app/services/simple_chat_service.py` - Core Logic
```python
class SimpleChatService:
    async def search_similar_chunks(self, tenant_id: str, embedding: List[float], limit: int = 5):
        query = """
        SELECT content, filename, 1 - (embedding <=> %s) as similarity
        FROM document_chunks dc
        JOIN documents d ON dc.document_id = d.id
        WHERE dc.tenant_id = %s
        ORDER BY embedding <=> %s
        LIMIT %s
        """
        # Execute with pgvector cosine similarity
        
    async def generate_response(self, question: str, context_chunks: List[str]):
        # Simple OpenAI API call with context
```

### 5. Migration Strategy

1. **Create new PostgreSQL database**
2. **Install pgvector extension**
3. **Create new simplified services**
4. **Migrate existing data** (if needed)
5. **Update frontend to use new API**
6. **Remove old ChromaDB/SQLite code**

### 6. Benefits of This Approach

✅ **Simpler**: Single database, fewer abstractions
✅ **More Reliable**: PostgreSQL ACID compliance
✅ **Better Performance**: Native SQL joins and vector search
✅ **Easier Debugging**: Standard SQL queries
✅ **Scalable**: PostgreSQL handles concurrency well
✅ **Tenant Isolation**: Simple WHERE clauses
✅ **Backup/Recovery**: Standard PostgreSQL tools

### 7. Required Dependencies

```bash
pip install asyncpg sqlalchemy[asyncio] pgvector-python openai
```

### 8. Docker Setup

```yaml
version: '3.8'
services:
  postgres:
    image: pgvector/pgvector:pg15
    environment:
      POSTGRES_DB: bmichat
      POSTGRES_USER: bmichat
      POSTGRES_PASSWORD: password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  app:
    build: .
    ports:
      - "3006:3006"
    depends_on:
      - postgres
    environment:
      DATABASE_URL: postgresql+asyncpg://bmichat:password@postgres/bmichat

volumes:
  postgres_data:
```

## Next Steps

1. **Set up PostgreSQL with pgvector**
2. **Create the new simplified services**
3. **Test with Exco ECA document**
4. **Migrate frontend to use new API**

This approach eliminates 90% of the current complexity while providing better reliability and performance.
