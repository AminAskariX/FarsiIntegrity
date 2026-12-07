#![forbid(unsafe_code)]
use std::io::{self, BufRead, Write};
fn run() -> io::Result<bool> {
    if std::env::args().skip(1).collect::<Vec<_>>() != ["audit"] {
        return Err(io::Error::new(io::ErrorKind::InvalidInput, "usage: farsiintegrity audit < input.txt"));
    }
    let stdin = io::stdin();
    let mut out = io::BufWriter::new(io::stdout().lock());
    let mut found = false;
    for (i, line) in stdin.lock().lines().enumerate() {
        for f in farsiintegrity::audit(&line?) {
            found = true;
            writeln!(out, "{}:{}:{}", i + 1, f.byte_offset, f.code)?;
        }
    }
    out.flush()?;
    Ok(found)
}
fn main() -> std::process::ExitCode {
    match run() {
        Ok(false) => std::process::ExitCode::SUCCESS,
        Ok(true) => std::process::ExitCode::from(1),
        Err(e) => { eprintln!("{e}"); std::process::ExitCode::from(2) }
    }
}
