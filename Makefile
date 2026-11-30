.PHONY: install api web build test evals datos

install:            ## Instala dependencias de backend y frontend
	cd backend && uv sync
	cd frontend && npm install

api:                ## Levanta la API en http://127.0.0.1:8000
	cd backend && uv run matria

web:                ## Levanta el front en http://localhost:5173
	cd frontend && npm run dev

build:              ## Compila el front (la API lo sirve si existe frontend/dist)
	cd frontend && npm run build

test:               ## Lint + pruebas del backend y typecheck del front
	cd backend && uv run ruff check src tests scripts && uv run pytest -q
	cd frontend && npm run typecheck

evals:              ## Suite de evaluación de comportamiento (modo simulado)
	cd backend && MATRIA_SIM_PAUSA=0 uv run matria-evals simulado

datos:              ## Regenera los datos ficticios de ejemplo
	cd backend && uv run python scripts/generar_datos.py
