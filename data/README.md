# Product Catalog

The competition evaluator expects the product catalog at:

`data/catalog.jsonl`

The catalog is not committed to this repository.

Download or copy the catalog provided with the official TikTok TechJam
shopping-agent challenge and place it in this directory before running
the evaluator.

Expected structure:

```text
data/
├── README.md
└── catalog.jsonl


Then add this to `.gitignore`:

```gitignore
# Competition dataset
data/catalog.jsonl

# Python
__pycache__/
*.py[cod]

# Virtual environments
.venv/
venv/

# IDE settings
.vscode/
.idea/

# Experimental local artifacts
data/embeddings/

# OS files
.DS_Store
Thumbs.db