from sqlalchemy.orm import Session
from typing import List, Dict, Any
import json
import logging
import numpy as np

from app import models
from app.services.embedding_service import embedding_provider
from app.services.llm_service import grok_service

logger = logging.getLogger(__name__)


def index_patient_data(db: Session, patient_id: str, force: bool = False):
    """
    Build/update embedding index for a specific patient's clinical history,
    documents, and prescriptions.

    Parameters
    ----------
    force : bool
        When True, deletes and re-indexes all records.
        When False (default), skips indexing if embeddings already exist —
        avoiding expensive re-indexing on every RAG query.
    """
    existing_count = (
        db.query(models.Embedding)
        .filter(models.Embedding.patient_id == patient_id)
        .count()
    )
    if existing_count > 0 and not force:
        return  # Already indexed — skip

    # Clear existing embeddings for this patient
    db.query(models.Embedding).filter(models.Embedding.patient_id == patient_id).delete()
    db.commit()

    embeddings_to_add = []

    # 1. Clinical Histories
    histories = (
        db.query(models.ClinicalHistory)
        .filter(models.ClinicalHistory.patient_id == patient_id)
        .all()
    )
    for hist in histories:
        try:
            content_text = f"Clinical History Visit {hist.visit_id}: " + json.dumps(hist.history_json)
            emb_vector = embedding_provider.embed(content_text)
            embeddings_to_add.append(models.Embedding(
                patient_id=patient_id,
                visit_id=hist.visit_id,
                source_type="CLINICAL_HISTORY",
                content=content_text,
                embedding=emb_vector
            ))
        except Exception as e:
            logger.warning(f"Failed to embed clinical history {hist.visit_id}: {e}")

    # 2. Documents
    documents = (
        db.query(models.Document)
        .filter(models.Document.patient_id == patient_id)
        .all()
    )
    for doc in documents:
        try:
            content_text = (
                f"Document {doc.document_id} ({doc.document_type}, "
                f"Date: {doc.document_date}): "
                f"Raw: {doc.raw_text or ''} "
                f"Structured: {json.dumps(doc.structured_data or {})}"
            )
            emb_vector = embedding_provider.embed(content_text)
            embeddings_to_add.append(models.Embedding(
                patient_id=patient_id,
                visit_id=doc.visit_id,
                document_id=doc.document_id,
                source_type=f"DOCUMENT_{doc.document_type}",
                content=content_text,
                embedding=emb_vector
            ))
        except Exception as e:
            logger.warning(f"Failed to embed document {doc.document_id}: {e}")

    # 3. Prescriptions
    prescriptions = (
        db.query(models.Prescription)
        .filter(models.Prescription.patient_id == patient_id)
        .all()
    )
    for rx in prescriptions:
        try:
            items_str = ", ".join([
                f"{item.medicine_name} {item.dose} {item.frequency} ({item.duration})"
                for item in rx.items
            ])
            content_text = (
                f"Prescription {rx.prescription_id} Visit {rx.visit_id}: "
                f"Status: {rx.status}. Items: {items_str}"
            )
            emb_vector = embedding_provider.embed(content_text)
            embeddings_to_add.append(models.Embedding(
                patient_id=patient_id,
                visit_id=rx.visit_id,
                source_type="PRESCRIPTION",
                content=content_text,
                embedding=emb_vector
            ))
        except Exception as e:
            logger.warning(f"Failed to embed prescription {rx.prescription_id}: {e}")

    if embeddings_to_add:
        db.bulk_save_objects(embeddings_to_add)
        db.commit()
        logger.info(f"Indexed {len(embeddings_to_add)} records for patient_id={patient_id}")


def search_patient_records(db: Session, patient_id: str, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
    """
    Perform STRICT patient-isolated retrieval.
    WHERE patient_id = :patient_id is MANDATORY.
    """
    # Index if not yet indexed for this patient (no-op on subsequent calls)
    index_patient_data(db, patient_id)

    records = db.query(models.Embedding).filter(models.Embedding.patient_id == patient_id).all()
    if not records:
        return []

    # Embed the query for cosine similarity
    try:
        query_vector = embedding_provider.embed(query)
        q_vec = np.array(query_vector, dtype=np.float32)
        q_norm = float(np.linalg.norm(q_vec))
    except Exception as e:
        logger.warning(f"Query embedding failed: {e}. Using keyword fallback.")
        q_vec = None
        q_norm = 0.0

    scored_records = []
    for rec in records:
        try:
            if q_vec is not None and rec.embedding is not None and q_norm > 0:
                r_vec = np.array(rec.embedding, dtype=np.float32)
                r_norm = float(np.linalg.norm(r_vec))
                similarity = float(np.dot(q_vec, r_vec) / (q_norm * r_norm)) if r_norm > 0 else 0.0
            else:
                # Full-text keyword fallback
                similarity = (
                    1.0 if any(word in rec.content.lower() for word in query.lower().split())
                    else 0.0
                )
        except Exception:
            similarity = 0.0

        scored_records.append({
            "source_id": rec.document_id or rec.visit_id or f"EMB-{rec.id}",
            "source_type": rec.source_type,
            "document_date": str(rec.visit_id or rec.patient_id),
            "content": rec.content,
            "score": similarity,
        })

    scored_records.sort(key=lambda x: x["score"], reverse=True)
    return scored_records[:top_k]


def query_patient_rag(db: Session, patient_id: str, query: str) -> Dict[str, Any]:
    """
    Full patient-isolated RAG pipeline:
    1. Isolate retrieval by patient_id
    2. Retrieve top-k chunks
    3. Generate grounded answer via LLM
    """
    try:
        retrieved_chunks = search_patient_records(db, patient_id, query, top_k=5)
        rag_result = grok_service.rag_answer_query(query, retrieved_chunks)
        rag_result["patient_id"] = patient_id
        rag_result["query"] = query
        return rag_result
    except Exception as e:
        logger.error(f"RAG query failed for patient {patient_id}: {e}")
        return {
            "patient_id": patient_id,
            "query": query,
            "answer": (
                "Unable to retrieve records at this time. "
                "Please try again or contact staff for assistance."
            ),
            "grounded": False,
            "sources": [],
        }
