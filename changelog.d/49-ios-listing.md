### Added

- The README describes `GET /ios/apps/{id}/listing`, the App Store page of an app: its `freshness`, `wait` and `crawl_id` parameters, the `202` answer, what each outcome costs and how it differs from the Google Play listing (#49)

### Changed

- Postman collection regenerated from the live contract 5.0.0, now 40 operations: it has the App Store listing request; the reviews requests of both stores have the `freshness` and `wait` parameters; the App Store one also has `page` and `crawl_id`, and says that `freshness=live` always crawls and that the result of a `202` comes from its `result_url`, not from repeating the call; the Google Play search request no longer says that `es_419` is refused; and the App Store recrawl request says that it stops working on 2027-04-15 (#49)

### Deprecated

- The README says that `GET /ios/apps/{id}/recrawl` stops working on 2027-04-15 and names its replacement (#49)
