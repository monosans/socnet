//! Rust helpers for socnet: rendering Markdown to HTML and normalizing strings,
//! exposed to Python as the `socnet_rs` module.

mod markdownify;
mod normalize_str;

use pyo3::prelude::*;

// With its own PGO profile, mimalloc renders Markdown 6-11% faster than glibc's
// malloc for about 2-3 MiB more per worker. normalize_str gets 3-5% slower, but
// it takes about a microsecond per call.
#[global_allocator]
static GLOBAL: mimalloc::MiMalloc = mimalloc::MiMalloc;

#[pymodule]
mod socnet_rs {
    #[pymodule_export]
    use crate::{markdownify::markdownify, normalize_str::normalize_str};
}
