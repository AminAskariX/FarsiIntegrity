//! Explicit single- or multi-column exact normalized candidate matching.
//! Never merges records or reports the normalized keys.
use crate::{csv, normalize, DigitPolicy};
use std::collections::HashMap;
use std::io::{self, BufRead};

pub const MAX_ROWS: usize = 100_000;
pub const MAX_MATCH_COLUMNS: usize = 8;
pub const MAX_KEY_BYTES: usize = 16 * 1024 * 1024;

#[derive(Debug, PartialEq, Eq)]
pub struct CandidateGroup {
    pub records: Vec<usize>,
}
fn invalid(message: &'static str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, message)
}

pub fn find_csv_candidates<R: BufRead>(reader: &mut R, column: usize) -> io::Result<Vec<CandidateGroup>> {
    find_csv_composite_candidates(reader, &[column])
}

/// Exact tuple equality, never concatenation or fuzzy identity inference.
pub fn find_csv_composite_candidates<R: BufRead>(reader: &mut R, columns: &[usize]) -> io::Result<Vec<CandidateGroup>> {
    if columns.is_empty() || columns.len() > MAX_MATCH_COLUMNS ||
        columns.iter().any(|c| !(1..=csv::MAX_COLUMNS).contains(c)) ||
        columns.iter().enumerate().any(|(i,c)| columns[..i].contains(c)) {
        return Err(invalid("invalid candidate columns"));
    }
    let mut groups: HashMap<Vec<String>, Vec<usize>> = HashMap::new();
    let mut key_bytes = 0usize;
    let mut record = 0usize;
    let mut width = None;
    while let Some(fields) = csv::read_record(reader)? {
        record += 1;
        if record > MAX_ROWS { return Err(invalid("candidate row limit exceeded")); }
        if *width.get_or_insert(fields.len()) != fields.len() || columns.iter().any(|&c| c > fields.len()) {
            return Err(invalid("invalid candidate CSV column count"));
        }
        if columns.iter().any(|&c| fields[c-1].trim().is_empty()) { continue; }
        let key: Vec<String> = columns.iter().map(|&c| normalize(&fields[c-1], DigitPolicy::Ascii)).collect();
        if let Some(rows) = groups.get_mut(&key) {
            rows.push(record);
        } else {
            let bytes: usize = key.iter().map(String::len).sum();
            if bytes > MAX_KEY_BYTES - key_bytes {
                return Err(invalid("candidate key byte budget exceeded"));
            }
            key_bytes += bytes;
            groups.insert(key, vec![record]);
        }
    }
    let mut result: Vec<_> = groups.into_values()
        .filter(|records| records.len() > 1)
        .map(|records| CandidateGroup { records }).collect();
    result.sort_unstable_by_key(|group| group.records[0]);
    Ok(result)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn exact_candidates_preserve_identifier_zeros_and_spaces() {
        let data = "۰۰۱,علي\n001,علی\n1,علی\n001 ,علی\n,علی\n ,علی\n002,ک\n۰۰۲,ك\n";
        let groups = find_csv_candidates(&mut data.as_bytes(), 1).unwrap();
        assert_eq!(groups, vec![
            CandidateGroup { records: vec![1, 2] },
            CandidateGroup { records: vec![7, 8] },
        ]);
        assert_eq!(find_csv_candidates(&mut data.as_bytes(), 2).unwrap()[0].records, vec![1,2,3,4,5,6]);
    }
    #[test]
    fn rejects_ragged_or_missing_columns_and_row_limit() {
        assert!(find_csv_candidates(&mut &b"a,b\nx\n"[..], 1).is_err());
        assert!(find_csv_candidates(&mut &b"a\n"[..], 2).is_err());
        let data = "x\n".repeat(MAX_ROWS + 1);
        assert!(find_csv_candidates(&mut data.as_bytes(), 1).is_err());
    }
    #[test]
    fn rejects_unique_key_budget_overflow() {
        // 65 distinct keys of exactly 256 KiB exceed 16 MiB.
        let mut data = String::new();
        for n in 0..65 {
            data.push_str(&format!("{:03}{}\n", n, "x".repeat(csv::MAX_FIELD - 3)));
        }
        assert!(find_csv_candidates(&mut data.as_bytes(), 1).is_err());
    }
}


#[cfg(test)]
mod composite_tests {
    use super::*;
    #[test]
    fn tuple_matching_preserves_boundaries_and_requires_every_component() {
        let data = "ab,c\n a,bc\na,bc\nab,c\nعلي,۰۰۱\nعلی,001\nعلی,1\nعلی,\n,001\n";
        let result = find_csv_composite_candidates(&mut data.as_bytes(), &[1,2]).unwrap();
        assert_eq!(result, vec![CandidateGroup{records:vec![1,4]},CandidateGroup{records:vec![5,6]}]);
    }
    #[test]
    fn rejects_invalid_composite_selection() {
        for columns in [vec![],vec![0],vec![1,1],vec![1,3],(1..=9).collect()] {
            assert!(find_csv_composite_candidates(&mut &b"a,b\n"[..],&columns).is_err());
        }
    }
}
