"""FastAPI application — recipe service.

This module wires the path operations, lifespan, and CORS middleware.

Discipline gates the autograder enforces:
- Neo4j driver, Weaviate client, spaCy pipeline, and the flan-t5-base
  generator are constructed exactly once per process inside `lifespan`.
- `CORSMiddleware` is registered with `allow_origins=[WEB_ORIGIN]`.
- `/extract`, `/kg/query`, `/rag/answer` use Pydantic shapes from
  `models.py` (no anonymous dicts; use Pydantic v2 idioms (model_dump, not the deprecated v1 serialization shortcut)).
- `/kg/query` converts `UnsupportedQueryError` to 422 with structured
  detail (`{"reason": "unsupported_question", "supported_patterns": [...]}`).
- `/readyz` probes Neo4j (`RETURN 1`) AND Weaviate (`client.is_ready()`)
  within 2 seconds; failure → 503.
- `/healthz` does NOT touch Neo4j or Weaviate.
"""

import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import spacy
import weaviate


from neo4j import GraphDatabase
from sentence_transformers import SentenceTransformer
from .w9b_mapper.shapes import SUPPORTED_PATTERNS
from .deps import get_embedder, get_generator, get_nlp, get_session, get_weaviate
from .kg import UnsupportedQueryError, wrap_kg_query
from .m8_rag.generator import load_generator
from .models import (
    Entity,
    ExtractRequest,
    ExtractResponse,
    HealthResponse,
    KGRequest,
    KGResponse,
    RAGRequest,
    RAGResponse,
    UnsupportedQueryDetail,
    ReadyDetail,
)
from .nlp import extract_entities
from .rag import compose_rag


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Process-scoped resource setup and teardown.

    On startup: open the Neo4j Bolt driver, construct the Weaviate
    client, load the spaCy `en_core_web_sm` pipeline, and load the
    flan-t5-base generator. Stash each on `app.state` so `Depends()`
    helpers can resolve them.
    """
    # TODO: construct the five resources once and stash each on
    #       `app.state` (see deps.py for the attribute names the
    #       autograder pins):
    #         - Neo4j Bolt driver — read the URI + credentials from
    #           os.environ.
    #         - Weaviate client — read WEAVIATE_URL from os.environ.
    #         - spaCy pipeline — the `en_core_web_sm` model installed by
    #           the Lab Dockerfile.
    #         - flan-t5-base generator — load via the vendored helper in
    #           `.m8_rag` (do NOT modify the m8_rag package).
    #         - sentence-transformers embedder — load the same model
    #           the seed used (`sentence-transformers/all-MiniLM-L6-v2`).
    #           Required for the query-side embedding `/rag/answer`
    #           needs to do, since the Weaviate class is
    #           `vectorizer=none`.
    # Then `yield` (so request handling can proceed), and on shutdown
    # close the Neo4j driver.

    # Neo4j
    app.state.neo4j_driver = GraphDatabase.driver(
        os.environ.get("NEO4J_URI", "bolt://localhost:7687"),
        auth=(
            os.environ.get("NEO4J_USER", "neo4j"),
            os.environ.get("NEO4J_PASSWORD", ""),
        ),
    )

    # Weaviate
    app.state.weaviate_client = weaviate.Client(
        os.environ.get("WEAVIATE_URL", "http://localhost:8080")
    )
    # spaCy
    app.state.nlp = spacy.load("en_core_web_sm")

    # flan-t5-base generator
    app.state.generator = load_generator()

    # sentence-transformers embedder
    app.state.embedder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")

    yield

    # Shutdown — close Neo4j driver
    app.state.neo4j_driver.close()


app = FastAPI(title="M10 Recipe Service", lifespan=lifespan)

# TODO: register CORSMiddleware so the Next.js frontend can call the
#       API from the browser. Allow the origin set by the WEB_ORIGIN
#       env var (with a sensible localhost default for `npm run dev`).
#       See the Reading's CORS section for the middleware arguments.
WEB_ORIGIN = os.environ.get("WEB_ORIGIN", "http://localhost:3000")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[WEB_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/extract", response_model=ExtractResponse)
def extract(req: ExtractRequest, nlp=Depends(get_nlp)):
    """Run spaCy NER on the input text; return entities ordered by `start`.

    Returns ExtractResponse with entities sorted by `start` ascending.
    """
    # TODO: type-annotate the request body, wire response_model on the
    #       decorator, run NER via the helper in nlp.py, and return the
    #       typed response.
    entities = extract_entities(req.text, nlp)
    return ExtractResponse(entities=entities)


@app.post("/kg/query", response_model=KGResponse)
def kg_query(req: KGRequest, session=Depends(get_session)):
    """Run the W9B mapper and execute the resulting Cypher.

    Returns KGResponse(cypher=..., rows=[r.data() for r in session.run(...)], count=len(rows)).
    UnsupportedQueryError → HTTPException(422, detail=UnsupportedQueryDetail(...).model_dump()).
    """
    # TODO: type-annotate the request body, wire response_model on the
    #       decorator, run the W9B mapper via the helper in kg.py,
    #       execute the cypher in a Neo4j session, materialize the rows,
    #       and return the typed response. Convert UnsupportedQueryError
    #       to a structured 422.
    try:
        cypher, params = wrap_kg_query(req.question)
    except UnsupportedQueryError:

        raise HTTPException(
            status_code=422,
            detail=UnsupportedQueryDetail(
                reason="unsupported_question",
                supported_patterns=SUPPORTED_PATTERNS,
            ).model_dump(),
        )

    result = session.run(cypher, **params)
    rows = [record.data() for record in result]
    return KGResponse(cypher=cypher, rows=rows, count=len(rows))


@app.post("/rag/answer", response_model=RAGResponse)
def rag_answer(
    req: RAGRequest,
    weaviate_client=Depends(get_weaviate),
    generator=Depends(get_generator),
    embedder=Depends(get_embedder),
):
    """Retrieve → assemble → generate → cite → grounding check.

    Returns RAGResponse with citations populated when a grounded answer
    is available, or the SENTINEL with empty citations when retrieval
    or citation extraction fails.
    """
    # TODO: type-annotate the request body, wire response_model on the
    #       decorator, run the RAG composition via the helper in rag.py
    #       (passing the injected weaviate client and generator), and
    #       return the typed response.
    result = compose_rag(
        question=req.question,
        embedder=embedder,
        weaviate_client=weaviate_client,
        generator=generator,
        k=req.k,
    )
    return RAGResponse(**result)


@app.get("/healthz", response_model=HealthResponse)
def healthz():
    """Liveness probe. Must NOT touch Neo4j or Weaviate."""
    # TODO: wire response_model on the decorator and return the typed
    #       liveness response.
    return HealthResponse(status="ok")


@app.get("/readyz")
def readyz(session=Depends(get_session), weaviate_client=Depends(get_weaviate)):
    """Readiness probe.

    Returns 200 only if `RETURN 1` against Neo4j AND `client.is_ready()`
    against Weaviate both succeed within 2 seconds. Otherwise 503 with
    structured detail naming which backend failed.
    """
    # TODO: probe both backends within the 2-second budget, populate
    #       the readiness detail, and raise an HTTP error with the
    #       readiness detail if either probe fails.
    neo4j_status = "ok"
    weaviate_status = "ok"
    failed = False

    try:
        result = session.run("RETURN 1 AS ok")
        record = result.single()
        if record is None:
            neo4j_status = "unavailable"
            failed = True
    except Exception:
        neo4j_status = "unavailable"
        failed = True

    try:
        if not weaviate_client.is_ready():
            weaviate_status = "unavailable"
            failed = True
    except Exception:
        weaviate_status = "unavailable"
        failed = True

    detail = ReadyDetail(neo4j=neo4j_status, weaviate=weaviate_status)

    if failed:
        raise HTTPException(status_code=503, detail=detail.model_dump())

    return detail
