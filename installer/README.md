# Browser installer

[Open the installer](https://rcgv1.github.io/wadamesh/). GitHub Pages serves
the static site from the root of the gh-pages branch. No server handles serial
traffic or backups. The firmware downloads are public.

For a local build, first generate each of the six board directories under
`out/meshtastic` with the [source installer](../README.md#build-without-installing).
Run the following from this directory with Node 24 and Chrome installed.

```sh
npm ci
npm run build
npm test
CHROME=/path/to/chrome node browser-test.js
```

The generated site is in `dist/`. The build verifies factory and app hashes
against the local build records. Never publish a site from untrusted binaries.
The matrix workflow builds the six firmware variants, runs host simulator and
installer tests and packages a candidate site. Publishing is a separate step
so a push cannot silently replace the firmware served to devices.

MeshCore downloads come from versioned firmware.wadamesh.com URLs. The pinned
SHA-256 values in meshcore.json come from the matching ALLFATHER-BV/wadamesh
GitHub release assets. When updating either channel, compare all merged images
against their release checksums, check CORS and hardware headers, and review
the board names and chip sizes in catalog.js. Never include the Tanmatsu
merged binary. Its launcher must stay installed.

The browser tour uses screenshots from the desktop tests. It does not run
a radio or emulate flashing. USB tests use a simulated loader. Check boot,
input, radio communication and backup recovery on real hardware before
promoting any experimental build.
