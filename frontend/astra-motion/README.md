# astra-motion

The motion engine behind the Astra frontend: scroll reveals, parallax layers,
3D card tilt, the scroll-progress heart and the floating heart field.

It is dependency-free Rust compiled to WebAssembly and loaded by
`static/js/astra.js`. The JS falls back to equivalent math when WebAssembly is
unavailable, so the UI never depends on the binary to work.

## Build

```bash
rustup target add wasm32-unknown-unknown
cargo build --release --target wasm32-unknown-unknown
cp target/wasm32-unknown-unknown/release/astra_motion.wasm ../../static/wasm/astra_motion.wasm
```

## Exports

| Export | Purpose |
| --- | --- |
| `ease_out_cubic`, `ease_out_expo` | easing curves |
| `reveal_progress(top, height, vh)` | how far an element has entered the viewport (0..1) |
| `parallax_offset(center_y, vh, speed)` | vertical parallax in px |
| `tilt_x(ny, max)`, `tilt_y(nx, max)` | 3D tilt in degrees from a normalised pointer |
| `progress_ratio(scroll_y, scroll_height, vh)` | document scroll progress |
| `stagger(index, step_ms, max_ms)` | grid cascade delay |
| `heart_field(seed, count, w, h)` | fills the shared heart buffer, returns count |
| `heart_field_ptr()`, `heart_field_len()` | pointer/length of that buffer |
| `heart_y`, `heart_sway` | per-particle motion |
| `engine_version()` | 100 |
