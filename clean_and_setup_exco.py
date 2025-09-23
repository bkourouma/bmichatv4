#!/usr/bin/env python3
"""
Script to clean all documents and embeddings, then add Exco ECA document
"""

import asyncio
import sys
import os
import requests
import json
from pathlib import Path
from typing import Optional

# Add the project root to the path
sys.path.append(str(Path(__file__).parent))

from app.core.database import get_db
from app.services.vector_service import VectorService
from app.services.document_service import DocumentService
from app.services.tenant_service import tenant_service
from app.models import Document, Tenant
from sqlalchemy import select, delete
from loguru import logger

class ExcoSetupManager:
    def __init__(self):
        self.vector_service = VectorService()
        self.document_service = DocumentService()
        self.api_base = "http://localhost:3006"
        
    async def step1_clean_all_documents(self):
        """Step 1: Delete all documents and clean ChromaDB"""
        logger.info("🧹 Step 1: Cleaning all documents and embeddings...")
        
        async for db in get_db():
            try:
                # Initialize vector service
                await self.vector_service.initialize()
                
                # 1. Get all documents
                result = await db.execute(select(Document))
                documents = result.scalars().all()
                
                logger.info(f"Found {len(documents)} documents to delete")
                
                # 2. Delete from vector database first
                for doc in documents:
                    try:
                        await self.vector_service.delete_document(doc.id, tenant_id=doc.tenant_id)
                        logger.info(f"✅ Deleted vectors for: {doc.original_filename}")
                    except Exception as e:
                        logger.warning(f"⚠️ Error deleting vectors for {doc.id}: {e}")
                
                # 3. Clean all collections
                try:
                    collections = self.vector_service.client.list_collections()
                    for collection in collections:
                        try:
                            self.vector_service.client.delete_collection(collection.name)
                            logger.info(f"✅ Deleted collection: {collection.name}")
                        except Exception as e:
                            logger.warning(f"⚠️ Error deleting collection {collection.name}: {e}")
                except Exception as e:
                    logger.warning(f"⚠️ Error listing/deleting collections: {e}")
                
                # 4. Delete document chunks from database
                from app.models.document import DocumentChunk
                await db.execute(delete(DocumentChunk))
                
                # 5. Delete documents from database
                await db.execute(delete(Document))
                
                # 6. Delete physical files
                upload_dir = Path("data/uploads")
                if upload_dir.exists():
                    for file_path in upload_dir.glob("*"):
                        if file_path.is_file():
                            file_path.unlink()
                            logger.info(f"✅ Deleted file: {file_path.name}")
                
                await db.commit()
                logger.info("✅ Step 1 completed: All documents and embeddings cleaned")
                
            except Exception as e:
                logger.error(f"❌ Error in step 1: {e}")
                await db.rollback()
                raise
            finally:
                await db.close()
                break
    
    async def step2_find_exco_tenant(self) -> Optional[str]:
        """Step 2: Find Exco ECA tenant ID"""
        logger.info("🔍 Step 2: Finding Exco ECA tenant...")

        async for db in get_db():
            try:
                # Search for Exco tenant by name or slug
                result = await db.execute(
                    select(Tenant).where(
                        (Tenant.name.ilike('%exco%')) |
                        (Tenant.slug.ilike('%exco%'))
                    )
                )
                tenants = result.scalars().all()

                if tenants:
                    tenant = tenants[0]  # Take the first match
                    logger.info(f"✅ Found Exco tenant: {tenant.name} (ID: {tenant.id})")
                    tenant_id = tenant.id
                    await db.close()
                    return tenant_id
                else:
                    logger.warning("⚠️ No Exco tenant found, creating one...")
                    # Create Exco tenant
                    tenant = await tenant_service.create_tenant(
                        name="Exco ECA",
                        contact_email="contact@exco-eca.ci",
                        db_session=db,
                        slug="exco-eca",
                        contact_name="Exco ECA Admin"
                    )
                    logger.info(f"✅ Created Exco tenant: {tenant.name} (ID: {tenant.id})")
                    tenant_id = tenant.id
                    await db.close()
                    return tenant_id

            except Exception as e:
                logger.error(f"❌ Error finding/creating Exco tenant: {e}")
                await db.close()
                raise
    
    async def step3_add_document(self, tenant_id: str) -> Optional[str]:
        """Step 3: Add the Exco ECA document"""
        logger.info("📄 Step 3: Adding Exco ECA document...")

        # Check if document exists
        doc_path = Path("docs/Exco ECA – Présentation Générale et Analyse Approfondie.pdf")
        if not doc_path.exists():
            logger.error(f"❌ Document not found: {doc_path}")
            return None

        async for db in get_db():
            try:
                # Read the document
                with open(doc_path, 'rb') as f:
                    file_content = f.read()

                logger.info(f"📖 Read document: {doc_path.name} ({len(file_content)} bytes)")

                # Upload document
                document = await self.document_service.upload_document(
                    file_content=file_content,
                    filename=doc_path.name,
                    db_session=db,
                    keywords="Exco ECA, audit, expertise comptable, Côte d'Ivoire, Abidjan",
                    tenant_id=tenant_id
                )

                logger.info(f"✅ Document uploaded: {document.id}")
                document_id = document.id
                await db.close()
                return document_id

            except Exception as e:
                logger.error(f"❌ Error uploading document: {e}")
                await db.close()
                raise
    
    async def step4_verify_document(self, document_id: str, tenant_id: str):
        """Step 4: Verify document was processed and embeddings created"""
        logger.info("🔍 Step 4: Verifying document processing...")

        # Wait a bit for processing
        await asyncio.sleep(5)

        async for db in get_db():
            try:
                # Check document status
                document = await db.get(Document, document_id)
                if not document:
                    logger.error("❌ Document not found in database")
                    await db.close()
                    return False

                logger.info(f"📊 Document status: {document.status}")
                logger.info(f"📊 Chunk count: {document.chunk_count}")

                # Check vector database
                await self.vector_service.initialize()

                # Get tenant collection
                collection = await self.vector_service.get_tenant_collection(tenant_id)

                # Check if chunks exist
                results = collection.get(where={"document_id": document_id})
                chunk_count = len(results["ids"]) if results["ids"] else 0

                logger.info(f"📊 Vector chunks: {chunk_count}")

                await db.close()

                if chunk_count > 0:
                    logger.info("✅ Document successfully processed and embedded")
                    return True
                else:
                    logger.warning("⚠️ No embeddings found, document may still be processing")
                    return False

            except Exception as e:
                logger.error(f"❌ Error verifying document: {e}")
                await db.close()
                return False
    
    def step5_test_chat_api(self, tenant_id: str):
        """Step 5: Test chat API with Exco ECA question"""
        logger.info("🧪 Step 5: Testing chat API...")

        # Test question about Exco ECA
        test_question = "Quand a été fondé Exco ECA et où est-il basé?"

        # First, get the tenant API key
        async def get_tenant_api_key():
            async for db in get_db():
                try:
                    result = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
                    tenant = result.scalar_one_or_none()
                    if tenant:
                        api_key = tenant.api_key
                        await db.close()
                        return api_key
                    await db.close()
                    return None
                except Exception as e:
                    await db.close()
                    raise

        # Get API key
        import asyncio
        api_key = asyncio.run(get_tenant_api_key())

        if not api_key:
            logger.error("❌ Could not get tenant API key")
            return False

        url = f"{self.api_base}/api/chat"
        payload = {
            "message": test_question,
            "tenant_id": tenant_id,
            "use_history": True,
            "max_context_chunks": 5
        }

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }

        try:
            logger.info(f"🔍 Testing question: {test_question}")
            logger.info(f"🔑 Using tenant API key: {api_key[:20]}...")
            response = requests.post(url, json=payload, headers=headers, timeout=60)

            if response.status_code == 200:
                data = response.json()
                logger.info("✅ Chat API test successful!")
                logger.info(f"📝 Response: {data['message'][:200]}...")
                logger.info(f"📊 Sources found: {len(data['sources'])}")
                logger.info(f"📊 Context used: {data['context_used']}")
                logger.info(f"⏱️ Response time: {data['response_time_ms']}ms")

                if data['context_used'] > 0:
                    logger.info("🎉 SUCCESS: Context retrieval is working!")
                    return True
                else:
                    logger.warning("⚠️ No context retrieved - there may be an issue")
                    return False
            else:
                logger.error(f"❌ Chat API error: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return False

        except Exception as e:
            logger.error(f"❌ Error testing chat API: {e}")
            return False

async def main():
    """Main execution function"""
    logger.info("🚀 Starting Exco ECA setup process...")
    
    manager = ExcoSetupManager()
    
    try:
        # Step 1: Clean everything
        await manager.step1_clean_all_documents()
        
        # Step 2: Find/create Exco tenant
        tenant_id = await manager.step2_find_exco_tenant()
        if not tenant_id:
            logger.error("❌ Failed to get Exco tenant ID")
            return
        
        # Step 3: Add document
        document_id = await manager.step3_add_document(tenant_id)
        if not document_id:
            logger.error("❌ Failed to add document")
            return
        
        # Step 4: Verify processing (with retries)
        for attempt in range(3):
            logger.info(f"🔄 Verification attempt {attempt + 1}/3...")
            if await manager.step4_verify_document(document_id, tenant_id):
                break
            if attempt < 2:
                logger.info("⏳ Waiting 10 seconds for processing...")
                await asyncio.sleep(10)
        
        # Step 5: Test chat API
        success = manager.step5_test_chat_api(tenant_id)
        
        if success:
            logger.info("🎉 All steps completed successfully!")
            logger.info(f"📋 Tenant ID: {tenant_id}")
            logger.info(f"📋 Document ID: {document_id}")
        else:
            logger.warning("⚠️ Setup completed but chat test failed")
            
    except Exception as e:
        logger.error(f"❌ Setup failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
