//! Strict, bounded UTF-8 comma-separated records. No source writes.
use std::io::{self, BufRead};

pub const MAX_RECORD: usize = 1024 * 1024;
pub const MAX_FIELD: usize = 256 * 1024;
pub const MAX_COLUMNS: usize = 1024;

#[derive(Clone, Copy, PartialEq, Eq)]
enum State { Start, Bare, Quoted, Closed }

fn invalid(message: &'static str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, message)
}

pub fn read_record<R: BufRead>(reader: &mut R) -> io::Result<Option<Vec<String>>> {
    let mut state = State::Start;
    let mut fields = Vec::new();
    let mut field = Vec::new();
    let mut count = 0;
    loop {
        let byte = reader.fill_buf()?.first().copied();
        let Some(b) = byte else {
            if count == 0 { return Ok(None); }
            if state == State::Quoted { return Err(invalid("unterminated CSV quote")); }
            finish(&mut fields, &mut field)?;
            return Ok(Some(fields));
        };
        reader.consume(1);
        count += 1;
        if count > MAX_RECORD { return Err(invalid("CSV record limit exceeded")); }
        if state != State::Quoted && (b == b'\n' || b == b'\r') {
            if b == b'\r' {
                if reader.fill_buf()?.first() != Some(&b'\n') {
                    return Err(invalid("CSV CR must be followed by LF"));
                }
                reader.consume(1);
                if count == MAX_RECORD { return Err(invalid("CSV record limit exceeded")); }
            }
            finish(&mut fields, &mut field)?;
            return Ok(Some(fields));
        }
        if state != State::Quoted && b == b',' {
            finish(&mut fields, &mut field)?;
            state = State::Start;
            continue;
        }
        match (state, b) {
            (State::Start, b'"') => state = State::Quoted,
            (State::Quoted, b'"') => state = State::Closed,
            (State::Closed, b'"') => { append(&mut field, b)?; state = State::Quoted; }
            (State::Bare, b'"') | (State::Closed, _) => return Err(invalid("invalid CSV quote")),
            (State::Quoted, _) => append(&mut field, b)?,
            (_, _) => { append(&mut field, b)?; state = State::Bare; }
        }
    }
}

fn append(field: &mut Vec<u8>, b: u8) -> io::Result<()> {
    if field.len() == MAX_FIELD { return Err(invalid("CSV field limit exceeded")); }
    field.push(b);
    Ok(())
}

fn finish(fields: &mut Vec<String>, field: &mut Vec<u8>) -> io::Result<()> {
    if fields.len() == MAX_COLUMNS { return Err(invalid("CSV column limit exceeded")); }
    fields.push(String::from_utf8(std::mem::take(field)).map_err(|_| invalid("invalid CSV UTF-8"))?);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn multiline_and_escaped_quotes() {
        let mut r = io::BufReader::with_capacity(1, "نام,شناسه\r\n\"علي,\n\"\"الف\"\"\",۰۰۱\r\n".as_bytes());
        assert_eq!(read_record(&mut r).unwrap().unwrap(), vec!["نام", "شناسه"]);
        assert_eq!(read_record(&mut r).unwrap().unwrap(), vec!["علي,\n\"الف\"", "۰۰۱"]);
        assert!(read_record(&mut r).unwrap().is_none());
    }
    #[test]
    fn malformed_and_limits() {
        for data in [b"\"a".as_slice(), b"a\"b", b"\"a\"x", b"a\rb", b"\xff"] {
            assert!(read_record(&mut &data[..]).is_err());
        }
        assert!(read_record(&mut &vec![b'a'; MAX_FIELD+1][..]).is_err());
        assert!(read_record(&mut &vec![b','; MAX_COLUMNS][..]).is_err());
        let data = format!("{0},{0},{0},{0}", "a".repeat(MAX_FIELD));
        assert!(read_record(&mut data.as_bytes()).is_err());
    }
    #[test]
    fn empty_and_final_fields() {
        let mut r = &b",\nlast,"[..];
        assert_eq!(read_record(&mut r).unwrap().unwrap(), vec!["", ""]);
        assert_eq!(read_record(&mut r).unwrap().unwrap(), vec!["last", ""]);
        assert!(read_record(&mut r).unwrap().is_none());
    }
}
