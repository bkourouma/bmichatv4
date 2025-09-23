# Chat360 - Multi-Tenant Document-Based Chatbot System

## 📋 Project Overview

Chat360 is a sophisticated multi-tenant, embeddable document-based chatbot system that enables multiple organizations to integrate AI-powered document chat functionality into their websites. The system provides complete data isolation, custom configuration, and usage limits while sharing a single application instance.

### Key Features

- **Multi-Tenant Architecture**: Complete data isolation with API key authentication
- **Document Processing**: Support for PDF, DOCX, TXT, and Markdown files
- **RAG Pipeline**: Retrieval Augmented Generation with vector embeddings
- **Embeddable Widget**: Vanilla JavaScript widget for easy website integration
- **Real-time Analytics**: Comprehensive usage tracking and performance metrics
- **Scalable Design**: Single instance serves multiple organizations
- **Production Ready**: Docker deployment with Nginx and SSL support

### Use Cases

- Customer support chatbots with document knowledge bases
- Internal company knowledge management systems
- Educational platforms with AI-powered tutoring
- E-commerce product information assistants
- Legal and compliance document Q&A systems

## 🏗️ Architecture

### System Components

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │    Backend      │    │    Widget       │
│   (React)       │◄──►│   (FastAPI)     │◄──►│  (Vanilla JS)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   SQLite DB     │    │   ChromaDB      │    │   OpenAI API    │
│   (Metadata)    │    │   (Vectors)     │    │   (GPT-4o)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### Multi-Tenant Isolation

- **Database Level**: Tenant ID-based row-level isolation
- **Vector Database**: Separate collections per tenant
- **File Storage**: Tenant-specific upload directories
- **API Authentication**: API key-based tenant identification
- **Resource Limits**: Per-tenant quotas and usage tracking

## 🗄️ Database Schema

### Core Tables

#### 1. Tenants Table
```sql
CREATE TABLE tenants (
    id VARCHAR PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    contact_email VARCHAR(255) NOT NULL,
    contact_name VARCHAR(255),
    phone VARCHAR(50),
    website VARCHAR(255),
    status VARCHAR(20) DEFAULT 'trial',
    plan VARCHAR(20) DEFAULT 'free',
    trial_ends_at DATETIME,
    subscription_ends_at DATETIME,
    api_key VARCHAR(255) UNIQUE NOT NULL,
    api_key_last_used DATETIME,
    settings JSON,
    max_documents INTEGER DEFAULT 100,
    max_users INTEGER DEFAULT 1000,
    max_storage_mb INTEGER DEFAULT 1000,
    document_count INTEGER DEFAULT 0,
    user_count INTEGER DEFAULT 0,
    storage_used_mb INTEGER DEFAULT 0,
    total_messages INTEGER DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    is_trial BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

#### 2. Users Table
```sql
CREATE TABLE users (
    id VARCHAR PRIMARY KEY,
    tenant_id VARCHAR NOT NULL,
    session_id VARCHAR(255) NOT NULL,
    user_agent TEXT,
    ip_address VARCHAR(45),
    preferred_language VARCHAR(10) DEFAULT 'fr',
    timezone VARCHAR(50),
    first_visit DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_activity DATETIME DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    total_messages INTEGER DEFAULT 0,
    total_sessions INTEGER DEFAULT 1,
    widget_position VARCHAR(10) DEFAULT 'right',
    widget_theme VARCHAR(20) DEFAULT 'light',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tenant_id) REFERENCES tenants(id)
);
```

#### 3. Documents Table
```sql
CREATE TABLE documents (
    id VARCHAR PRIMARY KEY,
    tenant_id VARCHAR NOT NULL,
    filename VARCHAR(255) NOT NULL,
    original_filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    file_type VARCHAR(10) NOT NULL,
    file_size INTEGER NOT NULL,
    mime_type VARCHAR(100),
    status VARCHAR(20) DEFAULT 'uploaded',
    processing_started_at DATETIME,
    processing_completed_at DATETIME,
    processing_error TEXT,
    total_pages INTEGER,
    total_words INTEGER,
    total_characters INTEGER,
    language VARCHAR(10) DEFAULT 'fr',
    chunk_count INTEGER DEFAULT 0,
    chunk_size INTEGER,
    chunk_overlap INTEGER,
    embedding_model VARCHAR(100),
    vector_count INTEGER DEFAULT 0,
    title VARCHAR(500),
    author VARCHAR(255),
    subject VARCHAR(500),
    keywords TEXT,
    query_count INTEGER DEFAULT 0,
    last_queried DATETIME,
    is_active BOOLEAN DEFAULT TRUE,
    is_public BOOLEAN DEFAULT TRUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tenant_id) REFERENCES tenants(id)
);
```

#### 4. Document Chunks Table
```sql
CREATE TABLE document_chunks (
    id VARCHAR PRIMARY KEY,
    tenant_id VARCHAR NOT NULL,
    document_id VARCHAR NOT NULL,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    content_length INTEGER NOT NULL,
    start_page INTEGER,
    end_page INTEGER,
    start_char INTEGER,
    end_char INTEGER,
    vector_id VARCHAR,
    embedding_model VARCHAR(100),
    retrieval_count INTEGER DEFAULT 0,
    last_retrieved DATETIME,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tenant_id) REFERENCES tenants(id),
    FOREIGN KEY (document_id) REFERENCES documents(id)
);
```

#### 5. Chat Sessions Table
```sql
CREATE TABLE chat_sessions (
    id VARCHAR PRIMARY KEY,
    tenant_id VARCHAR NOT NULL,
    user_id VARCHAR NOT NULL,
    session_name VARCHAR(255),
    status VARCHAR(20) DEFAULT 'active',
    started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    last_message_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    ended_at DATETIME,
    message_count INTEGER DEFAULT 0,
    total_tokens_used INTEGER DEFAULT 0,
    total_cost FLOAT DEFAULT 0.0,
    model_name VARCHAR(100),
    temperature FLOAT,
    max_tokens INTEGER,
    is_widget_session BOOLEAN DEFAULT FALSE,
    widget_position VARCHAR(10),
    widget_theme VARCHAR(20),
    context_documents TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (tenant_id) REFERENCES tenants(id),
    FOREIGN KEY (user_id) REFERENCES users(id)
);
```

#### 6. Chat Messages Table
```sql
CREATE TABLE chat_messages (
    id VARCHAR PRIMARY KEY,
    session_id VARCHAR NOT NULL,
    role VARCHAR(10) NOT NULL,
    content TEXT NOT NULL,
    message_index INTEGER NOT NULL,
    model_name VARCHAR(100),
    tokens_used INTEGER,
    cost FLOAT,
    response_time_ms INTEGER,
    retrieved_chunks TEXT,
    source_documents TEXT,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    edited_at DATETIME,
    is_edited BOOLEAN DEFAULT FALSE,
    user_rating INTEGER,
    user_feedback TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES chat_sessions(id)
);
```

#### 7. Analytics Tables

##### Daily Analytics
```sql
CREATE TABLE daily_analytics (
    id VARCHAR PRIMARY KEY,
    date DATE UNIQUE NOT NULL,
    total_users INTEGER DEFAULT 0,
    new_users INTEGER DEFAULT 0,
    active_users INTEGER DEFAULT 0,
    returning_users INTEGER DEFAULT 0,
    total_sessions INTEGER DEFAULT 0,
    widget_sessions INTEGER DEFAULT 0,
    average_session_duration FLOAT DEFAULT 0.0,
    total_messages INTEGER DEFAULT 0,
    user_messages INTEGER DEFAULT 0,
    assistant_messages INTEGER DEFAULT 0,
    average_messages_per_session FLOAT DEFAULT 0.0,
    documents_uploaded INTEGER DEFAULT 0,
    documents_processed INTEGER DEFAULT 0,
    documents_failed INTEGER DEFAULT 0,
    total_document_size_mb FLOAT DEFAULT 0.0,
    total_tokens_used INTEGER DEFAULT 0,
    total_ai_cost FLOAT DEFAULT 0.0,
    average_response_time_ms FLOAT DEFAULT 0.0,
    total_queries INTEGER DEFAULT 0,
    successful_queries INTEGER DEFAULT 0,
    failed_queries INTEGER DEFAULT 0,
    average_retrieval_count FLOAT DEFAULT 0.0,
    system_errors INTEGER DEFAULT 0,
    api_errors INTEGER DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

##### System Metrics
```sql
CREATE TABLE system_metrics (
    id VARCHAR PRIMARY KEY,
    recorded_at DATETIME NOT NULL,
    db_connection_count INTEGER,
    db_query_time_avg_ms FLOAT,
    db_size_mb FLOAT,
    vector_db_size_mb FLOAT,
    vector_collection_count INTEGER,
    vector_document_count INTEGER,
    api_requests_per_minute FLOAT,
    api_response_time_avg_ms FLOAT,
    api_error_rate FLOAT,
    memory_usage_mb FLOAT,
    cpu_usage_percent FLOAT,
    openai_requests_count INTEGER DEFAULT 0,
    openai_tokens_used INTEGER DEFAULT 0,
    openai_cost FLOAT DEFAULT 0.0,
    openai_avg_response_time_ms FLOAT,
    upload_dir_size_mb FLOAT,
    log_dir_size_mb FLOAT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
```

### Relationships

```
tenants (1) ──── (N) users
tenants (1) ──── (N) documents
tenants (1) ──── (N) chat_sessions
users (1) ──── (N) chat_sessions
documents (1) ──── (N) document_chunks
chat_sessions (1) ──── (N) chat_messages
```

## 🛠️ Tech Stack

### Backend Technologies

#### Core Framework
- **FastAPI** (v0.104.1) - Modern, fast web framework for building APIs
- **Python** (v3.11+) - Programming language
- **Uvicorn** (v0.24.0) - ASGI server for FastAPI

#### Database & Storage
- **SQLAlchemy** (v2.0.23) - SQL toolkit and ORM
- **SQLite** - Lightweight, serverless database
- **ChromaDB** (v0.4.0) - Vector database for embeddings
- **aiosqlite** (v0.19.0) - Async SQLite support

#### AI & ML
- **OpenAI** (v1.0.0) - GPT-4o integration
- **LangChain** (v0.1.0) - LLM application framework
- **LangChain-Chroma** (v0.1.0) - ChromaDB integration
- **LangChain-OpenAI** (v0.0.5) - OpenAI integration
- **LangChain-Community** (v0.0.20) - Community integrations

#### Document Processing
- **PyPDF** (v3.17.0) - PDF processing
- **python-docx** (v1.1.0) - DOCX processing
- **Markdown** (v3.5.0) - Markdown processing

#### Utilities & Dependencies
- **Pydantic** (v2.5.0) - Data validation
- **python-multipart** (v0.0.6) - File upload handling
- **httpx** (v0.25.0) - HTTP client
- **tenacity** (v8.2.0) - Retry logic
- **slowapi** (v0.1.9) - Rate limiting
- **python-jose** (v3.3.0) - JWT handling
- **passlib** (v1.7.4) - Password hashing
- **loguru** (v0.7.0) - Logging

### Frontend Technologies

#### Core Framework
- **React** (v18.2.0) - UI library
- **TypeScript** (v5.2.0) - Type-safe JavaScript
- **Vite** (v5.0.0) - Build tool and dev server

#### State Management & Data Fetching
- **Zustand** (v4.4.0) - State management
- **TanStack Query** (v5.8.0) - Data fetching and caching
- **Axios** (v1.6.0) - HTTP client

#### UI & Styling
- **Tailwind CSS** (v3.3.0) - Utility-first CSS framework
- **Headless UI** (v1.7.0) - Unstyled UI components
- **Lucide React** (v0.294.0) - Icon library
- **Framer Motion** (v10.16.0) - Animation library

#### Forms & Validation
- **React Hook Form** (v7.47.0) - Form handling
- **Zod** (v3.22.0) - Schema validation
- **Hookform Resolvers** (v3.3.0) - Form validation integration

#### Utilities
- **React Router DOM** (v6.20.0) - Client-side routing
- **React Hot Toast** (v2.4.0) - Toast notifications
- **React Markdown** (v9.0.0) - Markdown rendering
- **Date-fns** (v2.30.0) - Date manipulation
- **clsx** (v2.0.0) - Conditional classes
- **tailwind-merge** (v2.0.0) - Tailwind class merging

### Widget Technologies

#### Core
- **Vanilla JavaScript** - No framework dependencies
- **Vite** (v5.0.0) - Build tool
- **TypeScript** (v5.2.0) - Type safety

#### Dependencies
- **Marked** (v9.1.0) - Markdown parsing
- **Terser** (v5.24.0) - Code minification

### Development & Testing

#### Backend Testing
- **pytest** (v7.4.0) - Testing framework
- **pytest-asyncio** (v0.21.0) - Async testing
- **pytest-cov** (v4.1.0) - Coverage reporting
- **factory-boy** (v3.3.0) - Test data factories
- **faker** (v19.0.0) - Fake data generation

#### Frontend Testing
- **Vitest** (v0.34.0) - Unit testing
- **Testing Library** (v13.4.0) - Component testing
- **MSW** (v2.0.0) - API mocking

#### Code Quality
- **Black** (v23.0.0) - Code formatting
- **isort** (v5.12.0) - Import sorting
- **flake8** (v6.0.0) - Linting
- **mypy** (v1.5.0) - Type checking
- **ESLint** (v8.53.0) - JavaScript linting
- **Prettier** (v3.0.0) - Code formatting

### Deployment & Infrastructure

#### Containerization
- **Docker** - Containerization
- **Docker Compose** - Multi-container orchestration

#### Web Server & Proxy
- **Nginx** - Reverse proxy and static file serving
- **SSL/TLS** - HTTPS encryption

#### Monitoring & Logging
- **Health Checks** - Application health monitoring
- **Structured Logging** - Comprehensive logging system
- **Analytics** - Usage tracking and metrics

### Development Environment

#### Package Management
- **Poetry** - Python dependency management
- **npm** - Node.js package management

#### Version Control
- **Git** - Source control
- **GitHub** - Repository hosting

#### Environment Management
- **Environment Variables** - Configuration management
- **Dotenv** - Environment file loading

## 🚀 Deployment Architecture

### Production Setup
```
Internet
    │
    ▼
┌─────────────┐
│   Nginx     │ (SSL Termination, Load Balancing)
│  (Port 80/443) │
└─────────────┘
    │
    ▼
┌─────────────┐    ┌─────────────┐
│  Frontend   │    │   Backend   │
│ (Port 8099) │    │ (Port 3006) │
└─────────────┘    └─────────────┘
    │                   │
    └───────────────────┘
                        │
                        ▼
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   SQLite    │    │  ChromaDB   │    │  OpenAI API │
│ (Metadata)  │    │ (Vectors)   │    │  (External) │
└─────────────┘    └─────────────┘    └─────────────┘
```

### Multi-Tenant Data Flow
1. **API Request** → Tenant identification via API key
2. **Data Isolation** → Tenant-specific database queries
3. **Vector Search** → Tenant-specific ChromaDB collections
4. **Response** → Tenant-isolated data returned

## 📊 Performance Characteristics

### Scalability
- **Horizontal**: Multiple backend instances behind Nginx
- **Vertical**: Resource limits per tenant
- **Database**: SQLite for metadata, ChromaDB for vectors
- **Caching**: In-memory caching for frequent queries

### Resource Usage
- **Memory**: ~512MB per backend instance
- **CPU**: 2-4 cores recommended
- **Storage**: Depends on document volume and vector data
- **Network**: Minimal for widget, moderate for admin interface

### Optimization Features
- **Async Processing**: Non-blocking document processing
- **Chunking**: Efficient document splitting for embeddings
- **Caching**: Query result caching
- **Rate Limiting**: Per-tenant API rate limits
- **Connection Pooling**: Database connection optimization

## 🔒 Security Features

### Authentication & Authorization
- **API Key Authentication** - Per-tenant API keys
- **Tenant Isolation** - Complete data separation
- **Rate Limiting** - Request throttling
- **Input Validation** - Comprehensive data validation

### Data Protection
- **HTTPS/SSL** - Encrypted communication
- **File Upload Validation** - Secure file handling
- **SQL Injection Prevention** - Parameterized queries
- **XSS Protection** - Content sanitization

### Privacy & Compliance
- **Data Isolation** - Tenant data never mixed
- **Audit Logging** - Comprehensive activity tracking
- **Data Retention** - Configurable retention policies
- **GDPR Compliance** - Data protection measures

This comprehensive system provides a robust, scalable, and secure foundation for multi-tenant document-based chatbot applications with enterprise-grade features and production-ready deployment capabilities.

