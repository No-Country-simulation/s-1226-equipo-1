# Instrucciones para agentes

Reglas para todo el repositorio. Cada aplicación suma las suyas: [`frontend/AGENTS.md`](frontend/AGENTS.md) y [`backend/AGENTS.md`](backend/AGENTS.md).

## Cómo escribir estas reglas

- Cada regla se entiende sin abrir otro archivo. Si necesita un motivo, va en la misma línea.
- Nombrar un archivo o una función solo si hay que usarlo o no hay que tocarlo. Para mostrar un patrón, escribir un ejemplo corto acá.

## Idioma

- Código, nombres y comentarios: inglés.
- Documentación, textos de la interfaz y mensajes de error de la API: español.

## Arquitectura

- Las decisiones de diseño y sus motivos están en `docs/decisiones-adr/`. Consultarlas solo antes de cambiar una.
- No reescribir una decisión aceptada: crear un archivo nuevo que la reemplace.
- Los tipos y las validaciones del frontend se generan desde la API, para que no se desactualicen. Si cambia la API, ejecutar `npm run gen:api` desde `frontend/` e incluir los archivos generados en el mismo PR.

## Commits y PR

- Usar Conventional Commits con alcance: `feat(frontend): ...`, `fix(backend): ...`.
- Un PR resuelve un solo tema.
