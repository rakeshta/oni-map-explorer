//! Phone C ABI.
//!
//! `cbindgen` will write the header from the C functions (`oni_version`,
//! `oni_generate`, `oni_clusters`, `oni_string_free`) when those exports are
//! added. They call `oni-map-core`. This crate does not generate a map itself.

/// Version string from the core crate.
pub fn version() -> &'static str {
    oni_map_core::version()
}
