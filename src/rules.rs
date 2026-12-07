//! Explicit typed policies; no inference or source writes.
use crate::{normalize, DigitPolicy};

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind { Text, Identifier, Integer, Decimal, Mobile, Rial, Toman }
impl Kind {
    pub fn parse(s: &str) -> Option<Self> {
        Some(match s {
            "text" => Self::Text, "id" => Self::Identifier,
            "integer" => Self::Integer, "decimal" => Self::Decimal,
            "mobile" => Self::Mobile, "rial" => Self::Rial, "toman" => Self::Toman, _ => return None,
        })
    }
}
#[derive(Clone, Copy, Debug)]
pub struct Policy { pub kind: Kind, pub required: bool }

fn digits(s: &str) -> bool {
    !s.is_empty() && s.bytes().all(|b| b.is_ascii_digit())
}
/// Convert an explicitly denominated amount to whole rials, without floating point.
/// Accepts a signed integer or a decimal exactly representable in rials.
pub fn money_rials(value: &str, factor: i128) -> Option<i128> {
    if factor != 1 && factor != 10 { return None; }
    let normalized = normalize(value, DigitPolicy::Ascii);
    let negative = normalized.starts_with('-');
    let unsigned = normalized.strip_prefix('-').unwrap_or(&normalized);
    let (whole, fraction) = unsigned.split_once('.').unwrap_or((unsigned, ""));
    if !digits(whole) || (unsigned.contains('.') && !digits(fraction)) { return None; }
    let fraction = fraction.trim_end_matches('0');
    let extra = match (factor, fraction.len()) {
        (_, 0) => 0,
        (10, 1) => fraction.parse::<i128>().ok()?,
        _ => return None,
    };
    let mut total = 0i128;
    for b in whole.bytes() {
        let digit = i128::from(b - b'0');
        total = total.checked_mul(10)?;
        total = if negative { total.checked_sub(digit)? } else { total.checked_add(digit)? };
    }
    total = total.checked_mul(factor)?;
    if negative { total.checked_sub(extra) } else { total.checked_add(extra) }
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
            Kind::Rial => money_rials(&s, 1).is_some(),
            Kind::Toman => money_rials(&s, 10).is_some(),
            Kind::Mobile => s.len() == 11 && s.starts_with("09") && digits(&s),
        };
        if valid { None } else { Some(match self.kind {
            Kind::Text => unreachable!(),
            Kind::Identifier => "schema.identifier",
            Kind::Integer => "schema.integer",
            Kind::Decimal => "schema.decimal",
            Kind::Mobile => "schema.mobile",
            Kind::Rial | Kind::Toman => "schema.money",
        }) }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn exact_money() {
        assert_eq!(money_rials("۱۲.۳۰", 10), Some(123));
        assert_eq!(money_rials("-۰.۱", 10), Some(-1));
        assert_eq!(money_rials("1.000", 1), Some(1));
        assert_eq!(money_rials("1.01", 10), None);
        assert_eq!(money_rials("1.1", 1), None);
        assert_eq!(money_rials("1.", 10), None);
        assert_eq!(money_rials(&i128::MIN.to_string(), 1), Some(i128::MIN));
        assert_eq!(money_rials(&i128::MAX.to_string(), 10), None);
        assert_eq!(Policy::parse("toman").unwrap().check("۱۲.۳"), None);
        assert_eq!(Policy::parse("rial").unwrap().check("۱۲.۳"), Some("schema.money"));
    }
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
