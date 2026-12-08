use std::io::Write;
use std::process::{Command, Stdio};

fn run(input: &[u8]) -> std::process::Output {
    let mut child = Command::new(env!("CARGO_BIN_EXE_farsiintegrity"))
        .arg("audit-jsonl").stdin(Stdio::piped()).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn().unwrap();
    let mut stdin = child.stdin.take().unwrap();
    // Concurrent writer avoids pipe deadlock for larger inputs/outputs.
    let bytes = input.to_vec();
    let writer = std::thread::spawn(move || stdin.write_all(&bytes));
    let out = child.wait_with_output().unwrap();
    let _ = writer.join().unwrap(); // early rejection may close stdin
    out
}

#[test]
fn private_coordinates_and_unicode_escapes() {
    let out = run(b"{\"secret\":\"\\u0643\"}\n[\"ok\",true,42,null]\n");
    assert_eq!(out.status.code(), Some(1));
    let report = String::from_utf8(out.stdout).unwrap();
    let value: serde_json::Value = serde_json::from_str(report.trim()).unwrap();
    assert_eq!(value["record"], 1);
    assert_eq!(value["string_index"], 2);
    assert_eq!(value["kind"], "value");
    assert_eq!(value["byte_offset"], 0);
    assert!(!report.contains("secret"));
}

#[test]
fn malformed_record_does_not_emit_its_findings_or_raw_errors() {
    let out = run(br#"{"\u0643":"private","private":1,"private":2}"#);
    assert_eq!(out.status.code(), Some(2));
    assert!(out.stdout.is_empty());
    assert!(!String::from_utf8_lossy(&out.stderr).contains("private"));
}

#[test]
fn clean_scale_and_invalid_utf8() {
    let out = run("{\"id\":\"۰۰۱\",\"amount\":123}\n".repeat(100_000).as_bytes());
    assert!(out.status.success());
    assert!(out.stdout.is_empty());
    assert_eq!(run(&[0xff]).status.code(), Some(2));
    assert_eq!(run(b"\n").status.code(), Some(2));
}

#[test]
fn oversized_input_is_rejected() {
    assert_eq!(run(&vec![b' '; 1024 * 1024 + 1]).status.code(), Some(2));
}
