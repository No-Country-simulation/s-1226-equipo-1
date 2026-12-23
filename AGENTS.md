# Instrucciones para agentes

Reglas para todo el repositorio. Cada aplicación suma las suyas: [`frontend/AGENTS.md`](frontend/AGENTS.md) y [`backend/AGENTS.md`](backend/AGENTS.md). Para levantar el proyecto, ver el [README](README.md).

## Idioma

- Código, nombres y comentarios: inglés.
- Documentación, textos de la interfaz y mensajes de error de la API: español.

## Arquitectura

- Leer [`docs/decisiones-adr/`](docs/decisiones-adr/README.md) antes de cambiar una decisión de diseño.
- No reescribir un ADR aceptado: crear uno nuevo que lo reemplace.
- El contrato OpenAPI es la fuente única de los tipos del frontend (ADR 0005). Si cambia la API, regenerarlo desde `frontend/` con `npm run gen:api` e incluir los archivos generados en el mismo PR.

## Commits y PR

- Usar Conventional Commits con alcance: `feat(frontend): ...`, `fix(backend): ...`.
- Un PR resuelve un solo tema.
