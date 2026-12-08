use std::io::Write;
use std::process::{Command, Stdio};

fn discover(data: &[u8]) -> std::process::Output {
    let mut child = Command::new(env!("CARGO_BIN_EXE_farsiintegrity"))
        .arg("discover-csv").stdin(Stdio::piped()).stdout(Stdio::piped())
        .stderr(Stdio::piped()).spawn().unwrap();
    let mut stdin = child.stdin.take().unwrap();
    let _ = stdin.write_all(data);
    drop(stdin);
    child.wait_with_output().unwrap()
}

#[test]
fn aggregate_one_hundred_thousand_records_without_values() {
    let data = "۰۰۱,private-value,\n".repeat(100_000);
    let output = discover(data.as_bytes());
    assert!(output.status.success());
    let report = String::from_utf8(output.stdout).unwrap();
    assert_eq!(report.lines().count(), 3);
    assert!(report.contains("\"column\":1,\"records\":100000,\"empty\":0,\"digit_only\":100000,\"leading_zero\":100000"));
    assert!(report.contains("\"column\":3,\"records\":100000,\"empty\":100000"));
    assert!(!report.contains("private-value"));
    assert!(!report.contains("۰۰۱"));
}

#[test]
fn malformed_stream_does_not_publish_partial_profile() {
    let output = discover(b"private-value,1\n2\n");
    assert_eq!(output.status.code(), Some(2));
    assert!(output.stdout.is_empty());
    assert!(!String::from_utf8_lossy(&output.stderr).contains("private-value"));
}
