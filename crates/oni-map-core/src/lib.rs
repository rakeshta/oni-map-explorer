//! The only generate implementation.
//!
//! Desktop calls this crate in-process. The web app compiles it to wasm.
//! The phone calls it through `oni-map-ffi`. Upstream world generation stays
//! in the `crates/oniworldgen-rs` submodule, pinned at `22ef0db`.

/// Generator version.
///
/// This becomes `oniworldgen_wasm::version()` once that crate is linked.
/// Until then the string marks the crate as unwired, so a screen cannot
/// show a game build this binary does not actually match.
pub fn version() -> &'static str {
    "unlinked"
}

#[cfg(test)]
mod tests {
    #[test]
    fn version_is_present() {
        assert!(!super::version().is_empty());
    }
}
