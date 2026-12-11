use rusqlite::Connection;
use std::path::PathBuf;
use std::process::Command;
use std::sync::atomic::{AtomicUsize, Ordering};

struct Fixture(PathBuf);
impl Fixture {
    fn new() -> Self {
        static NEXT: AtomicUsize = AtomicUsize::new(0);
        let dir = std::env::temp_dir().join(format!("farsiintegrity-{}-{}", std::process::id(), NEXT.fetch_add(1, Ordering::Relaxed)));
        std::fs::create_dir(&dir).unwrap();
        Self(dir)
    }
    fn path(&self) -> PathBuf { self.0.join("snapshot.db") }
}
impl Drop for Fixture {
    fn drop(&mut self) { let _ = std::fs::remove_dir_all(&self.0); }
}

#[test]
fn offline_audit_is_private_and_source_unchanged() {
    let fixture = Fixture::new();
    let path = fixture.path();
    {
        let conn = Connection::open(&path).unwrap();
        conn.execute_batch("CREATE TABLE \"customer\"\"data\" (id TEXT, name TEXT); CREATE VIEW exposed AS SELECT * FROM \"customer\"\"data\";").unwrap();
        conn.execute("INSERT INTO \"customer\"\"data\" VALUES (?1,?2)", ["۰۰۱", "علي-private"]).unwrap();
    }
    let before = std::fs::read(&path).unwrap();
    let discover = Command::new(env!("CARGO_BIN_EXE_farsiintegrity")).args(["discover-sqlite","--db"]).arg(&path).output().unwrap();
    assert!(discover.status.success());
    let profile = String::from_utf8(discover.stdout).unwrap();
    assert_eq!(profile.lines().count(), 1);
    assert!(!profile.contains("customer"));
    let named = Command::new(env!("CARGO_BIN_EXE_farsiintegrity")).args(["discover-sqlite","--db"]).arg(&path).arg("--names").output().unwrap();
    let row: serde_json::Value = serde_json::from_slice(&named.stdout).unwrap();
    assert_eq!(row["name"], "customer\"data");
    let audit = Command::new(env!("CARGO_BIN_EXE_farsiintegrity")).args(["audit-sqlite","--db"]).arg(&path).args(["--table","customer\"data"]).output().unwrap();
    assert_eq!(audit.status.code(), Some(1));
    let report = String::from_utf8(audit.stdout).unwrap();
    let finding: serde_json::Value = serde_json::from_str(report.trim()).unwrap();
    assert_eq!(finding["column"], 2);
    assert_eq!(finding["code"], "unicode.arabic-letter");
    assert!(!report.contains("private"));
    for table in ["exposed", "customer\"data\"; DROP TABLE exposed;--"] {
        let bad = Command::new(env!("CARGO_BIN_EXE_farsiintegrity")).args(["audit-sqlite","--db"]).arg(&path).args(["--table",table]).output().unwrap();
        assert_eq!(bad.status.code(), Some(2));
        assert!(bad.stdout.is_empty());
    }
    assert_eq!(std::fs::read(&path).unwrap(), before);
}
#[test]
fn rejects_missing_and_sidecar_snapshots() {
    let fixture = Fixture::new();
    let path = fixture.path();
    assert!(farsiintegrity::sqlite::discover(&path).is_err());
    assert!(!path.exists());
    {
        let conn = Connection::open(&path).unwrap();
        conn.execute_batch("CREATE TABLE t(x);").unwrap();
    }
    let mut sidecar = path.as_os_str().to_os_string();
    sidecar.push("-wal");
    std::fs::write(&sidecar, b"synthetic").unwrap();
    assert!(farsiintegrity::sqlite::discover(&path).is_err());
}


#[test]
fn graph_preserves_composite_edges_and_redacts_names() {
    let fixture = Fixture::new();
    let path = fixture.path();
    {
        let conn = Connection::open(&path).unwrap();
        conn.execute_batch("PRAGMA foreign_keys=OFF;
            CREATE TABLE private_parent(a TEXT,b TEXT,PRIMARY KEY(a,b));
            CREATE TABLE private_child(a TEXT,b TEXT,c TEXT,
                FOREIGN KEY(a,b) REFERENCES PRIVATE_PARENT(a,b),
                FOREIGN KEY(c) REFERENCES absent_parent(id));
            CREATE TABLE self_ref(id INTEGER PRIMARY KEY,parent INTEGER REFERENCES self_ref(id));").unwrap();
    }
    let before = std::fs::read(&path).unwrap();
    let output = Command::new(env!("CARGO_BIN_EXE_farsiintegrity"))
        .args(["graph-sqlite","--db"]).arg(&path).output().unwrap();
    assert!(output.status.success());
    let report = String::from_utf8(output.stdout).unwrap();
    let rows: Vec<serde_json::Value> = report.lines().map(|s| serde_json::from_str(s).unwrap()).collect();
    assert_eq!(rows.len(), 6);
    assert_eq!(rows[1]["primary_key_columns"], 2);
    assert!(rows.iter().any(|r| r["child"] == 1 && r["parent"] == 2 && r["columns"] == 2));
    assert!(rows.iter().any(|r| r["kind"] == "foreign_key" && r["child"] == 1 && r["parent"].is_null()));
    assert!(rows.iter().any(|r| r["child"] == 3 && r["parent"] == 3));
    assert!(!report.contains("private"));
    assert!(!report.contains("absent_parent"));
    assert_eq!(std::fs::read(&path).unwrap(), before);
}


#[test]
fn dependency_plan_blocks_cycles_missing_parents_and_dependents() {
    use farsiintegrity::sqlite::{Graph, Relation, dependency_plan};
    let edge = |child, parent| Relation { child, parent, constraint: 0, columns: 1 };
    let graph = Graph {
        primary_key_columns: vec![1; 8],
        relations: vec![edge(1, Some(2)), edge(3, Some(4)), edge(4, Some(3)),
            edge(5, Some(3)), edge(6, None), edge(7, Some(6)), edge(8, Some(8))],
    };
    assert_eq!(dependency_plan(&graph).unwrap(), (vec![2,1], vec![3,4,5,6,7,8]));
    let invalid = Graph { primary_key_columns: vec![1], relations: vec![edge(1, Some(2))] };
    assert!(dependency_plan(&invalid).is_err());
}

#[test]
fn dependency_plan_cli_is_read_only() {
    let fixture = Fixture::new();
    let path = fixture.path();
    {
        let conn = Connection::open(&path).unwrap();
        conn.execute_batch("CREATE TABLE a_child(p INTEGER REFERENCES z_parent(id));
            CREATE TABLE z_parent(id INTEGER PRIMARY KEY);
            CREATE TABLE m_cycle(id INTEGER PRIMARY KEY,p INTEGER REFERENCES m_cycle(id));").unwrap();
    }
    let before = std::fs::read(&path).unwrap();
    let output = Command::new(env!("CARGO_BIN_EXE_farsiintegrity"))
        .args(["plan-sqlite","--db"]).arg(&path).output().unwrap();
    assert_eq!(output.status.code(), Some(1));
    let report: serde_json::Value = serde_json::from_slice(&output.stdout).unwrap();
    assert_eq!(report["order"], serde_json::json!([3,1]));
    assert_eq!(report["blocked"], serde_json::json!([2]));
    assert_eq!(report["metadata_only"], true);
    assert_eq!(std::fs::read(&path).unwrap(), before);
}


#[test]
fn foreign_key_audit_reports_counts_without_values_or_rowids() {
    let fixture = Fixture::new();
    let path = fixture.path();
    {
        let conn = Connection::open(&path).unwrap();
        conn.execute_batch("PRAGMA foreign_keys=OFF;
            CREATE TABLE private_parent(a TEXT,b TEXT,PRIMARY KEY(a,b)) WITHOUT ROWID;
            CREATE TABLE private_child(id INTEGER PRIMARY KEY,a TEXT,b TEXT,
                FOREIGN KEY(a,b) REFERENCES private_parent(a,b));
            INSERT INTO private_parent VALUES('secret','ok');
            INSERT INTO private_child VALUES(11,'secret','ok'),(12,'secret','bad'),(13,'missing','bad'),(14,NULL,'bad');").unwrap();
    }
    let before = std::fs::read(&path).unwrap();
    let out = Command::new(env!("CARGO_BIN_EXE_farsiintegrity"))
        .args(["check-fk-sqlite","--db"]).arg(&path).output().unwrap();
    assert_eq!(out.status.code(),Some(1));
    let report = String::from_utf8(out.stdout).unwrap();
    let value: serde_json::Value = serde_json::from_str(report.trim()).unwrap();
    assert_eq!(value["child"],1);
    assert_eq!(value["parent"],2);
    assert_eq!(value["count"],2);
    assert!(value.get("rowid").is_none());
    assert!(!report.contains("secret"));
    assert!(!report.contains("private"));
    assert_eq!(std::fs::read(&path).unwrap(),before);
}

#[test]
fn foreign_key_audit_checks_clean_data_and_rejects_excess_rows() {
    let fixture = Fixture::new();
    let path = fixture.path();
    {
        let conn = Connection::open(&path).unwrap();
        conn.execute_batch("CREATE TABLE t(id INTEGER PRIMARY KEY); INSERT INTO t VALUES(1);").unwrap();
    }
    assert!(farsiintegrity::sqlite::check_foreign_keys(&path).unwrap().is_empty());
    {
        let conn = Connection::open(&path).unwrap();
        conn.execute_batch("WITH RECURSIVE n(x) AS (SELECT 2 UNION ALL SELECT x+1 FROM n WHERE x<100001) INSERT INTO t SELECT x FROM n;").unwrap();
    }
    let out = Command::new(env!("CARGO_BIN_EXE_farsiintegrity"))
        .args(["check-fk-sqlite","--db"]).arg(&path).output().unwrap();
    assert_eq!(out.status.code(),Some(2));
    assert!(out.stdout.is_empty());
}


#[test]
fn dependency_diagnostics_separate_cycles_and_downstream_blocks() {
    use farsiintegrity::sqlite::{Graph, Relation, dependency_diagnostics};
    let edge = |child, parent| Relation { child, parent, constraint:0, columns:1 };
    let graph = Graph {
        primary_key_columns: vec![1;9],
        relations: vec![
            edge(1,Some(2)),edge(2,Some(1)),edge(3,Some(2)),
            edge(4,None),edge(5,Some(4)),edge(6,Some(6)),
            edge(7,Some(8)),edge(8,Some(7)),edge(9,Some(8)),edge(9,Some(4))
        ],
    };
    let result = dependency_diagnostics(&graph).unwrap();
    assert_eq!(result.cycles, vec![vec![1,2],vec![6],vec![7,8]]);
    assert_eq!(result.missing_parent,vec![4]);
    assert_eq!(result.blocked_dependents,vec![3,5,9]);
    let invalid = Graph { primary_key_columns:vec![1],relations:vec![edge(1,Some(0))] };
    assert!(dependency_diagnostics(&invalid).is_err());
}


#[test]
fn simulation_uses_isolated_transaction_and_verifies_rollback() {
    let fixture = Fixture::new();
    let path = fixture.path();
    {
        let conn = Connection::open(&path).unwrap();
        conn.execute_batch("CREATE TABLE \"private\"\"table\" (\"secret\"\"col\");").unwrap();
        for v in ["علي ۰۰۱","علی 001","علی 1","safe","safe"] {
            conn.execute("INSERT INTO \"private\"\"table\" VALUES(?1)",[v]).unwrap();
        }
        conn.execute_batch("INSERT INTO \"private\"\"table\" VALUES(NULL),(42),(x'0102');").unwrap();
    }
    let before = std::fs::read(&path).unwrap();
    let out = Command::new(env!("CARGO_BIN_EXE_farsiintegrity"))
        .args(["simulate-sqlite","--db"]).arg(&path)
        .args(["--table","private\"table","--column","secret\"col","--digits","ascii"]).output().unwrap();
    assert_eq!(out.status.code(),Some(1));
    let report = String::from_utf8(out.stdout).unwrap();
    let v: serde_json::Value = serde_json::from_str(report.trim()).unwrap();
    assert_eq!(v["scanned"],8);
    assert_eq!(v["text_rows"],5);
    assert_eq!(v["changed"],1);
    assert_eq!(v["collision_groups"],1);
    assert_eq!(v["rollback_verified"],true);
    assert_eq!(v["staging_only"],true);
    assert!(!report.contains("secret"));
    assert!(!report.contains("private"));
    assert_eq!(std::fs::read(&path).unwrap(),before);
    for column in ["missing","secret\"col\"; DROP TABLE t;--"] {
        assert!(farsiintegrity::sqlite::simulate_normalization(&path,"private\"table",column,farsiintegrity::DigitPolicy::Ascii).is_err());
    }
}

#[test]
fn simulation_enforces_byte_budget_and_handles_unchanged_data() {
    let fixture = Fixture::new();
    let path = fixture.path();
    {
        let mut conn = Connection::open(&path).unwrap();
        conn.execute_batch("CREATE TABLE t(v TEXT); INSERT INTO t VALUES('safe');").unwrap();
        let initial = farsiintegrity::sqlite::simulate_normalization(&path,"t","v",farsiintegrity::DigitPolicy::Preserve).unwrap();
        assert_eq!(initial.changed,0);
        assert!(initial.rollback_verified);
        let tx = conn.transaction().unwrap();
        let value = "x".repeat(256*1024);
        for _ in 0..23 { tx.execute("INSERT INTO t VALUES(?1)",[&value]).unwrap(); }
        tx.commit().unwrap();
    }
    assert!(farsiintegrity::sqlite::simulate_normalization(&path,"t","v",farsiintegrity::DigitPolicy::Preserve).is_err());
}


#[test]
fn full_copy_rehearsal_respects_unique_check_and_deferred_fk() {
    use farsiintegrity::{DigitPolicy,sqlite::rehearse_constraints};
    for (schema,table,column,blocked) in [
        ("CREATE TABLE t(v TEXT UNIQUE ON CONFLICT REPLACE); INSERT INTO t VALUES('علي'),('علی');","t","v",true),
        ("CREATE TABLE t(v TEXT CHECK(v<>'علی')); INSERT INTO t VALUES('علي');","t","v",true),
        ("CREATE TABLE p(v TEXT PRIMARY KEY); CREATE TABLE c(v TEXT REFERENCES p(v) DEFERRABLE INITIALLY DEFERRED); INSERT INTO p VALUES('علي'); INSERT INTO c VALUES('علي');","p","v",true),
        ("CREATE TABLE t(v TEXT UNIQUE); INSERT INTO t VALUES('علي'),('safe');","t","v",false),
    ] {
        let fixture=Fixture::new();
        let path=fixture.path();
        {
            let conn=Connection::open(&path).unwrap();
            conn.execute_batch("PRAGMA foreign_keys=ON;").unwrap();
            conn.execute_batch(schema).unwrap();
        }
        let before=std::fs::read(&path).unwrap();
        let r=rehearse_constraints(&path,table,column,DigitPolicy::Ascii).unwrap();
        assert_eq!(r.changed,1);
        assert_eq!(r.constraint_blocked,blocked);
        assert!(r.rollback_verified);
        assert_eq!(std::fs::read(&path).unwrap(),before);
        let out=Command::new(env!("CARGO_BIN_EXE_farsiintegrity"))
            .args(["rehearse-sqlite","--db"]).arg(&path).args(["--table",table,"--column",column,"--digits","ascii"]).output().unwrap();
        assert_eq!(out.status.code(),Some(1));
        let report:serde_json::Value=serde_json::from_slice(&out.stdout).unwrap();
        assert_eq!(report["constraint_blocked"],blocked);
        assert_eq!(report["copy_only"],true);
        assert_eq!(report["rollback_verified"],true);
        assert_eq!(std::fs::read(&path).unwrap(),before);
    }
}

#[test]
fn full_copy_rehearsal_rejects_side_effects_and_unsupported_schema() {
    use farsiintegrity::{DigitPolicy,sqlite::rehearse_constraints};
    for schema in [
        "CREATE TABLE t(v TEXT); CREATE TRIGGER tr AFTER UPDATE ON t BEGIN DELETE FROM t; END;",
        "CREATE TABLE t(v TEXT PRIMARY KEY); CREATE TABLE c(v TEXT REFERENCES t(v) ON UPDATE CASCADE);",
        "CREATE TABLE t(v TEXT PRIMARY KEY) WITHOUT ROWID;",
        "CREATE TABLE t(v TEXT,rowid TEXT,_rowid_ TEXT,oid TEXT);",
        "CREATE TABLE t(v TEXT REFERENCES missing(v));",
    ] {
        let fixture=Fixture::new();
        let path=fixture.path();
        {Connection::open(&path).unwrap().execute_batch(schema).unwrap();}
        let before=std::fs::read(&path).unwrap();
        assert!(rehearse_constraints(&path,"t","v",DigitPolicy::Preserve).is_err());
        assert_eq!(std::fs::read(&path).unwrap(),before);
    }
}

#[test]
fn full_copy_rehearsal_rejects_large_database_and_accepts_clean_values() {
    use farsiintegrity::{DigitPolicy,sqlite::rehearse_constraints};
    let fixture=Fixture::new();
    let path=fixture.path();
    {
        let conn=Connection::open(&path).unwrap();
        conn.execute_batch("CREATE TABLE t(v TEXT); INSERT INTO t VALUES('safe'),(NULL),(42);").unwrap();
    }
    let r=rehearse_constraints(&path,"t","v",DigitPolicy::Preserve).unwrap();
    assert_eq!(r.changed,0);
    assert!(!r.constraint_blocked);
    assert!(r.rollback_verified);
    {
        let conn=Connection::open(&path).unwrap();
        conn.execute_batch("CREATE TABLE padding(v BLOB); INSERT INTO padding VALUES(zeroblob(33554433));").unwrap();
    }
    assert!(rehearse_constraints(&path,"t","v",DigitPolicy::Preserve).is_err());
}


#[test]
fn approved_copy_export_core_preserves_source_and_never_overwrites() {
    use farsiintegrity::{DigitPolicy,sqlite::export_normalized_copy};
    let fixture=Fixture::new();
    let path=fixture.path();
    let output=path.with_extension("export.db");
    {
        let c=Connection::open(&path).unwrap();
        c.execute_batch("CREATE TABLE t(id INTEGER PRIMARY KEY,v TEXT CHECK(length(v)>0)); INSERT INTO t VALUES(1,'علي'),(2,'safe'),(3,NULL); CREATE TABLE extra(v TEXT); INSERT INTO extra VALUES('ك');").unwrap();
    }
    let before=std::fs::read(&path).unwrap();
    let report=export_normalized_copy(&path,"t","v",DigitPolicy::Ascii,&output).unwrap();
    assert_eq!(report.changed,1);
    assert!(report.rollback_verified);
    assert_eq!(std::fs::read(&path).unwrap(),before);
    {
        let c=Connection::open(&output).unwrap();
        let value:String=c.query_row("SELECT v FROM t WHERE id=1",[],|r|r.get(0)).unwrap();
        assert_eq!(value,"علی");
        let value:String=c.query_row("SELECT v FROM extra",[],|r|r.get(0)).unwrap();
        assert_eq!(value,"ك");
    }
    let exported=std::fs::read(&output).unwrap();
    assert!(export_normalized_copy(&path,"t","v",DigitPolicy::Ascii,&output).is_err());
    assert_eq!(std::fs::read(&output).unwrap(),exported);
    assert!(export_normalized_copy(&path,"t","v",DigitPolicy::Ascii,&path).is_err());
    assert_eq!(std::fs::read(&path).unwrap(),before);
    std::fs::remove_file(output).unwrap();
}

#[test]
fn copy_export_refuses_collision_even_without_unique_constraint() {
    use farsiintegrity::{DigitPolicy,sqlite::export_normalized_copy};
    let fixture=Fixture::new();
    let path=fixture.path();
    let output=path.with_extension("export.db");
    {Connection::open(&path).unwrap().execute_batch("CREATE TABLE t(v TEXT); INSERT INTO t VALUES('علي'),('علی');").unwrap();}
    let before=std::fs::read(&path).unwrap();
    assert!(export_normalized_copy(&path,"t","v",DigitPolicy::Ascii,&output).is_err());
    assert!(!output.exists());
    assert_eq!(std::fs::read(&path).unwrap(),before);
}
