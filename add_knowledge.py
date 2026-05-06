"""
add_knowledge.py
----------------
MABA System — Company Knowledge Management CLI

Manages the ChromaDB vector store used by search_company_knowledge.
Supports adding, listing, searching, and deleting knowledge entries.

Usage:
    python add_knowledge.py add --text "Laravel auth module takes 15 hours" --category estimation --type auth
    python add_knowledge.py add   (interactive mode)
    python add_knowledge.py list
    python add_knowledge.py search "magento estimation"
    python add_knowledge.py delete --id <doc_id>
    python add_knowledge.py import --file knowledge.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from datetime import datetime, timezone

from dotenv import load_dotenv

load_dotenv()

DB_DIR = Path(__file__).parent / "chroma_db"
COLLECTION_NAME = "company_knowledge"

VALID_CATEGORIES = [
    "tech_stack",
    "estimation",
    "policy",
    "past_project",
    "client_preference",
    "architecture",
    "compliance",
    "team_capability",
    "other",
]


# ──────────────────────────────────────────────
# DB Helpers
# ──────────────────────────────────────────────

def _get_store():
    """Return an initialized Chroma vector store."""
    api_key = os.getenv("GOOGLE_API_KEY", "")
    if not api_key:
        print("ERROR: GOOGLE_API_KEY not set in .env")
        sys.exit(1)

    from langchain_chroma import Chroma
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
    store = Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(DB_DIR),
    )
    return store


def _add_entry(text: str, category: str, metadata: dict) -> str:
    """Add a single knowledge entry to ChromaDB."""
    from langchain_core.documents import Document

    store = _get_store()
    meta = {
        "category": category,
        "added_at": datetime.now(timezone.utc).isoformat(),
        **metadata,
    }
    doc = Document(page_content=text, metadata=meta)
    ids = store.add_documents([doc])
    return ids[0] if ids else "unknown"


# ──────────────────────────────────────────────
# Command Handlers
# ──────────────────────────────────────────────

def cmd_add(args: argparse.Namespace) -> None:
    """Add a new knowledge entry."""
    if args.text:
        text = args.text
        category = args.category or "other"
        metadata = {}
        if args.type:
            metadata["type"] = args.type
        if args.module:
            metadata["module"] = args.module
        if args.client:
            metadata["client"] = args.client
    else:
        # Interactive mode
        print("\n── Add Company Knowledge Entry ─────────────────")
        text = input("Knowledge text: ").strip()
        if not text:
            print("ERROR: Knowledge text cannot be empty.")
            sys.exit(1)

        print(f"\nCategories: {', '.join(VALID_CATEGORIES)}")
        category = input("Category [other]: ").strip() or "other"
        if category not in VALID_CATEGORIES:
            print(f"Warning: '{category}' is not a standard category. Adding anyway.")

        metadata = {}
        doc_type = input("Type (e.g., web, mobile, auth, ecommerce) [optional]: ").strip()
        if doc_type:
            metadata["type"] = doc_type
        module = input("Module name [optional]: ").strip()
        if module:
            metadata["module"] = module
        client = input("Client name [optional]: ").strip()
        if client:
            metadata["client"] = client

    doc_id = _add_entry(text, category, metadata)
    print(f"\n✓ Knowledge added successfully.")
    print(f"  ID:       {doc_id}")
    print(f"  Category: {category}")
    print(f"  Text:     {text[:100]}{'...' if len(text) > 100 else ''}")


def cmd_list(args: argparse.Namespace) -> None:
    """List all knowledge entries in the database."""
    store = _get_store()
    collection = store._collection
    results = collection.get()

    docs = results.get("documents", [])
    metas = results.get("metadatas", [])
    ids = results.get("ids", [])

    if not docs:
        print("No knowledge entries found. Run seed_knowledge.py to add initial data.")
        return

    print(f"\n── Company Knowledge Base ({len(docs)} entries) ─────────────────")
    for i, (doc_id, text, meta) in enumerate(zip(ids, docs, metas), 1):
        category = meta.get("category", "—")
        added = meta.get("added_at", "—")
        print(f"\n[{i}] ID: {doc_id[:12]}...")
        print(f"    Category : {category}")
        print(f"    Added    : {added}")
        print(f"    Text     : {text[:120]}{'...' if len(text) > 120 else ''}")

        if args.verbose:
            for k, v in meta.items():
                if k not in ("category", "added_at"):
                    print(f"    {k:10}: {v}")

    print()


def cmd_search(args: argparse.Namespace) -> None:
    """Search the knowledge base using semantic similarity."""
    store = _get_store()
    results = store.similarity_search_with_score(args.query, k=args.top_k)

    if not results:
        print(f"No results found for: '{args.query}'")
        return

    print(f"\n── Search Results for: '{args.query}' ─────────────────")
    for i, (doc, score) in enumerate(results, 1):
        print(f"\n[{i}] Score: {score:.4f} (lower = more similar)")
        print(f"    Category : {doc.metadata.get('category', '—')}")
        print(f"    Text     : {doc.page_content[:200]}{'...' if len(doc.page_content) > 200 else ''}")
    print()


def cmd_delete(args: argparse.Namespace) -> None:
    """Delete a knowledge entry by ID."""
    store = _get_store()
    try:
        store._collection.delete(ids=[args.id])
        print(f"✓ Entry {args.id} deleted.")
    except Exception as e:
        print(f"ERROR deleting entry: {e}")
        sys.exit(1)


def cmd_import(args: argparse.Namespace) -> None:
    """Bulk import knowledge entries from a JSON file."""
    path = Path(args.file)
    if not path.exists():
        print(f"ERROR: File not found: {path}")
        sys.exit(1)

    with open(path, encoding="utf-8") as f:
        entries = json.load(f)

    if not isinstance(entries, list):
        print("ERROR: JSON file must contain a list of objects with 'text', 'category', and optional 'metadata'.")
        sys.exit(1)

    count = 0
    for entry in entries:
        text = entry.get("text", "").strip()
        if not text:
            continue
        category = entry.get("category", "other")
        metadata = entry.get("metadata", {})
        _add_entry(text, category, metadata)
        count += 1

    print(f"✓ Imported {count} entries from {path.name}")


# ──────────────────────────────────────────────
# CLI Setup
# ──────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="add_knowledge",
        description="MABA Company Knowledge Manager — manage the ChromaDB vector store.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # add
    add_parser = subparsers.add_parser("add", help="Add a new knowledge entry.")
    add_parser.add_argument("--text",     type=str, help="Knowledge text to add.")
    add_parser.add_argument("--category", type=str, choices=VALID_CATEGORIES, help="Knowledge category.")
    add_parser.add_argument("--type",     type=str, help="Sub-type (e.g., web, mobile).")
    add_parser.add_argument("--module",   type=str, help="Module name (e.g., auth, ecommerce).")
    add_parser.add_argument("--client",   type=str, help="Client name this knowledge relates to.")

    # list
    list_parser = subparsers.add_parser("list", help="List all knowledge entries.")
    list_parser.add_argument("--verbose", "-v", action="store_true", help="Show all metadata.")

    # search
    search_parser = subparsers.add_parser("search", help="Semantic search in the knowledge base.")
    search_parser.add_argument("query", type=str, help="Search query.")
    search_parser.add_argument("--top-k", type=int, default=5, help="Number of results (default 5).")

    # delete
    delete_parser = subparsers.add_parser("delete", help="Delete a knowledge entry by ID.")
    delete_parser.add_argument("--id", required=True, type=str, help="Document ID to delete.")

    # import
    import_parser = subparsers.add_parser("import", help="Bulk import from a JSON file.")
    import_parser.add_argument("--file", required=True, type=str, help="Path to JSON file.")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    commands = {
        "add":    cmd_add,
        "list":   cmd_list,
        "search": cmd_search,
        "delete": cmd_delete,
        "import": cmd_import,
    }
    commands[args.command](args)


if __name__ == "__main__":
    main()
