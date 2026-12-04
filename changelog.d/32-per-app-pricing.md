### Changed

- README: a Pricing section saying each price's unit: `GET /{store}/estimates` costs its price per app (each distinct id), at most 100 ids and 12 months per request, with a `422` at no cost beyond that; `include=metrics` on the app endpoints costs its price per app returned; every other operation is per call (#32)
- Postman collection regenerated from the live contract 2.0.0: the `include` parameter on the eight app endpoints, the per-app pricing note on both estimates endpoints, and the `end` parameter's description; each request's description now ends with its price and unit from `x-cost-credits` and `x-cost-unit` (#32)
