# GLBcraft

GLBcraft is a pipeline and web application for converting images into optimized GLB 3D assets.

## Project Layout

```text
GLBcraft/
├── backend/          # Python FastAPI service (Hexagonal Architecture)
├── frontend/         # Angular web client
├── colab/            # Google Colab notebooks / GPU worker scripts
├── workspace/        # Local runtime artifact storage (gitignored except .gitkeep)
│   ├── uploads/      # Raw uploaded input images
│   ├── cutouts/      # Background-removed foreground cutouts
│   ├── raw_meshes/   # Unoptimized 3D meshes returned from AI generation
│   └── optimized/    # Final web-ready GLB assets
├── .gitignore
└── README.md
```

## Backend Architecture (Hexagonal / Ports & Adapters)

`backend/app/` is organized following Hexagonal Architecture to keep core business logic decoupled from frameworks, databases, and external AI/processing libraries:

```text
backend/
├── app/
│   ├── main.py                  # Composition root / FastAPI entry point
│   ├── domain/                  # Core entities, value objects, exceptions, and port interfaces
│   │   ├── models/              # Domain models & value objects
│   │   └── ports/
│   │       ├── inbound/         # Driving ports (use-case interfaces)
│   │       └── outbound/        # Driven ports (repository, AI, image, mesh, storage interfaces)
│   ├── application/             # Application services / use cases
│   │   └── use_cases/           # Orchestrate domain models via ports
│   ├── adapters/                # Concrete implementations of domain ports
│   │   ├── inbound/
│   │   │   └── api/             # FastAPI routers, request/response DTOs, auth dependencies
│   │   └── outbound/
│   │       ├── persistence/     # SQLite / SQLAlchemy repositories
│   │       ├── ai_providers/    # Hugging Face / Colab GPU 3D generation adapters
│   │       ├── image_processing/# rembg CPU background removal adapter
│   │       ├── mesh_processing/ # trimesh mesh inspection & GLB optimization adapter
│   │       └── storage/         # Local workspace filesystem storage adapter
│   └── infrastructure/          # Config, env loading, DB engine, security/JWT, DI wiring
└── tests/
    ├── unit/                    # Fast tests for domain & use cases with fake ports
    └── integration/             # Adapter and API integration tests
```

### Dependency Rules

1. **Zero framework imports in `domain/`**: Code under `app/domain/` must never import FastAPI, SQLAlchemy, `rembg`, `trimesh`, or any adapter/infrastructure module. It contains pure Python business logic and abstract port interfaces.
2. **Inward-only dependencies**: `application/` depends only on `domain/`. Concrete `adapters/` implement interfaces defined in `domain/ports/`.
3. **Composition at the edge**: `infrastructure/` and `main.py` wire concrete adapters to use cases and expose them through FastAPI.
