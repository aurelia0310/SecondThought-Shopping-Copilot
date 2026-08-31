"""
Catalog indexing and first-stage product retrieval.

SecondThought uses SQLite FTS5 with BM25 ranking because it is lightweight,
fast and works well for product metadata containing exact attributes.
"""

import json
import sqlite3
from pathlib import Path

from .text_utils import flatten_text


class CatalogIndex:
    """Build and search an in-memory full-text index of the product catalog."""

    def __init__(self, catalog_path: str | Path):
        self.catalog_path = Path(catalog_path)
        self.connection = sqlite3.connect(":memory:")
        self.product_text: dict[str, str] = {}
        self._build_index()

    def _build_index(self) -> None:
        """Load the catalog and create the SQLite FTS5 search index."""
        cursor = self.connection.cursor()

        cursor.execute(
            """
            CREATE VIRTUAL TABLE products USING fts5(
                parent_asin UNINDEXED,
                title,
                categories,
                features,
                details,
                store,
                description,
                tokenize='unicode61 remove_diacritics 2'
            )
            """
        )

        batch = []

        with self.catalog_path.open(encoding="utf-8") as handle:
            for line in handle:
                product = json.loads(line)

                asin = str(product["parent_asin"])
                title = flatten_text(product.get("title"))
                categories = flatten_text(product.get("categories"))
                features = flatten_text(product.get("features"))
                details = flatten_text(product.get("details"))
                store = flatten_text(product.get("store"))
                description = flatten_text(product.get("description"))

                batch.append(
                    (asin, title, categories, features, details, store, description)
                )

                # Store one combined version for the second-stage reranker.
                self.product_text[asin] = " ".join(
                    [title, categories, features, details, store, description]
                ).lower()

                if len(batch) >= 1000:
                    cursor.executemany(
                        "INSERT INTO products VALUES (?, ?, ?, ?, ?, ?, ?)",
                        batch,
                    )
                    batch.clear()

        if batch:
            cursor.executemany(
                "INSERT INTO products VALUES (?, ?, ?, ?, ?, ?, ?)",
                batch,
            )

        self.connection.commit()

    def search(self, query_terms: list[str], limit: int) -> list[str]:
        """
        Retrieve product IDs using BM25.

        Different catalog fields receive different weights. Titles and
        categories are weighted more heavily because they tend to contain
        the most useful product-identifying information.
        """
        unique_terms = list(dict.fromkeys(query_terms))[:40]

        if not unique_terms:
            return []

        expression = " OR ".join(f'"{term}"' for term in unique_terms)

        rows = self.connection.execute(
            """
            SELECT parent_asin
            FROM products
            WHERE products MATCH ?
            ORDER BY bm25(
                products,
                0.0,
                6.0,
                4.0,
                2.5,
                2.5,
                1.5,
                1.0
            )
            LIMIT ?
            """,
            (expression, limit),
        ).fetchall()

        return [str(row[0]) for row in rows]