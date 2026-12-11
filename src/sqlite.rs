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
    discover_connection(&conn)
}

fn discover_connection(conn: &Connection) -> io::Result<Vec<Table>> {
    let mut stmt = db(conn.prepare("SELECT name, ncol FROM pragma_table_list WHERE schema='main' AND type='table' AND substr(name,1,7) <> 'sqlite_' ORDER BY name COLLATE BINARY LIMIT 1025"))?;
    let mut rows = db(stmt.query([]))?;
    let mut tables = Vec::new();
    while let Some(row) = db(rows.next())? {
        let name: String = db(row.get(0))?;
        let count: i64 = db(row.get(1))?;
        let columns = usize::try_from(count).map_err(|_| invalid("invalid SQLite column count"))?;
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


pub const MAX_RELATION_PARTS: usize = 16_384;

#[derive(Debug)]
pub struct Relation {
    pub child: usize,
    pub parent: Option<usize>,
    pub constraint: i64,
    pub columns: usize,
}

#[derive(Debug)]
pub struct Graph {
    pub primary_key_columns: Vec<usize>,
    pub relations: Vec<Relation>,
}

/// Reports only declared relations. No row scan or migration.
pub fn graph(path: &Path) -> io::Result<Graph> {
    let conn = open_snapshot(path)?;
    let tables = discover_connection(&conn)?;
    let mut primary_key_columns = Vec::new();
    let mut relations: Vec<Relation> = Vec::new();
    let mut parts = 0usize;
    for (i, table) in tables.iter().enumerate() {
        let count: i64 = db(conn.query_row(
            "SELECT count(*) FROM pragma_table_xinfo(?1, 'main') WHERE pk > 0",
            [&table.name], |r| r.get(0)))?;
        let count = usize::try_from(count).map_err(|_| invalid("invalid primary key count"))?;
        if count > table.columns { return Err(invalid("invalid primary key count")); }
        primary_key_columns.push(count);
        let mut stmt = db(conn.prepare(
            "SELECT id, seq, \"table\" FROM pragma_foreign_key_list(?1, 'main') ORDER BY id, seq"))?;
        let mut rows = db(stmt.query([&table.name]))?;
        while let Some(row) = db(rows.next())? {
            parts += 1;
            if parts > MAX_RELATION_PARTS { return Err(invalid("SQLite relationship limit exceeded")); }
            let id: i64 = db(row.get(0))?;
            let seq: i64 = db(row.get(1))?;
            let target: String = db(row.get(2))?;
            if id < 0 || seq < 0 || target.len() > MAX_NAME_BYTES {
                return Err(invalid("invalid SQLite relationship metadata"));
            }
            let parent = tables.iter().position(|t| t.name.eq_ignore_ascii_case(&target)).map(|n| n+1);
            if seq == 0 {
                relations.push(Relation { child: i+1, parent, constraint: id, columns: 1 });
            } else {
                let previous = relations.last_mut().ok_or_else(|| invalid("invalid SQLite foreign key sequence"))?;
                if previous.child != i+1 || previous.constraint != id || previous.parent != parent ||
                    i64::try_from(previous.columns).ok() != Some(seq) {
                    return Err(invalid("invalid SQLite foreign key sequence"));
                }
                previous.columns += 1;
            }
        }
    }
    Ok(Graph { primary_key_columns, relations })
}


/// Conservative metadata-only dependency plan. Tables blocked by missing
/// parents or cycles (including their dependents) are never scheduled.
pub fn dependency_plan(graph: &Graph) -> io::Result<(Vec<usize>, Vec<usize>)> {
    let n = graph.primary_key_columns.len();
    if n > MAX_TABLES || graph.relations.len() > MAX_RELATION_PARTS {
        return Err(invalid("dependency graph limit exceeded"));
    }
    let mut pending = vec![0usize; n];
    let mut children = vec![Vec::new(); n];
    for edge in &graph.relations {
        let child = edge.child.checked_sub(1).filter(|i| *i < n)
            .ok_or_else(|| invalid("invalid child ordinal"))?;
        pending[child] += 1;
        if let Some(parent) = edge.parent {
            let parent = parent.checked_sub(1).filter(|i| *i < n)
                .ok_or_else(|| invalid("invalid parent ordinal"))?;
            children[parent].push(child);
        }
    }
    let mut ready: std::collections::BTreeSet<usize> =
        (0..n).filter(|&i| pending[i] == 0).collect();
    let mut order = Vec::new();
    while let Some(i) = ready.pop_first() {
        order.push(i + 1);
        for &child in &children[i] {
            pending[child] -= 1;
            if pending[child] == 0 { ready.insert(child); }
        }
    }
    let blocked = (0..n).filter(|&i| pending[i] != 0).map(|i| i + 1).collect();
    Ok((order, blocked))
}


pub const MAX_FK_VIOLATIONS: usize = 100_000;
pub const MAX_FK_CHECK_ROWS: usize = 100_000;

#[derive(Debug, PartialEq, Eq)]
pub struct ForeignKeyViolation {
    pub child: usize,
    pub parent: usize,
    pub constraint: i64,
    pub count: usize,
}

/// Check declared foreign keys in ordinary tables of a trusted offline snapshot.
/// Row identifiers and raw table names never leave this function.
pub fn check_foreign_keys(path: &Path) -> io::Result<Vec<ForeignKeyViolation>> {
    let conn = open_snapshot(path)?;
    let tables = discover_connection(&conn)?;
    let mut total_rows = 0usize;
    let mut total_violations = 0usize;
    let mut groups = std::collections::BTreeMap::<(usize, usize, i64), usize>::new();
    for (i, table) in tables.iter().enumerate() {
        let quoted = table.name.replace('"', "\"\"");
        // Count only up to the remaining budget plus one before scanning constraints.
        let remaining = MAX_FK_CHECK_ROWS - total_rows;
        let sql = format!("SELECT count(*) FROM (SELECT 1 FROM main.\"{}\" LIMIT {})", quoted, remaining + 1);
        let count: i64 = db(conn.query_row(&sql, [], |row| row.get(0)))?;
        let count = usize::try_from(count).map_err(|_| invalid("invalid SQLite row count"))?;
        if count > remaining { return Err(invalid("foreign key row budget exceeded")); }
        total_rows += count;
        let mut stmt = db(conn.prepare(
            "SELECT \"table\", parent, fkid FROM pragma_foreign_key_check(?1, 'main') LIMIT ?2"))?;
        let limit = (MAX_FK_VIOLATIONS - total_violations + 1) as i64;
        let mut rows = db(stmt.query(rusqlite::params![table.name, limit]))?;
        while let Some(row) = db(rows.next())? {
            total_violations += 1;
            if total_violations > MAX_FK_VIOLATIONS { return Err(invalid("foreign key violation limit exceeded")); }
            let child_name: String = db(row.get(0))?;
            let parent_name: String = db(row.get(1))?;
            let constraint: i64 = db(row.get(2))?;
            if !child_name.eq_ignore_ascii_case(&table.name) || constraint < 0 ||
                parent_name.len() > MAX_NAME_BYTES {
                return Err(invalid("invalid foreign key diagnostic"));
            }
            let parent = tables.iter().position(|t| t.name.eq_ignore_ascii_case(&parent_name))
                .ok_or_else(|| invalid("foreign key parent is missing or unsupported"))? + 1;
            *groups.entry((i+1, parent, constraint)).or_insert(0) += 1;
        }
    }
    Ok(groups.into_iter().map(|((child,parent,constraint),count)| ForeignKeyViolation {
        child,parent,constraint,count
    }).collect())
}


#[derive(Debug, PartialEq, Eq)]
pub struct DependencyDiagnostics {
    pub cycles: Vec<Vec<usize>>,
    pub missing_parent: Vec<usize>,
    pub blocked_dependents: Vec<usize>,
}

/// Distinguish strongly connected components from downstream blocked tables.
/// Iterative reachability over a bounded graph; never recurse on input.
pub fn dependency_diagnostics(graph: &Graph) -> io::Result<DependencyDiagnostics> {
    let (_, blocked) = dependency_plan(graph)?;
    let n = graph.primary_key_columns.len();
    let mut parents = vec![Vec::new(); n];
    let mut missing = vec![false; n];
    for edge in &graph.relations {
        if let Some(parent) = edge.parent {
            parents[edge.child - 1].push(parent - 1);
        } else {
            missing[edge.child - 1] = true;
        }
    }
    fn reachable(start: usize, edges: &[Vec<usize>]) -> Vec<bool> {
        let mut seen = vec![false; edges.len()];
        let mut stack = vec![start];
        seen[start] = true;
        while let Some(node) = stack.pop() {
            for &next in &edges[node] {
                if !seen[next] {
                    seen[next] = true;
                    stack.push(next);
                }
            }
        }
        seen
    }
    let mut reverse = vec![Vec::new(); n];
    for (child, links) in parents.iter().enumerate() {
        for &parent in links { reverse[parent].push(child); }
    }
    let mut assigned = vec![false; n];
    let mut in_cycle = vec![false; n];
    let mut cycles = Vec::new();
    for &ordinal in &blocked {
        let node = ordinal - 1;
        if assigned[node] { continue; }
        let forward = reachable(node, &parents);
        let backward = reachable(node, &reverse);
        let component: Vec<_> = (0..n).filter(|&i| forward[i] && backward[i]).collect();
        let cyclic = component.len() > 1 || parents[node].contains(&node);
        for &i in &component {
            assigned[i] = true;
            in_cycle[i] = cyclic;
        }
        if cyclic { cycles.push(component.into_iter().map(|i| i+1).collect()); }
    }
    let missing_parent = (0..n).filter(|&i| missing[i]).map(|i| i+1).collect();
    let blocked_dependents = blocked.into_iter()
        .filter(|&i| !missing[i-1] && !in_cycle[i-1]).collect();
    Ok(DependencyDiagnostics { cycles, missing_parent, blocked_dependents })
}


pub const MAX_SIMULATION_BYTES: usize = 16 * 1024 * 1024;

#[derive(Debug, PartialEq, Eq)]
pub struct Simulation {
    pub scanned: usize,
    pub text_rows: usize,
    pub changed: usize,
    pub collision_groups: usize,
    pub rollback_verified: bool,
}

/// Rehearse a conservative normalization in an isolated in-memory staging table.
/// This deliberately does not execute source triggers or reproduce source constraints.
pub fn simulate_normalization(path: &Path, table: &str, column: &str, digits: crate::DigitPolicy) -> io::Result<Simulation> {
    if [table, column].iter().any(|name| name.is_empty() || name.len() > MAX_NAME_BYTES || name.contains('\0')) {
        return Err(invalid("invalid simulation identifier"));
    }
    let source = open_snapshot(path)?;
    if !discover_connection(&source)?.iter().any(|t| t.name == table) {
        return Err(invalid("ordinary table not found"));
    }
    let allowed: bool = db(source.query_row(
        "SELECT EXISTS(SELECT 1 FROM pragma_table_xinfo(?1,'main') WHERE name=?2 COLLATE BINARY AND hidden=0)",
        [table,column], |r| r.get(0)))?;
    if !allowed { return Err(invalid("ordinary column not found")); }

    let mut stage = db(Connection::open_in_memory())?;
    db(stage.pragma_update(None, "temp_store", "MEMORY"))?;
    db(stage.pragma_update(None, "trusted_schema", false))?;
    db(stage.execute_batch("CREATE TABLE staging(
        ordinal INTEGER PRIMARY KEY,
        original TEXT NOT NULL COLLATE BINARY,
        proposed TEXT NOT NULL COLLATE BINARY,
        working TEXT NOT NULL COLLATE BINARY
    )"))?;
    let sql = format!("SELECT \"{}\" FROM main.\"{}\" LIMIT {}", column.replace('"',"\"\""), table.replace('"',"\"\""), MAX_ROWS+1);
    let mut stmt = db(source.prepare(&sql))?;
    let mut rows = db(stmt.query([]))?;
    let mut scanned = 0usize;
    let mut text_rows = 0usize;
    let mut changed = 0usize;
    let mut bytes = 0usize;
    {
        let load = db(stage.transaction())?;
        {
            let mut insert = db(load.prepare("INSERT INTO staging(original,proposed,working) VALUES(?1,?2,?1)"))?;
            while let Some(row) = db(rows.next())? {
                scanned += 1;
                if scanned > MAX_ROWS { return Err(invalid("simulation row limit exceeded")); }
                if let ValueRef::Text(raw) = db(row.get_ref(0))? {
                    if raw.len() > MAX_TEXT_BYTES { return Err(invalid("simulation text limit exceeded")); }
                    let original = std::str::from_utf8(raw).map_err(|_| invalid("invalid SQLite UTF-8"))?;
                    let proposed = crate::normalize(original, digits);
                    let charge = original.len().checked_mul(2).and_then(|n| n.checked_add(proposed.len()))
                        .ok_or_else(|| invalid("simulation byte budget exceeded"))?;
                    if charge > MAX_SIMULATION_BYTES - bytes { return Err(invalid("simulation byte budget exceeded")); }
                    bytes += charge;
                    text_rows += 1;
                    if original != proposed { changed += 1; }
                    db(insert.execute(rusqlite::params![original,proposed]))?;
                }
            }
        }
        db(load.commit())?;
    }
    let collision_groups: i64 = db(stage.query_row(
        "SELECT count(*) FROM (SELECT proposed FROM staging GROUP BY proposed COLLATE BINARY HAVING count(DISTINCT original COLLATE BINARY)>1)",
        [], |r| r.get(0)))?;
    {
        let tx = db(stage.transaction())?;
        let affected = db(tx.execute("UPDATE staging SET working=proposed WHERE working<>proposed COLLATE BINARY", []))?;
        let mismatch: i64 = db(tx.query_row("SELECT count(*) FROM staging WHERE working<>proposed COLLATE BINARY", [], |r| r.get(0)))?;
        if affected != changed || mismatch != 0 { return Err(invalid("simulation update verification failed")); }
        db(tx.rollback())?;
    }
    let (count, mismatch): (i64,i64) = db(stage.query_row(
        "SELECT count(*), coalesce(sum(CASE WHEN working<>original COLLATE BINARY THEN 1 ELSE 0 END),0) FROM staging",
        [], |r| Ok((r.get(0)?,r.get(1)?))))?;
    if usize::try_from(count).ok() != Some(text_rows) || mismatch != 0 {
        return Err(invalid("simulation rollback verification failed"));
    }
    Ok(Simulation { scanned,text_rows,changed,
        collision_groups:usize::try_from(collision_groups).map_err(|_| invalid("invalid collision count"))?,
        rollback_verified:true })
}


pub const MAX_COPY_BYTES: u64 = 32 * 1024 * 1024;

#[derive(Debug)]
pub struct ConstraintRehearsal {
    pub scanned: usize,
    pub text_rows: usize,
    pub changed: usize,
    pub constraint_blocked: bool,
    pub rollback_verified: bool,
}

fn quote_identifier(name: &str) -> String {
    format!("\"{}\"", name.replace('"',"\"\""))
}

fn copy_integrity(conn: &Connection) -> io::Result<()> {
    // Never return the raw SQLite diagnostic, which can contain identifiers.
    let result: String = db(conn.query_row("PRAGMA main.integrity_check(1)", [], |r| r.get(0)))?;
    if result != "ok" { return Err(invalid("copy integrity check failed")); }
    let has_fk: bool = db(conn.query_row("SELECT EXISTS(SELECT 1 FROM pragma_foreign_key_check LIMIT 1)", [], |r| r.get(0)))?;
    if has_fk { return Err(invalid("copy foreign key check failed")); }
    Ok(())
}

/// Rehearse one column on an independent full database copy. Deliberately
/// rejects triggers, virtual tables and cascading/side-effecting FK updates.
/// Source is a trusted, static offline snapshot, never a migration destination.
pub fn rehearse_constraints(path: &Path, table: &str, column: &str, digits: crate::DigitPolicy) -> io::Result<ConstraintRehearsal> {
    process_constraints(path,table,column,digits,None)
}

/// Create a new normalized database copy, never overwrite a file.
/// Requires a trusted static source and private, trusted destination directory.
pub fn export_normalized_copy(path: &Path, table: &str, column: &str, digits: crate::DigitPolicy, output: &Path) -> io::Result<ConstraintRehearsal> {
    process_constraints(path,table,column,digits,Some(output))
}

fn process_constraints(path: &Path, table: &str, column: &str, digits: crate::DigitPolicy, output: Option<&Path>) -> io::Result<ConstraintRehearsal> {
    use rusqlite::backup::{Backup, StepResult};
    if [table,column].iter().any(|name| name.is_empty() || name.len()>MAX_NAME_BYTES || name.contains('\0')) {
        return Err(invalid("invalid rehearsal identifier"));
    }
    let source = open_snapshot(path)?;
    let len = std::fs::metadata(path).map_err(|_| invalid("invalid snapshot size"))?.len();
    let page_size: i64 = db(source.query_row("PRAGMA main.page_size",[],|r| r.get(0)))?;
    let page_count: i64 = db(source.query_row("PRAGMA main.page_count",[],|r| r.get(0)))?;
    let page_size=u64::try_from(page_size).ok().filter(|n|*n>0).ok_or_else(||invalid("invalid SQLite page size"))?;
    let page_count=u64::try_from(page_count).ok().filter(|n|*n>0).ok_or_else(||invalid("invalid SQLite page count"))?;
    if len>MAX_COPY_BYTES || page_size.checked_mul(page_count).filter(|n| *n<=MAX_COPY_BYTES).is_none() {
        return Err(invalid("rehearsal copy size limit exceeded"));
    }
    let mut copy = db(Connection::open_in_memory())?;
    {
        let backup = db(Backup::new(&source,&mut copy))?;
        // Static bounded snapshot only: fail rather than retry busy or locked.
        if !matches!(db(backup.step(-1))?,StepResult::Done) {
            return Err(invalid("snapshot copy did not complete"));
        }
    }
    db(copy.pragma_update(None,"trusted_schema",false))?;
    db(copy.pragma_update(None,"temp_store","MEMORY"))?;
    db(copy.pragma_update(None,"foreign_keys",true))?;
    db(copy.pragma_update(None,"ignore_check_constraints",false))?;
    db(copy.set_limit(Limit::SQLITE_LIMIT_LENGTH,1024*1024))?;
    db(copy.set_limit(Limit::SQLITE_LIMIT_COLUMN,MAX_COLUMNS as i32))?;
    let fk_on:bool=db(copy.query_row("PRAGMA foreign_keys",[],|r|r.get(0)))?;
    let unsafe_schema:bool=db(copy.query_row(
        "SELECT EXISTS(SELECT 1 FROM main.sqlite_schema WHERE type='trigger') OR EXISTS(SELECT 1 FROM pragma_table_list WHERE schema='main' AND type IN ('virtual','shadow'))",
        [],|r|r.get(0)))?;
    if !fk_on || unsafe_schema {return Err(invalid("unsupported rehearsal schema"));}
    let tables=discover_connection(&copy)?;
    if !tables.iter().any(|t|t.name==table) {return Err(invalid("ordinary table not found"));}
    // Bound the entire copy's ordinary row count and declared FK components.
    // Reject update actions that could implicitly change other records.
    let mut total=0usize;
    let mut relation_parts=0usize;
    for t in &tables {
        let sql=format!("SELECT count(*) FROM (SELECT 1 FROM main.{} LIMIT {})",quote_identifier(&t.name),MAX_ROWS-total+1);
        let count:i64=db(copy.query_row(&sql,[],|r|r.get(0)))?;
        let count=usize::try_from(count).map_err(|_|invalid("invalid row count"))?;
        if count>MAX_ROWS-total {return Err(invalid("rehearsal total row limit exceeded"));}
        total+=count;
        let mut stmt=db(copy.prepare("SELECT \"table\",on_update FROM pragma_foreign_key_list(?1,'main')"))?;
        let mut rows=db(stmt.query([&t.name]))?;
        while let Some(r)=db(rows.next())? {
            relation_parts+=1;
            let parent:String=db(r.get(0))?;
            let action:String=db(r.get(1))?;
            if relation_parts>MAX_RELATION_PARTS || !matches!(action.as_str(),"NO ACTION"|"RESTRICT") ||
                !tables.iter().any(|x|x.name.eq_ignore_ascii_case(&parent)) {
                return Err(invalid("unsupported rehearsal foreign key"));
            }
        }
    }
    copy_integrity(&copy)?;
    let rowid_table:bool=db(copy.query_row(
        "SELECT EXISTS(SELECT 1 FROM pragma_table_list WHERE schema='main' AND type='table' AND name=?1 COLLATE BINARY AND wr=0)",
        [table],|r|r.get(0)))?;
    let allowed:bool=db(copy.query_row(
        "SELECT EXISTS(SELECT 1 FROM pragma_table_xinfo(?1,'main') WHERE name=?2 COLLATE BINARY AND hidden=0)",
        [table,column],|r|r.get(0)))?;
    if !rowid_table || !allowed {return Err(invalid("rehearsal requires a rowid table and ordinary column"));}
    let mut alias=None;
    for candidate in ["rowid","_rowid_","oid"] {
        let shadowed:bool=db(copy.query_row(
            "SELECT EXISTS(SELECT 1 FROM pragma_table_xinfo(?1,'main') WHERE name=?2 COLLATE NOCASE)",
            [table,candidate],|r|r.get(0)))?;
        if !shadowed {alias=Some(candidate);break;}
    }
    let alias=alias.ok_or_else(||invalid("no unshadowed rowid alias"))?;
    let quoted_table=quote_identifier(table);
    let quoted_col=quote_identifier(column);
    let quoted_row=quote_identifier(alias);
    let select=format!("SELECT {quoted_row},{quoted_col} FROM main.{quoted_table} ORDER BY {quoted_row} LIMIT {}",MAX_ROWS+1);
    let update=format!("UPDATE OR ABORT main.{quoted_table} SET {quoted_col}=?1 WHERE {quoted_row}=?2");
    let inspect=format!("SELECT {quoted_col} FROM main.{quoted_table} WHERE {quoted_row}=?1");
    let mut records:Vec<(i64,String,String)>=Vec::new();
    let mut scanned=0usize;
    let mut bytes=0usize;
    {
        let mut stmt=db(copy.prepare(&select))?;
        let mut rows=db(stmt.query([]))?;
        while let Some(r)=db(rows.next())? {
            scanned+=1;
            if scanned>MAX_ROWS {return Err(invalid("rehearsal row limit exceeded"));}
            let key:i64=db(r.get(0))?;
            if let ValueRef::Text(raw)=db(r.get_ref(1))? {
                if raw.len()>MAX_TEXT_BYTES {return Err(invalid("rehearsal text limit exceeded"));}
                let original=std::str::from_utf8(raw).map_err(|_|invalid("invalid SQLite UTF-8"))?;
                let proposed=crate::normalize(original,digits);
                let charge=original.len().checked_add(proposed.len()).ok_or_else(||invalid("rehearsal text budget exceeded"))?;
                if charge>MAX_SIMULATION_BYTES-bytes {return Err(invalid("rehearsal text budget exceeded"));}
                bytes+=charge;
                records.push((key,original.to_owned(),proposed));
            }
        }
    }
    let changed=records.iter().filter(|(_,a,b)|a!=b).count();
    let mut constraint_blocked=false;
    {
        let tx=db(copy.transaction())?;
        for (key,original,proposed) in &records {
            if original==proposed {continue;}
            match tx.execute(&update,rusqlite::params![proposed,key]) {
                Ok(1)=>{},
                Err(rusqlite::Error::SqliteFailure(error,_)) if error.code==rusqlite::ErrorCode::ConstraintViolation=>{
                    constraint_blocked=true;
                    break;
                },
                _=>return Err(invalid("copy update failed")),
            }
        }
        if !constraint_blocked {
            // Deferred foreign-key constraints must be checked before rollback;
            // otherwise an apparently successful UPDATE could fail at COMMIT.
            constraint_blocked=db(tx.query_row("SELECT EXISTS(SELECT 1 FROM pragma_foreign_key_check LIMIT 1)",[],|r|r.get(0)))?;
            if !constraint_blocked {
                for (key,_,proposed) in &records {
                    let actual:String=db(tx.query_row(&inspect,[key],|r|r.get(0)))?;
                    if actual!=*proposed {return Err(invalid("copy update verification failed"));}
                }
            }
        }
        db(tx.rollback())?;
    }
    let count:i64=db(copy.query_row(&format!("SELECT count(*) FROM main.{quoted_table}"),[],|r|r.get(0)))?;
    if usize::try_from(count).ok()!=Some(scanned) {return Err(invalid("copy rollback row count mismatch"));}
    for (key,original,_) in &records {
        let actual:String=db(copy.query_row(&inspect,[key],|r|r.get(0)))?;
        if actual!=*original {return Err(invalid("copy rollback verification failed"));}
    }
    copy_integrity(&copy)?;
    if let Some(output) = output {
        if constraint_blocked {return Err(invalid("copy export blocked by constraints"));}
        // Conservative initial export scope: reject generated columns and PK
        // changes, and normalization-induced collisions even if not UNIQUE.
        let generated: bool = db(copy.query_row(
            "SELECT EXISTS(SELECT 1 FROM pragma_table_xinfo(?1,'main') WHERE hidden<>0 OR (name=?2 COLLATE BINARY AND pk>0))",
            [table,column],|r|r.get(0)))?;
        if generated {return Err(invalid("unsupported copy export column"));}
        let mut keys=std::collections::HashMap::<&str,&str>::new();
        for (_,original,proposed) in &records {
            if let Some(previous)=keys.insert(proposed.as_str(),original.as_str()) {
                if previous!=original.as_str() {return Err(invalid("normalization collision in copy export"));}
            }
        }
        // Repeat the verified operation on the independent copy, then commit.
        let tx=db(copy.transaction())?;
        for (key,original,proposed) in &records {
            if original!=proposed && db(tx.execute(&update,rusqlite::params![proposed,key]))?!=1 {
                return Err(invalid("copy export update failed"));
            }
        }
        for (key,_,proposed) in &records {
            let actual:String=db(tx.query_row(&inspect,[key],|r|r.get(0)))?;
            if actual!=*proposed {return Err(invalid("copy export value mismatch"));}
        }
        let count:i64=db(tx.query_row(&format!("SELECT count(*) FROM main.{quoted_table}"),[],|r|r.get(0)))?;
        if usize::try_from(count).ok()!=Some(scanned) {return Err(invalid("copy export row count mismatch"));}
        copy_integrity(&tx)?;
        db(tx.commit())?;
        copy_integrity(&copy)?;
        let pages:i64=db(copy.query_row("PRAGMA main.page_count",[],|r|r.get(0)))?;
        let size:u64=u64::try_from(pages).ok().and_then(|n|n.checked_mul(page_size)).ok_or_else(||invalid("copy export size invalid"))?;
        if size>MAX_COPY_BYTES {return Err(invalid("copy export exceeds size limit"));}
        for suffix in ["-wal","-shm","-journal"] {
            let mut sidecar=output.as_os_str().to_os_string();
            sidecar.push(suffix);
            if Path::new(&sidecar).try_exists().map_err(|_|invalid("cannot check output sidecars"))? {
                return Err(invalid("output has SQLite sidecars"));
            }
        }
        // Exclusive reservation: never open an existing database for writing.
        let mut options=std::fs::OpenOptions::new();
        options.write(true).create_new(true);
        #[cfg(unix)]
        {
            use std::os::unix::fs::OpenOptionsExt;
            options.mode(0o600);
        }
        drop(options.open(output).map_err(|_|invalid("cannot create new output file"))?);
        let saved=(|| -> io::Result<()> {
            let mut dest=db(Connection::open_with_flags(output,OpenFlags::SQLITE_OPEN_READ_WRITE | OpenFlags::SQLITE_OPEN_NO_MUTEX))?;
            {
                let backup=db(Backup::new(&copy,&mut dest))?;
                if !matches!(db(backup.step(-1))?,StepResult::Done) {return Err(invalid("copy export backup incomplete"));}
            }
            db(dest.pragma_update(None,"trusted_schema",false))?;
            db(dest.pragma_update(None,"query_only",true))?;
            copy_integrity(&dest)?;
            drop(dest);
            std::fs::OpenOptions::new().write(true).open(output).and_then(|f| f.sync_all()).map_err(|_|invalid("copy export sync failed"))?;
            Ok(())
        })();
        if saved.is_err() {let _=std::fs::remove_file(output);}
        saved?;
    }
    Ok(ConstraintRehearsal{scanned,text_rows:records.len(),changed,constraint_blocked,rollback_verified:true})
}
