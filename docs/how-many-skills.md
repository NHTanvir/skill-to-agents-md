# How many skills should I load before context rot?

There is no fixed number, but every row in the index costs tokens in every conversation, and long descriptions add up. A pack of 61 skills with long descriptions came to about 8,000 tokens; filtering to a Python project brought it to about 7,000.

Measure it: `generate` prints the block size. Use `--detect` to drop other languages, `--exclude` to drop what you do not use, and `--budget` to fail the build when the index grows past a size you set.
