#![forbid(unsafe_code)]
//! Conservative, explicit normalization; never writes source data.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DigitPolicy { Preserve, Ascii, Persian }

pub fn normalize(input: &str, digits: DigitPolicy) -> String {
    input.chars().map(|c| {
        let c = match c { 'ي' | 'ى' => 'ی', 'ك' => 'ک', _ => c };
        let n = match c {
            '0'..='9' => Some(c as u32 - '0' as u32),
            '۰'..='۹' => Some(c as u32 - '۰' as u32),
            '٠'..='٩' => Some(c as u32 - '٠' as u32),
            _ => None,
        };
        match (digits, n) {
            (DigitPolicy::Ascii, Some(n)) => char::from_u32('0' as u32 + n).unwrap_or(c),
            (DigitPolicy::Persian, Some(n)) => char::from_u32('۰' as u32 + n).unwrap_or(c),
            _ => c,
        }
    }).collect()
}

#[derive(Debug, PartialEq, Eq)]
pub struct Finding { pub byte_offset: usize, pub code: &'static str }

pub fn audit(input: &str) -> Vec<Finding> {
    input.char_indices().filter_map(|(byte_offset, c)| {
        let code = match c {
            'ي' | 'ى' | 'ك' => "unicode.arabic-letter",
            '٠'..='٩' => "unicode.arabic-digit",
            '\u{202a}'..='\u{202e}' | '\u{2066}'..='\u{2069}' | '\u{200e}' | '\u{200f}' | '\u{061c}' => "unicode.bidi-control",
            '\u{200b}' | '\u{feff}' => "unicode.invisible",
            _ => return None,
        };
        Some(Finding { byte_offset, code })
    }).collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn preserves_leading_zero_and_half_space() {
        assert_eq!(normalize("علي ۰۹١۲ می‌رود", DigitPolicy::Ascii), "علی 0912 می‌رود");
    }
    #[test] fn preserves_digits_by_default_policy() {
        assert_eq!(normalize("ك ٠۰0", DigitPolicy::Preserve), "ک ٠۰0");
    }
    #[test] fn idempotent() {
        let s = normalize("علي ۰9١", DigitPolicy::Persian);
        assert_eq!(normalize(&s, DigitPolicy::Persian), s);
    }
    #[test] fn byte_offsets_and_controls() {
        let f = audit("آك\u{202e}");
        assert_eq!(f, vec![Finding { byte_offset: 2, code: "unicode.arabic-letter" }, Finding { byte_offset: 4, code: "unicode.bidi-control" }]);
        assert!(audit("می‌رود").is_empty());
    }
}

pub mod csv;

pub mod rules;

pub mod jsonl;

pub mod candidates;

pub mod sqlite;

pub mod native_audit;
