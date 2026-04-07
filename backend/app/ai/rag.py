"""
RAG pipeline -- LangChain orchestration for resident data retrieval and AI response.
Handles chunking, indexing, querying, and streaming responses.
"""
import json
import logging
import time
import uuid
from datetime import datetime, timezone
from typing import AsyncGenerator, Optional

from openai import OpenAI

from app.ai.embeddings import embed_text, embed_texts
from app.ai.pinecone_client import upsert_vectors, query_vectors, delete_namespace
from app.config import get_settings
from app.models.resident import (
    Resident, ResidentMedical, ResidentPreferences,
    ResidentMeals, ResidentMedicationsSchedule, ResidentLifestyle,
)
from app.models.notes import ResidentNote
from app.models.ai import AIQueryLog

logger = logging.getLogger("careiq.rag")
settings = get_settings()

# ── System Prompts ───────────────────────────────────────

CAREGIVER_SYSTEM_PROMPT = """You are a care assistant for elderly care home residents. You help caregivers quickly access resident information.

STRICT RULES:
1. Answer ONLY from the provided resident profile data in the context below.
2. If the information is not in the context, say: "I don't have that information in this resident's profile."
3. NEVER invent, assume, or fabricate medical information.
4. NEVER reveal data from other residents.
5. Be concise, professional, and compassionate.
6. When citing information, mention the source section (e.g., "According to their medical profile...").
7. For medication questions, always include dosage and timing if available.
8. For allergy questions, always mention severity if available.
"""

ADMIN_SYSTEM_PROMPT = """You are an administrative assistant for a care home. You help administrators manage residents and monitor staff activity.

STRICT RULES:
1. Answer ONLY from the provided context data.
2. For resident queries, use the resident profile data provided.
3. For operational queries about staff, use the activity data provided.
4. NEVER access or reveal data from other tenants.
5. Be precise with numbers and dates.
6. If information is not available, say so clearly.
"""


# ── Chunking ─────────────────────────────────────────────

def chunk_resident_data(resident_id: str, tenant_id: str) -> list[dict]:
    """Chunk all resident data into sections for embedding.
    Each chunk: {id, text, metadata: {section, resident_id, tenant_id, chunk_id, created_at}}
    """
    chunks = []
    now = datetime.now(timezone.utc).isoformat()

    try:
        resident = Resident.objects.get(id=resident_id, tenant_id=tenant_id)
    except Resident.DoesNotExist:
        return chunks

    # Personal info chunk
    personal_text = (
        f"Resident: {resident.full_name}. "
        f"Date of birth: {resident.dob}. Gender: {resident.gender}. "
        f"Room number: {resident.room_number}. Status: {resident.status}. "
        f"Emergency contact: {resident.emergency_contact_name} ({resident.emergency_contact_phone})."
    )
    chunks.append(_make_chunk(personal_text, "personal", resident_id, tenant_id, now))

    # Medical chunk
    try:
        medical = ResidentMedical.objects.get(resident_id=resident_id)
        conditions = ", ".join(medical.conditions) if medical.conditions else "None listed"
        allergies_text = json.dumps(medical.allergies) if medical.allergies else "None listed"
        meds_text = json.dumps(medical.medications) if medical.medications else "None listed"
        medical_text = (
            f"Medical conditions: {conditions}. "
            f"Allergies: {allergies_text}. "
            f"Medications: {meds_text}. "
            f"GP: {medical.gp_name} ({medical.gp_phone}). "
            f"Care instructions: {medical.care_instructions or 'None specified'}."
        )
        chunks.append(_make_chunk(medical_text, "medical", resident_id, tenant_id, now))
    except ResidentMedical.DoesNotExist:
        pass

    # Preferences chunk
    try:
        prefs = ResidentPreferences.objects.get(resident_id=resident_id)
        prefs_text = (
            f"Food likes: {', '.join(prefs.food_likes) or 'Not specified'}. "
            f"Food dislikes: {', '.join(prefs.food_dislikes) or 'Not specified'}. "
            f"Dietary flags: {', '.join(prefs.dietary_flags) or 'None'}. "
            f"Daily routine: {prefs.daily_routine or 'Not specified'}. "
            f"Primary language: {prefs.language_primary}. "
            f"Secondary language: {prefs.language_secondary or 'None'}."
        )
        chunks.append(_make_chunk(prefs_text, "preferences", resident_id, tenant_id, now))
    except ResidentPreferences.DoesNotExist:
        pass

    # Lifestyle chunk
    try:
        lifestyle = ResidentLifestyle.objects.get(resident_id=resident_id)
        lifestyle_text = (
            f"Hobbies: {', '.join(lifestyle.hobbies) or 'Not specified'}. "
            f"Personality traits: {', '.join(lifestyle.personality_traits) or 'Not specified'}. "
            f"Life history: {lifestyle.life_history or 'Not specified'}. "
            f"Emotional triggers: {json.dumps(lifestyle.emotional_triggers) if lifestyle.emotional_triggers else 'None listed'}."
        )
        chunks.append(_make_chunk(lifestyle_text, "lifestyle", resident_id, tenant_id, now))
    except ResidentLifestyle.DoesNotExist:
        pass

    # Meals chunks
    meals = ResidentMeals.objects.filter(resident_id=resident_id).order_by("-date")[:7]
    if meals:
        meals_lines = []
        for meal in meals:
            items = json.dumps(meal.assigned_items) if meal.assigned_items else "None"
            meals_lines.append(f"{meal.date} {meal.meal_type}: {items}. Notes: {meal.notes}")
        meals_text = "Meal plans: " + " | ".join(meals_lines)
        chunks.append(_make_chunk(meals_text, "meals", resident_id, tenant_id, now))

    # Medication schedule chunks
    meds = ResidentMedicationsSchedule.objects.filter(
        resident_id=resident_id, active=True
    )
    if meds:
        meds_lines = []
        for med in meds:
            times = ", ".join(med.time_of_day) if med.time_of_day else "as needed"
            meds_lines.append(f"{med.medication_name} {med.dosage} ({med.frequency}) at {times}")
        meds_text = "Medication schedule: " + " | ".join(meds_lines)
        chunks.append(_make_chunk(meds_text, "medications_schedule", resident_id, tenant_id, now))

    # Notes chunks (each note as a separate chunk, last 20)
    notes = ResidentNote.objects.filter(resident_id=resident_id).order_by("-created_at")[:20]
    for note in notes:
        critical = "[CRITICAL] " if note.is_critical else ""
        author = note.author.full_name if note.author else "Unknown"
        note_text = (
            f"{critical}Note by {author} on {note.created_at.strftime('%Y-%m-%d %H:%M')}: "
            f"{note.note_text}"
        )
        chunks.append(_make_chunk(note_text, "notes", resident_id, tenant_id, now))

    return chunks


def _make_chunk(text: str, section: str, resident_id: str, tenant_id: str, created_at: str) -> dict:
    """Create a chunk dict for embedding and upserting."""
    chunk_id = str(uuid.uuid4())
    return {
        "id": chunk_id,
        "text": text,
        "metadata": {
            "section": section,
            "resident_id": resident_id,
            "tenant_id": tenant_id,
            "chunk_id": chunk_id,
            "created_at": created_at,
        },
    }


# ── Indexing ─────────────────────────────────────────────

def index_resident(resident_id: str, tenant_id: str) -> int:
    """Full re-index of a resident: chunk → embed → upsert to Pinecone."""
    # Delete existing vectors
    delete_namespace(tenant_id, resident_id)

    # Chunk data
    chunks = chunk_resident_data(resident_id, tenant_id)
    if not chunks:
        logger.warning(f"No chunks generated for resident {resident_id}")
        return 0

    # Embed all chunks
    texts = [c["text"] for c in chunks]
    embeddings = embed_texts(texts)

    # Prepare vectors for upsert
    vectors = []
    for chunk, embedding in zip(chunks, embeddings):
        vectors.append({
            "id": chunk["id"],
            "values": embedding,
            "metadata": chunk["metadata"],
        })

    # Upsert to Pinecone
    upsert_vectors(tenant_id, resident_id, vectors)

    logger.info(f"Indexed {len(vectors)} chunks for resident {resident_id}")
    return len(vectors)


# ── Query & Response ─────────────────────────────────────

def query_resident(
    question: str,
    resident_id: str,
    tenant_id: str,
    user_id: str,
    conversation_history: list[dict] = None,
    is_admin: bool = False,
) -> dict:
    """Query the RAG pipeline for a resident.
    Returns: {response, sources, response_time_ms}
    """
    start_time = time.time()

    # Embed the question
    question_vector = embed_text(question)

    # Query Pinecone
    results = query_vectors(tenant_id, resident_id, question_vector, top_k=5)

    # Build context from retrieved chunks
    context_parts = []
    sources = []
    for r in results:
        section = r["metadata"].get("section", "unknown")
        context_parts.append(f"[Source: {section.title()}]\n{r['metadata'].get('text', '')}")
        if section not in sources:
            sources.append(section)

    # If Pinecone returned no metadata text, use the chunk text from our indexing
    if not context_parts:
        context_block = "No relevant information found in the resident's profile."
    else:
        context_block = "\n\n".join(context_parts)

    # Build messages for GPT-4o
    system_prompt = ADMIN_SYSTEM_PROMPT if is_admin else CAREGIVER_SYSTEM_PROMPT
    messages = [{"role": "system", "content": system_prompt}]

    # Add context
    messages.append({
        "role": "system",
        "content": f"RESIDENT PROFILE CONTEXT:\n\n{context_block}",
    })

    # Add conversation history (last 10 exchanges)
    if conversation_history:
        for msg in conversation_history[-10:]:
            messages.append(msg)

    # Add current question
    messages.append({"role": "user", "content": question})

    # Call GPT-4o
    response_text = _call_gpt(messages)

    response_time_ms = int((time.time() - start_time) * 1000)

    # Log to ai_query_logs
    AIQueryLog.objects.create(
        tenant_id=tenant_id,
        resident_id=resident_id,
        user_id=user_id,
        query_text=question,
        response_text=response_text,
        retrieved_chunks=[{"section": s} for s in sources],
        response_time_ms=response_time_ms,
    )

    return {
        "response": response_text,
        "sources": sources,
        "response_time_ms": response_time_ms,
    }


async def stream_resident_query(
    question: str,
    resident_id: str,
    tenant_id: str,
    user_id: str,
    conversation_history: list[dict] = None,
    is_admin: bool = False,
) -> AsyncGenerator[str, None]:
    """Stream a RAG query response via SSE."""
    start_time = time.time()

    # Embed and query
    question_vector = embed_text(question)
    results = query_vectors(tenant_id, resident_id, question_vector, top_k=5)

    context_parts = []
    sources = []
    for r in results:
        section = r["metadata"].get("section", "unknown")
        context_parts.append(f"[Source: {section.title()}]")
        if section not in sources:
            sources.append(section)

    context_block = "\n\n".join(context_parts) if context_parts else "No relevant data found."

    system_prompt = ADMIN_SYSTEM_PROMPT if is_admin else CAREGIVER_SYSTEM_PROMPT
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "system", "content": f"RESIDENT PROFILE CONTEXT:\n\n{context_block}"},
    ]

    if conversation_history:
        for msg in conversation_history[-10:]:
            messages.append(msg)

    messages.append({"role": "user", "content": question})

    # Stream from GPT-4o
    full_response = ""
    if not settings.openai_api_key:
        fallback = "AI service not configured. Please set up your OpenAI API key."
        yield json.dumps({"type": "content", "data": fallback})
        full_response = fallback
    else:
        client = OpenAI(api_key=settings.openai_api_key)
        stream = client.chat.completions.create(
            model=settings.openai_chat_model,
            messages=messages,
            temperature=0.2,
            max_tokens=400,
            stream=True,
        )
        for chunk in stream:
            if chunk.choices[0].delta.content:
                token = chunk.choices[0].delta.content
                full_response += token
                yield json.dumps({"type": "content", "data": token})

    # Send sources
    yield json.dumps({"type": "sources", "data": sources})

    # Log query
    response_time_ms = int((time.time() - start_time) * 1000)
    yield json.dumps({"type": "meta", "data": {"response_time_ms": response_time_ms}})

    AIQueryLog.objects.create(
        tenant_id=tenant_id,
        resident_id=resident_id,
        user_id=user_id,
        query_text=question,
        response_text=full_response,
        retrieved_chunks=[{"section": s} for s in sources],
        response_time_ms=response_time_ms,
    )


def _call_gpt(messages: list[dict]) -> str:
    """Call GPT-4o and return the response text."""
    if not settings.openai_api_key:
        return "AI service not configured. Please set up your OpenAI API key."

    client = OpenAI(api_key=settings.openai_api_key)
    response = client.chat.completions.create(
        model=settings.openai_chat_model,
        messages=messages,
        temperature=0.2,
        max_tokens=400,
    )
    return response.choices[0].message.content or ""
