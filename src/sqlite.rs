//! Read-only inspection of offline, rollback-mode SQLite snapshots.
use rusqlite::{limits::Limit, types::ValueRef, Connection, OpenFlags};
use std::io::{self, Read};
use std::path::Path;

pub const MAX_TABLES: usize = 1024;
pub const MAX_ROWS: usize = 100_000;
pub const MAX_COLUMNS: usize = 1024;
pub const MAX_TEXT_BYTES: usize = 256 * 1024;
const MAX_NAME_BYTES: usize = 4096;

fn invalid(message: &'static str) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, message)
}
fn db<T>(result: rusqlite::Result<T>) -> io::Result<T> {
    result.map_err(|_| invalid("SQLite operation failed or exceeded limits"))
}
fn open_snapshot(path: &Path) -> io::Result<Connection> {
    let path = path.canonicalize().map_err(|_| invalid("invalid snapshot path"))?;
    if !path.is_file() { return Err(invalid("snapshot must be a regular file")); }
    for suffix in ["-wal", "-shm", "-journal"] {
        let mut sidecar = path.as_os_str().to_os_string();
        sidecar.push(suffix);
        if Path::new(&sidecar).try_exists().map_err(|_| invalid("cannot check snapshot sidecars"))? {
            return Err(invalid("snapshot has SQLite sidecars; use an offline backup"));
        }
    }
    let mut header = [0u8; 100];
    std::fs::File::open(&path).and_then(|mut file| file.read_exact(&mut header))
        .map_err(|_| invalid("cannot read SQLite snapshot header"))?;
    if &header[..16] != b"SQLite format 3\0" || header[18] != 1 || header[19] != 1 {
        return Err(invalid("expected a standalone rollback-mode SQLite snapshot"));
    }
    let conn = db(Connection::open_with_flags(path, OpenFlags::SQLITE_OPEN_READ_ONLY | OpenFlags::SQLITE_OPEN_NO_MUTEX))?;
    db(conn.pragma_update(None, "query_only", true))?;
    db(conn.pragma_update(None, "trusted_schema", false))?;
    db(conn.set_limit(Limit::SQLITE_LIMIT_LENGTH, 1024 * 1024))?;
    db(conn.set_limit(Limit::SQLITE_LIMIT_COLUMN, MAX_COLUMNS as i32))?;
    Ok(conn)
}

#[derive(Debug)]
pub struct Table {
    pub name: String,
    pub columns: usize,
}

pub fn discover(path: &Path) -> io::Result<Vec<Table>> {
    let conn = open_snapshot(path)?;
    let mut stmt = db(conn.prepare("SELECT name, ncol FROM pragma_table_list WHERE schema='main' AND type='table' AND substr(name,1,7) <> 'sqlite_' ORDER BY name COLLATE BINARY LIMIT 1025"))?;
    let mut rows = db(stmt.query([]))?;
    let mut tables = Vec::new();
    while let Some(row) = db(rows.next())? {
        let name: String = db(row.get(0))?;
        let columns: usize = db(row.get(1))?;
        if tables.len() == MAX_TABLES || name.len() > MAX_NAME_BYTES || columns > MAX_COLUMNS {
            return Err(invalid("SQLite schema limit exceeded"));
        }
        tables.push(Table { name, columns });
    }
    Ok(tables)
}

pub fn audit_table(
    path: &Path, table: &str,
    mut emit: impl FnMut(usize, usize, crate::Finding) -> io::Result<()>,
) -> io::Result<bool> {
    if table.is_empty() || table.len() > MAX_NAME_BYTES || table.contains('\0') {
        return Err(invalid("invalid table name"));
    }
    let conn = open_snapshot(path)?;
    let allowed: bool = db(conn.query_row(
        "SELECT EXISTS(SELECT 1 FROM pragma_table_list WHERE schema='main' AND type='table' AND substr(name,1,7) <> 'sqlite_' AND name=?1 COLLATE BINARY)",
        [table], |row| row.get(0)))?;
    if !allowed { return Err(invalid("ordinary table not found")); }
    // Only a verified table identifier enters SQL; double quotes are escaped.
    let quoted = table.replace('"', "\"\"");
    let sql = format!("SELECT * FROM main.\"{}\" LIMIT {}", quoted, MAX_ROWS + 1);
    let mut stmt = db(conn.prepare(&sql))?;
    let columns = stmt.column_count();
    if columns > MAX_COLUMNS { return Err(invalid("SQLite column limit exceeded")); }
    let mut rows = db(stmt.query([]))?;
    let mut record = 0usize;
    let mut found = false;
    while let Some(row) = db(rows.next())? {
        record += 1;
        if record > MAX_ROWS { return Err(invalid("SQLite row limit exceeded")); }
        for i in 0..columns {
            if let ValueRef::Text(bytes) = db(row.get_ref(i))? {
                if bytes.len() > MAX_TEXT_BYTES { return Err(invalid("SQLite text limit exceeded")); }
                let value = std::str::from_utf8(bytes).map_err(|_| invalid("invalid SQLite UTF-8"))?;
                for finding in crate::audit(value) {
                    found = true;
                    emit(record, i + 1, finding)?;
                }
            }
        }
    }
    Ok(found)
}
