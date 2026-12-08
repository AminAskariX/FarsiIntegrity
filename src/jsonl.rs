//! Strict JSON record inspection with private ordinal coordinates.
use serde::de::{DeserializeSeed, Error, MapAccess, SeqAccess, Visitor};
use serde::Deserializer;
use std::collections::HashSet;
use std::fmt;

pub const MAX_RECORD_BYTES: usize = 1024 * 1024;

#[derive(Debug, PartialEq, Eq)]
pub struct JsonFinding {
    pub string_index: usize,
    pub kind: &'static str,
    pub byte_offset: usize,
    pub code: &'static str,
}

#[derive(Default)]
struct Audit {
    index: usize,
    findings: Vec<JsonFinding>,
}
impl Audit {
    fn inspect(&mut self, text: &str, kind: &'static str) {
        self.index += 1;
        self.findings.extend(crate::audit(text).into_iter().map(|f| JsonFinding {
            string_index: self.index,
            kind,
            byte_offset: f.byte_offset,
            code: f.code,
        }));
    }
}

struct Seed<'a>(&'a mut Audit);
impl<'de> DeserializeSeed<'de> for Seed<'_> {
    type Value = ();
    fn deserialize<D: Deserializer<'de>>(self, d: D) -> Result<(), D::Error> {
        d.deserialize_any(self)
    }
}
impl<'de> Visitor<'de> for Seed<'_> {
    type Value = ();
    fn expecting(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("a JSON value")
    }
    fn visit_str<E: Error>(self, value: &str) -> Result<(), E> {
        self.0.inspect(value, "value");
        Ok(())
    }
    fn visit_bool<E: Error>(self, _: bool) -> Result<(), E> { Ok(()) }
    fn visit_i64<E: Error>(self, _: i64) -> Result<(), E> { Ok(()) }
    fn visit_u64<E: Error>(self, _: u64) -> Result<(), E> { Ok(()) }
    fn visit_f64<E: Error>(self, _: f64) -> Result<(), E> { Ok(()) }
    fn visit_unit<E: Error>(self) -> Result<(), E> { Ok(()) }
    fn visit_seq<A: SeqAccess<'de>>(self, mut seq: A) -> Result<(), A::Error> {
        while seq.next_element_seed(Seed(&mut *self.0))?.is_some() {}
        Ok(())
    }
    fn visit_map<A: MapAccess<'de>>(self, mut map: A) -> Result<(), A::Error> {
        let mut keys = HashSet::new();
        while let Some(key) = map.next_key::<String>()? {
            self.0.inspect(&key, "key");
            if !keys.insert(key) {
                return Err(A::Error::custom("duplicate JSON object key"));
            }
            map.next_value_seed(Seed(&mut *self.0))?;
        }
        Ok(())
    }
}

/// Audits a single complete JSON value. Rejects duplicate decoded object keys,
/// invalid syntax and parser recursion/range errors. No raw parser error leaks.
/// Offsets refer to decoded UTF-8 strings, not source-file byte positions.
pub fn audit_json_record(input: &str) -> Result<Vec<JsonFinding>, &'static str> {
    if input.len() > MAX_RECORD_BYTES {
        return Err("JSON record exceeds byte limit");
    }
    let mut audit = Audit::default();
    let mut de = serde_json::Deserializer::from_str(input);
    Seed(&mut audit).deserialize(&mut de).map_err(|_| "invalid or unsupported JSON record")?;
    de.end().map_err(|_| "invalid or unsupported JSON record")?;
    Ok(audit.findings)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn visits_decoded_keys_and_values_in_order() {
        let findings = audit_json_record(r#"{"\u0643":["ok","آ\u064a"],"safe":null}"#).unwrap();
        assert_eq!(findings, vec![
            JsonFinding { string_index: 1, kind: "key", byte_offset: 0, code: "unicode.arabic-letter" },
            JsonFinding { string_index: 3, kind: "value", byte_offset: 2, code: "unicode.arabic-letter" },
        ]);
    }
    #[test]
    fn rejects_duplicate_decoded_keys_and_trailing_values() {
        for input in [r#"{"a":1,"\u0061":2}"#, r#"{"nested":{"x":1,"x":2}}"#, "null true", "", "[1,]", "1e9999"] {
            assert!(audit_json_record(input).is_err());
        }
        assert!(audit_json_record(r#"{"a":1,"nested":{"a":2}}"#).unwrap().is_empty());
    }
    #[test]
    fn enforces_size_and_nesting_limits() {
        assert!(audit_json_record(&" ".repeat(MAX_RECORD_BYTES + 1)).is_err());
        let deep = format!("{}0{}", "[".repeat(200), "]".repeat(200));
        assert!(audit_json_record(&deep).is_err());
    }
}
