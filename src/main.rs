#![forbid(unsafe_code)]
use std::io::{self, BufRead, Write};

const MAX_LINE_BYTES: usize = 1024 * 1024;

fn bounded_line<R: BufRead>(reader: &mut R, line: &mut Vec<u8>) -> io::Result<bool> {
    line.clear();
    loop {
        let chunk = reader.fill_buf()?;
        if chunk.is_empty() { return Ok(!line.is_empty()); }
        let end = chunk.iter().position(|&b| b == b'\n');
        let n = end.map_or(chunk.len(), |i| i + 1);
        if n > MAX_LINE_BYTES - line.len() {
            return Err(io::Error::new(io::ErrorKind::InvalidData, "line exceeds 1048576 bytes (including newline)"));
        }
        line.extend_from_slice(&chunk[..n]);
        reader.consume(n);
        if end.is_some() { return Ok(true); }
    }
}

fn run() -> io::Result<bool> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    if args.as_slice() == ["--version"] {
        writeln!(io::stdout().lock(), "farsiintegrity {}", env!("CARGO_PKG_VERSION"))?;
        return Ok(false);
    }
    if let [cmd, flag, path] = args.as_slice() {
        if cmd == "discover-sqlite" && flag == "--db" { return discover_sqlite(path, false); }
        if cmd == "graph-sqlite" && flag == "--db" { return graph_sqlite(path); }
        if cmd == "plan-sqlite" && flag == "--db" { return plan_sqlite(path); }
        if cmd == "check-fk-sqlite" && flag == "--db" { return check_fk_sqlite(path); }
    }
    if let [cmd, flag, path, names] = args.as_slice() {
        if cmd == "discover-sqlite" && flag == "--db" && names == "--names" { return discover_sqlite(path, true); }
    }
    if let [cmd, flag, path, table_flag, table] = args.as_slice() {
        if cmd == "audit-sqlite" && flag == "--db" && table_flag == "--table" { return audit_sqlite(path, table); }
    }
    if let [cmd, db_flag, path, table_flag, table, column_flag, column, digits_flag, digits] = args.as_slice() {
        if (cmd == "simulate-sqlite" || cmd == "rehearse-sqlite") && db_flag == "--db" && table_flag == "--table" && column_flag == "--column" && digits_flag == "--digits" {
            let policy = match digits.as_str() {
                "preserve" => farsiintegrity::DigitPolicy::Preserve,
                "ascii" => farsiintegrity::DigitPolicy::Ascii,
                "persian" => farsiintegrity::DigitPolicy::Persian,
                _ => return Err(io::Error::new(io::ErrorKind::InvalidInput,"invalid digit policy")),
            };
            return if cmd == "rehearse-sqlite" { rehearse_sqlite(path,table,column,policy) } else { simulate_sqlite(path,table,column,policy) };
        }
    }
    if let [cmd,db_flag,path,table_flag,table,column_flag,column,digits_flag,digits,out_flag,output] = args.as_slice() {
        if cmd=="export-sqlite-copy" && db_flag=="--db" && table_flag=="--table" && column_flag=="--column" && digits_flag=="--digits" && out_flag=="--output" {
            let policy=match digits.as_str(){
                "preserve"=>farsiintegrity::DigitPolicy::Preserve,
                "ascii"=>farsiintegrity::DigitPolicy::Ascii,
                "persian"=>farsiintegrity::DigitPolicy::Persian,
                _=>return Err(io::Error::new(io::ErrorKind::InvalidInput,"invalid digit policy")),
            };
            let report=farsiintegrity::sqlite::export_normalized_copy(std::path::Path::new(path),table,column,policy,std::path::Path::new(output))?;
            writeln!(io::stdout().lock(),"{}",serde_json::json!({"schema_version":1,"kind":"normalized_copy","source_written":false,"copy_committed":true,"scanned":report.scanned,"text_rows":report.text_rows,"changed":report.changed,"rollback_verified":report.rollback_verified}))?;
            return Ok(false);
        }
    }
    if args.as_slice() == ["audit-jsonl"] { return audit_jsonl(); }
    if args.as_slice() == ["discover-csv"] { return discover_csv(); }
    if args.as_slice() == ["audit-csv"] { return audit_csv(None); }
    if let [cmd, flag, spec] = args.as_slice() {
        if cmd == "candidates-csv" && flag == "--column" {
            let column = spec.parse::<usize>().ok().filter(|n| (1..=farsiintegrity::csv::MAX_COLUMNS).contains(n))
                .ok_or_else(|| io::Error::new(io::ErrorKind::InvalidInput, "invalid candidate column"))?;
            return candidates_csv(column);
        }
        if cmd == "candidates-csv" && flag == "--columns" {
            let columns = spec.split(',').map(str::parse::<usize>).collect::<Result<Vec<_>,_>>()
                .map_err(|_| io::Error::new(io::ErrorKind::InvalidInput,"invalid candidate columns"))?;
            return composite_candidates_csv(&columns);
        }
        if cmd == "audit-csv" && flag == "--schema" {
            let policies = spec.split(',').map(farsiintegrity::rules::Policy::parse)
                .collect::<Option<Vec<_>>>()
                .filter(|p| !p.is_empty() && p.len() <= farsiintegrity::csv::MAX_COLUMNS)
                .ok_or_else(|| io::Error::new(io::ErrorKind::InvalidInput, "invalid schema policy"))?;
            return audit_csv(Some(&policies));
        }
    }
    let json = match args.as_slice() {
        [cmd] if cmd == "audit" => false,
        [cmd, flag] if cmd == "audit" && flag == "--jsonl" => true,
        _ => return Err(io::Error::new(io::ErrorKind::InvalidInput, "usage: farsiintegrity audit [--jsonl] | discover-sqlite --db PATH [--names] | simulate-sqlite --db PATH --table NAME --column NAME --digits preserve|ascii|persian | rehearse-sqlite --db PATH --table NAME --column NAME --digits preserve|ascii|persian | export-sqlite-copy --db PATH --table NAME --column NAME --digits preserve|ascii|persian --output NEW_PATH | check-fk-sqlite --db PATH | plan-sqlite --db PATH | graph-sqlite --db PATH | audit-sqlite --db PATH --table NAME | audit-jsonl | discover-csv | candidates-csv --column N | candidates-csv --columns N,N | audit-csv [--schema text,id,decimal?] (stdin)")),
    };
    let stdin = io::stdin();
    let mut reader = stdin.lock();
    let mut out = io::BufWriter::new(io::stdout().lock());
    let mut found = false;
    let mut line = Vec::new();
    let mut number = 0u64;
    while bounded_line(&mut reader, &mut line)? {
        number += 1;
        let input = std::str::from_utf8(&line)
            .map_err(|_| io::Error::new(io::ErrorKind::InvalidData, "input is not valid UTF-8"))?;
        for f in farsiintegrity::audit(input) {
            found = true;
            if json {
                // Rule IDs are fixed ASCII literals, never user-provided strings.
                writeln!(out, "{{\"schema_version\":1,\"line\":{},\"byte_offset\":{},\"code\":\"{}\"}}", number, f.byte_offset, f.code)?;
            } else {
                writeln!(out, "{}:{}:{}", number, f.byte_offset, f.code)?;
            }
        }
    }
    out.flush()?;
    Ok(found)
}
fn discover_sqlite(path: &str, names: bool) -> io::Result<bool> {
    let tables = farsiintegrity::sqlite::discover(std::path::Path::new(path))?;
    let mut out = io::BufWriter::new(io::stdout().lock());
    for (i, table) in tables.iter().enumerate() {
        let mut report = serde_json::json!({"schema_version":1,"table":i+1,"columns":table.columns});
        if names { report["name"] = serde_json::json!(&table.name); }
        writeln!(out, "{}", report)?;
    }
    out.flush()?;
    Ok(false)
}

fn simulate_sqlite(path: &str, table: &str, column: &str, digits: farsiintegrity::DigitPolicy) -> io::Result<bool> {
    let report = farsiintegrity::sqlite::simulate_normalization(std::path::Path::new(path),table,column,digits)?;
    writeln!(io::stdout().lock(), "{}", serde_json::json!({
        "schema_version":1,"kind":"normalization_simulation","staging_only":true,
        "scanned":report.scanned,"text_rows":report.text_rows,"changed":report.changed,
        "collision_groups":report.collision_groups,"rollback_verified":report.rollback_verified
    }))?;
    Ok(report.changed > 0 || report.collision_groups > 0)
}

fn rehearse_sqlite(path: &str, table: &str, column: &str, digits: farsiintegrity::DigitPolicy) -> io::Result<bool> {
    let report=farsiintegrity::sqlite::rehearse_constraints(std::path::Path::new(path),table,column,digits)?;
    writeln!(io::stdout().lock(),"{}",serde_json::json!({
        "schema_version":1,"kind":"constraint_rehearsal","copy_only":true,
        "scanned":report.scanned,"text_rows":report.text_rows,"changed":report.changed,
        "constraint_blocked":report.constraint_blocked,"rollback_verified":report.rollback_verified
    }))?;
    Ok(report.changed>0||report.constraint_blocked)
}

fn check_fk_sqlite(path: &str) -> io::Result<bool> {
    let violations = farsiintegrity::sqlite::check_foreign_keys(std::path::Path::new(path))?;
    let mut out = io::BufWriter::new(io::stdout().lock());
    for v in &violations {
        writeln!(out, "{}", serde_json::json!({"schema_version":1,"code":"sqlite.foreign-key",
            "child":v.child,"parent":v.parent,"constraint":v.constraint,"count":v.count}))?;
    }
    out.flush()?;
    Ok(!violations.is_empty())
}

fn plan_sqlite(path: &str) -> io::Result<bool> {
    let graph = farsiintegrity::sqlite::graph(std::path::Path::new(path))?;
    let (order, blocked) = farsiintegrity::sqlite::dependency_plan(&graph)?;
    let diagnostics = farsiintegrity::sqlite::dependency_diagnostics(&graph)?;
    writeln!(io::stdout().lock(), "{}", serde_json::json!({
        "schema_version":1,"kind":"dependency_plan","order":order,"blocked":blocked,
        "metadata_only":true,"cycles":diagnostics.cycles,
        "missing_parent":diagnostics.missing_parent,"blocked_dependents":diagnostics.blocked_dependents
    }))?;
    Ok(!blocked.is_empty())
}

fn graph_sqlite(path: &str) -> io::Result<bool> {
    let graph = farsiintegrity::sqlite::graph(std::path::Path::new(path))?;
    let mut out = io::BufWriter::new(io::stdout().lock());
    for (i, count) in graph.primary_key_columns.iter().enumerate() {
        writeln!(out, "{}", serde_json::json!({"schema_version":1,"kind":"table","table":i+1,"primary_key_columns":count}))?;
    }
    for relation in graph.relations {
        writeln!(out, "{}", serde_json::json!({"schema_version":1,"kind":"foreign_key","child":relation.child,"parent":relation.parent,"constraint":relation.constraint,"columns":relation.columns}))?;
    }
    out.flush()?;
    Ok(false)
}

fn audit_sqlite(path: &str, table: &str) -> io::Result<bool> {
    let mut out = io::BufWriter::new(io::stdout().lock());
    let found = farsiintegrity::sqlite::audit_table(std::path::Path::new(path), table, |record, column, finding| {
        writeln!(out, "{{\"schema_version\":1,\"record\":{},\"column\":{},\"byte_offset\":{},\"code\":\"{}\"}}",
            record, column, finding.byte_offset, finding.code)
    })?;
    out.flush()?;
    Ok(found)
}

fn audit_jsonl() -> io::Result<bool> {
    let mut reader = io::stdin().lock();
    let mut out = io::BufWriter::new(io::stdout().lock());
    let mut line = Vec::new();
    let mut record = 0u64;
    let mut found = false;
    while bounded_line(&mut reader, &mut line)? {
        record = record.checked_add(1).ok_or_else(|| io::Error::new(io::ErrorKind::InvalidData, "record count overflow"))?;
        let input = std::str::from_utf8(&line)
            .map_err(|_| io::Error::new(io::ErrorKind::InvalidData, "input is not valid UTF-8"))?;
        let findings = farsiintegrity::jsonl::audit_json_record(input)
            .map_err(|reason| io::Error::new(io::ErrorKind::InvalidData, format!("record {}: {}", record, reason)))?;
        for f in findings {
            found = true;
            writeln!(out, "{{\"schema_version\":1,\"record\":{},\"string_index\":{},\"kind\":\"{}\",\"byte_offset\":{},\"code\":\"{}\"}}", record, f.string_index, f.kind, f.byte_offset, f.code)?;
        }
    }
    out.flush()?;
    Ok(found)
}

fn audit_csv(policies: Option<&[farsiintegrity::rules::Policy]>) -> io::Result<bool> {
    let mut reader = io::stdin().lock();
    let mut out = io::BufWriter::new(io::stdout().lock());
    let mut record = 0u64;
    let mut width = policies.map(|p| p.len());
    let mut found = false;
    while let Some(fields) = farsiintegrity::csv::read_record(&mut reader)? {
        record += 1;
        let expected = *width.get_or_insert(fields.len());
        if fields.len() != expected {
            return Err(io::Error::new(io::ErrorKind::InvalidData, "inconsistent CSV column count"));
        }
        for (index, field) in fields.iter().enumerate() {
            if let Some(code) = policies.and_then(|p| p[index].check(field)) {
                found = true;
                writeln!(out, "{{\"schema_version\":1,\"record\":{},\"column\":{},\"byte_offset\":0,\"code\":\"{}\"}}", record, index+1, code)?;
            }
            for f in farsiintegrity::audit(field) {
                found = true;
                writeln!(out, "{{\"schema_version\":1,\"record\":{},\"column\":{},\"byte_offset\":{},\"code\":\"{}\"}}", record, index+1, f.byte_offset, f.code)?;
            }
        }
    }
    out.flush()?;
    Ok(found)
}

fn candidates_csv(column: usize) -> io::Result<bool> {
    let groups = farsiintegrity::candidates::find_csv_candidates(&mut io::stdin().lock(), column)?;
    let mut out = io::BufWriter::new(io::stdout().lock());
    for (i, group) in groups.iter().enumerate() {
        write!(out, "{{\"schema_version\":1,\"column\":{},\"group\":{},\"records\":[", column, i + 1)?;
        for (j, record) in group.records.iter().enumerate() {
            if j > 0 { write!(out, ",")?; }
            write!(out, "{}", record)?;
        }
        writeln!(out, "]}}")?;
    }
    out.flush()?;
    Ok(!groups.is_empty())
}

fn composite_candidates_csv(columns: &[usize]) -> io::Result<bool> {
    let groups = farsiintegrity::candidates::find_csv_composite_candidates(&mut io::stdin().lock(), columns)?;
    let mut out = io::BufWriter::new(io::stdout().lock());
    for (i, group) in groups.iter().enumerate() {
        writeln!(out,"{}",serde_json::json!({"schema_version":1,"columns":columns,"group":i+1,"records":group.records}))?;
    }
    out.flush()?;
    Ok(!groups.is_empty())
}

fn discover_csv() -> io::Result<bool> {
    let mut reader = io::stdin().lock();
    let mut out = io::BufWriter::new(io::stdout().lock());
    let mut stats: Vec<(u64, u64, u64)> = Vec::new();
    let mut records = 0u64;
    while let Some(fields) = farsiintegrity::csv::read_record(&mut reader)? {
        if records == 0 { stats.resize(fields.len(), (0, 0, 0)); }
        if fields.len() != stats.len() {
            return Err(io::Error::new(io::ErrorKind::InvalidData, "inconsistent CSV column count"));
        }
        records = records.checked_add(1).ok_or_else(|| io::Error::new(io::ErrorKind::InvalidData, "record count overflow"))?;
        for (field, stat) in fields.iter().zip(stats.iter_mut()) {
            if field.is_empty() { stat.0 += 1; continue; }
            let normalized = farsiintegrity::normalize(field, farsiintegrity::DigitPolicy::Ascii);
            if !normalized.is_empty() && normalized.bytes().all(|b| b.is_ascii_digit()) { stat.1 += 1; }
            if normalized.len() > 1 && normalized.starts_with('0') && normalized.bytes().all(|b| b.is_ascii_digit()) { stat.2 += 1; }
        }
    }
    for (i, (empty, digits, leading_zero)) in stats.into_iter().enumerate() {
        writeln!(out, "{{\"schema_version\":1,\"column\":{},\"records\":{},\"empty\":{},\"digit_only\":{},\"leading_zero\":{}}}", i+1, records, empty, digits, leading_zero)?;
    }
    out.flush()?;
    Ok(false)
}

fn main() -> std::process::ExitCode {
    match run() {
        Ok(false) => std::process::ExitCode::SUCCESS,
        Ok(true) => std::process::ExitCode::from(1),
        Err(e) => { eprintln!("{e}"); std::process::ExitCode::from(2) }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn bounded_reader_handles_chunks_and_final_line() {
        let mut r = io::BufReader::with_capacity(2, &b"abc\nxyz"[..]);
        let mut line = Vec::new();
        assert!(bounded_line(&mut r, &mut line).unwrap());
        assert_eq!(line, b"abc\n");
        assert!(bounded_line(&mut r, &mut line).unwrap());
        assert_eq!(line, b"xyz");
        assert!(!bounded_line(&mut r, &mut line).unwrap());
    }
    #[test]
    fn exact_limit_and_overflow() {
        let mut data = vec![b'a'; MAX_LINE_BYTES];
        let mut line = Vec::new();
        assert!(bounded_line(&mut &data[..], &mut line).unwrap());
        data.push(b'\n');
        assert_eq!(bounded_line(&mut &data[..], &mut line).unwrap_err().kind(), io::ErrorKind::InvalidData);
        assert!(line.len() <= MAX_LINE_BYTES);
    }
}
