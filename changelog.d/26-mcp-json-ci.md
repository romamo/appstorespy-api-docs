### Added

- CI: the `Examples` workflow checks `examples/mcp.json`: it sends `initialize` and `tools/list` without a key to the server the file names and fails unless both answer and at least one tool is listed; it needs no secret, so it runs on fork pull requests too (#26)
