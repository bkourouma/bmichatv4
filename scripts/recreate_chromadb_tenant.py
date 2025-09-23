#!/usr/bin/env python3
"""
Script pour recréer complètement la collection ChromaDB avec isolation par tenant.
"""

import asyncio
import sys
from pathlib import Path

# Ajouter le répertoire parent au path pour importer les modules de l'app
sys.path.append(str(Path(__file__).parent.parent))

from app.services.vector_service import VectorService
from app.services.embedding_service import EmbeddingService
from app.core.database import get_db
from app.models import Document, DocumentChunk
from sqlalchemy import select
from loguru import logger


async def recreate_chromadb_tenant():
    """Recrée complètement la collection ChromaDB avec isolation par tenant."""
    
    try:
        # Initialiser les services
        vector_service = VectorService()
        embedding_service = EmbeddingService()
        
        logger.info("🔄 Recréation complète de ChromaDB avec isolation par tenant...")
        
        # 1. Supprimer toutes les collections existantes
        logger.info("\n🗑️ Suppression des collections existantes...")
        
        try:
            await vector_service.initialize()
            
            # Supprimer la collection par défaut
            try:
                all_results = vector_service.collection.get()
                if all_results["ids"]:
                    vector_service.collection.delete(ids=all_results["ids"])
                    logger.info(f"✅ Supprimé {len(all_results['ids'])} documents de la collection par défaut")
                
                vector_service.client.delete_collection("bmi_documents")
                logger.info("✅ Collection par défaut supprimée")
            except Exception as e:
                logger.warning(f"⚠️ Erreur lors de la suppression de la collection par défaut: {str(e)}")
            
            # Supprimer les collections par tenant
            collections = vector_service.client.list_collections()
            for collection in collections:
                if collection.name.startswith("tenant_"):
                    try:
                        vector_service.client.delete_collection(collection.name)
                        logger.info(f"✅ Collection tenant supprimée: {collection.name}")
                    except Exception as e:
                        logger.warning(f"⚠️ Erreur lors de la suppression de {collection.name}: {str(e)}")
            
        except Exception as e:
            logger.warning(f"⚠️ Erreur lors de la suppression: {str(e)}")
        
        # 2. Récupérer tous les documents de la base de données groupés par tenant
        logger.info("\n📚 Récupération des documents par tenant...")
        
        documents_by_tenant = {}
        
        async for db_session in get_db():
            # Récupérer tous les documents traités
            stmt = select(Document).where(Document.status == "PROCESSED")
            result = await db_session.execute(stmt)
            documents = result.scalars().all()
            
            logger.info(f"📄 {len(documents)} documents traités trouvés")
            
            for document in documents:
                # Récupérer les chunks du document
                stmt = select(DocumentChunk).where(DocumentChunk.document_id == document.id)
                result = await db_session.execute(stmt)
                chunks = result.scalars().all()
                
                if chunks:
                    tenant_id = document.tenant_id
                    if tenant_id not in documents_by_tenant:
                        documents_by_tenant[tenant_id] = []
                    
                    documents_by_tenant[tenant_id].append({
                        "document": document,
                        "chunks": chunks
                    })
                    logger.info(f"  - {document.original_filename}: {len(chunks)} chunks (tenant: {tenant_id})")
        
        # 3. Traiter chaque tenant
        logger.info(f"\n🧠 Traitement de {len(documents_by_tenant)} tenants...")
        
        total_chunks_processed = 0
        
        for tenant_id, documents in documents_by_tenant.items():
            logger.info(f"\n🏢 Traitement du tenant: {tenant_id}")
            logger.info(f"📄 {len(documents)} documents à traiter")
            
            # Traiter chaque document du tenant
            for doc_info in documents:
                document = doc_info["document"]
                chunks = doc_info["chunks"]
                
                logger.info(f"\n📄 Traitement de {document.original_filename} ({len(chunks)} chunks)")
                
                # Extraire les contenus
                contents = [chunk.content for chunk in chunks]
                
                # Générer les embeddings
                logger.info("  🧠 Génération des embeddings...")
                embeddings = await embedding_service.generate_embeddings(contents)
                
                if not embeddings:
                    logger.error(f"  ❌ Échec de la génération des embeddings pour {document.original_filename}")
                    continue
                
                logger.info(f"  ✅ {len(embeddings)} embeddings générés")
                
                # Préparer les métadonnées avec tenant_id
                metadata_list = []
                for i, chunk in enumerate(chunks):
                    metadata = {
                        "document_id": document.id,
                        "chunk_index": i,
                        "filename": document.original_filename,
                        "file_type": document.file_type.value,
                        "chunk_length": len(chunk.content),
                        "created_at": chunk.created_at.isoformat() if chunk.created_at else None,
                        "keywords": document.keywords or "",
                        "chunk_type": "regular",
                        "has_questions": False,
                        "has_answers": False,
                        "confidence_score": 1.0,
                        "word_count": len(chunk.content.split()),
                        "tenant_id": tenant_id  # Ajouter le tenant_id
                    }
                    metadata_list.append(metadata)
                
                # Ajouter à la collection du tenant
                try:
                    await vector_service.add_document_chunks(
                        document_id=document.id,
                        chunks=contents,
                        embeddings=embeddings,
                        metadata=metadata_list,
                        tenant_id=tenant_id  # Spécifier le tenant_id
                    )
                    logger.info(f"  ✅ Embeddings ajoutés pour {document.original_filename} (tenant: {tenant_id})")
                    total_chunks_processed += len(chunks)
                    
                except Exception as e:
                    logger.error(f"  ❌ Erreur lors de l'ajout des embeddings: {str(e)}")
        
        # 4. Vérifier les collections
        logger.info("\n🔍 Vérification des collections...")
        
        try:
            collections = vector_service.client.list_collections()
            logger.info(f"📊 Nombre total de collections: {len(collections)}")
            
            for collection in collections:
                count = collection.count()
                logger.info(f"  - {collection.name}: {count} documents")
                
                # Vérifier spécifiquement la collection du tenant test
                if collection.name == "tenant_a16f0313-4b24-4016-a75b-326207569a02":
                    logger.info(f"  ✅ Collection tenant test trouvée avec {count} documents")
                    
                    # Vérifier les chunks ECA
                    if count > 0:
                        results = collection.get()
                        if results["ids"]:
                            logger.info(f"  ✅ {len(results['ids'])} chunks dans la collection tenant")
                            
                            # Vérifier les embeddings
                            if "embeddings" in results and results["embeddings"]:
                                valid_embeddings = sum(1 for emb in results["embeddings"] if emb is not None and len(emb) > 0)
                                logger.info(f"  ✅ {valid_embeddings} embeddings valides")
                            else:
                                logger.warning("  ⚠️ Pas d'embeddings trouvés")
                
        except Exception as e:
            logger.error(f"❌ Erreur lors de la vérification: {str(e)}")
        
        logger.info(f"\n🎉 Recréation terminée! {total_chunks_processed} chunks traités au total.")
        return True
        
    except Exception as e:
        logger.error(f"❌ Erreur lors de la recréation: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return False


if __name__ == "__main__":
    logger.info("🚀 Début de la recréation de ChromaDB avec isolation par tenant...")
    
    success = asyncio.run(recreate_chromadb_tenant())
    
    if success:
        logger.info("✅ Recréation terminée avec succès")
    else:
        logger.error("❌ Échec de la recréation")
        sys.exit(1)
