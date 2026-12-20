//! Astra motion engine for OpenLovePDF.
//!
//! Pure, dependency-free math compiled to WebAssembly. The browser calls these
//! exports from `static/js/astra.js` to drive scroll reveals, parallax layers,
//! 3D card tilt, the scroll-progress heart and the floating heart field.
//!
//! Every function is deterministic: the same inputs always produce the same
//! output, so the UI can be tested and reasoned about.

#![no_std]

use core::panic::PanicInfo;

#[panic_handler]
fn panic(_info: &PanicInfo) -> ! {
    loop {}
}

/// Maximum number of floating hearts the field can describe at once.
pub const MAX_HEARTS: usize = 64;
/// Floats per heart: x, y, size, speed, phase, drift, opacity.
pub const HEART_STRIDE: usize = 7;

struct Field(core::cell::UnsafeCell<[f32; MAX_HEARTS * HEART_STRIDE]>);
unsafe impl Sync for Field {}
static HEART_FIELD: Field = Field(core::cell::UnsafeCell::new([0.0; MAX_HEARTS * HEART_STRIDE]));

#[inline]
fn clamp01(v: f32) -> f32 {
    if v < 0.0 {
        0.0
    } else if v > 1.0 {
        1.0
    } else {
        v
    }
}

/// Cubic ease-out: fast start, gentle landing.
#[no_mangle]
pub extern "C" fn ease_out_cubic(t: f32) -> f32 {
    let t = clamp01(t);
    let inv = 1.0 - t;
    1.0 - inv * inv * inv
}

/// Expo ease-out for dramatic reveals.
#[no_mangle]
pub extern "C" fn ease_out_expo(t: f32) -> f32 {
    let t = clamp01(t);
    if t >= 1.0 {
        1.0
    } else {
        1.0 - libm_pow2(-10.0 * t)
    }
}

/// 2^x without std: exp(x * ln 2) via a short polynomial.
fn libm_pow2(x: f32) -> f32 {
    // exp(x * ln2) using a 6th-order Taylor series around 0 (x is in [-10, 0]).
    let k = x * 0.693_147_2;
    let k = if k < -20.0 { -20.0 } else { k };
    let mut term = 1.0f32;
    let mut sum = 1.0f32;
    let mut n = 1.0f32;
    while n <= 12.0 {
        term *= k / n;
        sum += term;
        n += 1.0;
    }
    if sum < 0.0 {
        0.0
    } else {
        sum
    }
}

/// How far an element has entered the viewport, 0..1.
///
/// `top` is the element's top edge relative to the viewport, `height` its
/// height, and `vh` the viewport height. The element counts as "entered" once
/// its top passes 92% of the viewport height, and as "fully in" when its top
/// reaches 18% of the viewport height.
#[no_mangle]
pub extern "C" fn reveal_progress(top: f32, _height: f32, vh: f32) -> f32 {
    if vh <= 0.0 {
        return 1.0;
    }
    let start = vh * 0.92;
    let end = vh * 0.18;
    let span = start - end;
    if span <= 0.0 {
        return 1.0;
    }
    clamp01((start - top) / span)
}

/// Eased reveal amount for a given progress, 0..1.
#[no_mangle]
pub extern "C" fn reveal_amount(progress: f32) -> f32 {
    ease_out_cubic(progress)
}

/// Vertical parallax offset in pixels for a layer centred at `center_y`.
#[no_mangle]
pub extern "C" fn parallax_offset(center_y: f32, vh: f32, speed: f32) -> f32 {
    let delta = center_y - vh * 0.5;
    -delta * speed
}

/// Horizontal parallax offset, used by the hero depth layers.
#[no_mangle]
pub extern "C" fn parallax_offset_x(center_x: f32, vw: f32, speed: f32) -> f32 {
    let delta = center_x - vw * 0.5;
    -delta * speed
}

/// 3D tilt around the X axis, in degrees, from a normalised pointer y (0..1).
#[no_mangle]
pub extern "C" fn tilt_x(ny: f32, max_deg: f32) -> f32 {
    (0.5 - clamp01(ny)) * max_deg
}

/// 3D tilt around the Y axis, in degrees, from a normalised pointer x (0..1).
#[no_mangle]
pub extern "C" fn tilt_y(nx: f32, max_deg: f32) -> f32 {
    (clamp01(nx) - 0.5) * max_deg
}

/// Scroll progress across the whole document, 0..1.
#[no_mangle]
pub extern "C" fn progress_ratio(scroll_y: f32, scroll_height: f32, vh: f32) -> f32 {
    let max = scroll_height - vh;
    if max <= 0.0 {
        return 0.0;
    }
    clamp01(scroll_y / max)
}

/// Stagger delay in milliseconds for the nth item in a grid.
#[no_mangle]
pub extern "C" fn stagger(index: i32, step_ms: f32, max_ms: f32) -> f32 {
    let delay = (index.max(0) as f32) * step_ms;
    if delay > max_ms {
        max_ms
    } else {
        delay
    }
}

/// Deterministic pseudo-random number in 0..1 (xorshift32).
fn next_rand(state: &mut u32) -> f32 {
    let mut x = *state;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *state = x;
    (x & 0x00FF_FFFF) as f32 / 16_777_216.0
}

/// Fill the shared heart-field buffer with `count` deterministic particles.
///
/// Each particle is 7 floats: x (0..1 of width), y (0..1 of height), size in
/// pixels, rise speed (0..1), phase (0..1), horizontal drift (-1..1), opacity
/// (0..1). Returns the number of particles written.
#[no_mangle]
pub extern "C" fn heart_field(seed: u32, count: i32, _width: f32, _height: f32) -> i32 {
    let n = if count < 0 {
        0
    } else if count as usize > MAX_HEARTS {
        MAX_HEARTS
    } else {
        count as usize
    };
    let mut state = if seed == 0 { 0x9E37_79B9 } else { seed };
    let mut i = 0usize;
    while i < n {
        let base = i * HEART_STRIDE;
        let x = next_rand(&mut state);
        let y = next_rand(&mut state);
        let size = 8.0 + next_rand(&mut state) * 26.0;
        let speed = 0.35 + next_rand(&mut state) * 0.85;
        let phase = next_rand(&mut state);
        let drift = next_rand(&mut state) * 2.0 - 1.0;
        let opacity = 0.10 + next_rand(&mut state) * 0.28;
        unsafe {
            let field = &mut *HEART_FIELD.0.get();
            field[base] = x;
            field[base + 1] = y;
            field[base + 2] = size;
            field[base + 3] = speed;
            field[base + 4] = phase;
            field[base + 5] = drift;
            field[base + 6] = opacity;
        }
        i += 1;
    }
    n as i32
}

/// Pointer to the heart-field buffer (f32 array of MAX_HEARTS * HEART_STRIDE).
#[no_mangle]
pub extern "C" fn heart_field_ptr() -> *const f32 {
    HEART_FIELD.0.get() as *const f32
}

/// Number of floats in the heart-field buffer.
#[no_mangle]
pub extern "C" fn heart_field_len() -> i32 {
    (MAX_HEARTS * HEART_STRIDE) as i32
}

/// Advance a heart particle's vertical position for a given time, 0..1.
#[no_mangle]
pub extern "C" fn heart_y(_y0: f32, speed: f32, phase: f32, time: f32) -> f32 {
    let t = (time * speed + phase) % 1.0;
    let t = if t < 0.0 { t + 1.0 } else { t };
    1.0 - t
}

/// Horizontal sway for a heart particle, in pixels.
#[no_mangle]
pub extern "C" fn heart_sway(drift: f32, phase: f32, time: f32, amplitude: f32) -> f32 {
    let angle = (time * 0.6 + phase) * 6.283_185_5;
    let mut s = angle;
    // sin via Taylor around 0 after range reduction to [-pi, pi]
    while s > 3.141_592_7 {
        s -= 6.283_185_5;
    }
    while s < -3.141_592_7 {
        s += 6.283_185_5;
    }
    let s2 = s * s;
    let sin = s * (1.0 - s2 / 6.0 + s2 * s2 / 120.0 - s2 * s2 * s2 / 5040.0);
    drift * sin * amplitude
}

/// Version tag so the JS can confirm the engine loaded.
#[no_mangle]
pub extern "C" fn engine_version() -> i32 {
    100
}
