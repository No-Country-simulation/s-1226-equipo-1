# Regenerate the API contract and the frontend types in one step.
# Run it every time a Django model, serializer or view changes.
.PHONY: api-types

api-types:
	cd backend && uv run python manage.py spectacular --format openapi-json --file ../frontend/openapi.json --validate --fail-on-warn
	cd frontend && npm run gen:api
