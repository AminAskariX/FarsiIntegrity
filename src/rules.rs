//! Explicit typed policies; no inference or source writes.
use crate::{normalize, DigitPolicy};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind { Text, Identifier, Integer, Decimal, Mobile }
impl Kind {
    pub fn parse(s: &str) -> Option<Self> {
        Some(match s {
            "text" => Self::Text, "id" => Self::Identifier,
            "integer" => Self::Integer, "decimal" => Self::Decimal,
            "mobile" => Self::Mobile, _ => return None,
        })
    }
}
#[derive(Clone, Copy, Debug)]
pub struct Policy { pub kind: Kind, pub required: bool }

fn digits(s: &str) -> bool {
    !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit())
}
impl Policy {
    pub fn parse(s: &str) -> Option<Self> {
        let (kind, required) = match s.strip_suffix('?') {
            Some(k) => (k, false), None => (s, true),
        };
        Some(Self { kind: Kind::parse(kind)?, required })
    }
    /// Returns only a stable rule ID, never the input value.
    pub fn check(self, value: &str) -> Option<&'static str> {
        if value.is_empty() {
            return if self.required { Some("schema.required") } else { None };
        }
        let s = normalize(value, DigitPolicy::Ascii);
        let unsigned = s.strip_prefix('-').unwrap_or(&s);
        let valid = match self.kind {
            Kind::Text => true,
            Kind::Identifier => digits(&s),
            Kind::Integer => digits(unsigned),
            Kind::Decimal => match unsigned.split_once('.') {
                Some((a,b)) => digits(a) && digits(b),
                None => digits(unsigned),
            },
            Kind::Mobile => s.len() == 11 && s.starts_with("09") && digits(&s),
        };
        if valid { None } else { Some(match self.kind {
            Kind::Text => unreachable!(),
            Kind::Identifier => "schema.identifier",
            Kind::Integer => "schema.integer",
            Kind::Decimal => "schema.decimal",
            Kind::Mobile => "schema.mobile",
        }) }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn explicit_types() {
        for (kind, good, bad) in [
            ("id", "۰۰۱", "-1"), ("integer", "-۱۲", "1.2"),
            ("decimal", "-۱۲.۳۰", "1,200"), ("mobile", "۰۹۱۲۱۲۳۴۵۶۷", "+989121234567"),
        ] {
            let p = Policy::parse(kind).unwrap();
            assert_eq!(p.check(good), None);
            assert!(p.check(bad).is_some());
        }
        assert_eq!(Policy::parse("id?").unwrap().check(""), None);
        assert_eq!(Policy::parse("id").unwrap().check(""), Some("schema.required"));
        assert!(Policy::parse("unknown").is_none());
        assert!(Policy::parse("decimal").unwrap().check("1.").is_some());
        assert!(Policy::parse("integer").unwrap().check(" 1").is_some());
    }
}
