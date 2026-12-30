### Changed

- The README describes `freshness=live` of `GET /play/apps/{id}/listing` as always a new crawl, and how to get the result of a `202` by `crawl_id`, waiting its `Retry-After`, and that a failed crawl gives its credit back (#46)

### Deprecated

- The README says that `GET /play/apps/{id}/recrawl` stops working on 2027-04-15 and names its replacement (#46)
