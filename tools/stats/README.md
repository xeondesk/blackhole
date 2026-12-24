# Statistics tooling

Development-only scripts and Wolfram notebooks for tracking repository and
per-source blackhole history.

- `stats.sh` reads tagged versions of `readmeData.json` and writes `stats.out`.
  Open `stats.nb` in Wolfram Desktop to import `tools/stats/stats.out` and
  export `blackhole_file_size_history.png` at the repository root.
- `sourcestats.sh` writes per-source `stats.out` files under `data/` and
  `extensions/`. Open `sourcestats.nb` in Wolfram Desktop to graph each source.

Both scripts anchor themselves to the repository root so they can be run from
any directory:

```sh
./tools/stats/stats.sh
./tools/stats/sourcestats.sh
```

These scripts inspect and check out historical files and expect tools such as
`jq` and `rh` to be installed. Review your working tree before running them.
