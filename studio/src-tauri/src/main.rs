#![forbid(unsafe_code)]
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use tauri::{WebviewUrl, WebviewWindowBuilder, webview::NewWindowResponse};

fn allowed_origin(scheme: &str, host: Option<&str>, has_port: bool, credentials: bool) -> bool {
    !has_port && !credentials && matches!(
        (scheme, host),
        ("tauri", Some("localhost")) | ("http", Some("tauri.localhost")) |
        ("https", Some("tauri.localhost"))
    )
}

#[tauri::command]
fn native_audit(mode: String, source: String, schema: Option<String>) -> Result<serde_json::Value, &'static str> {
    farsiintegrity::native_audit::report(&mode, &source, schema.as_deref())
}

fn main() {
    // One fixed read-only command; no plugins, shell, filesystem scope or HTTP server.
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![native_audit])
        .setup(|app| {
            WebviewWindowBuilder::new(app, "main", WebviewUrl::App("index.html".into()))
                .title("FarsiIntegrity Studio")
                .inner_size(1180.0, 800.0)
                .min_inner_size(720.0, 520.0)
                .devtools(false)
                .disable_drag_drop_handler()
                .on_navigation(|url| allowed_origin(
                    url.scheme(), url.host_str(), url.port().is_some(),
                    !url.username().is_empty() || url.password().is_some()
                ))
                .on_new_window(|_, _| NewWindowResponse::Deny)
                .build()?;
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("native Studio could not start");
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn embedded_origins_only() {
        for (scheme,host) in [("tauri","localhost"),("http","tauri.localhost"),("https","tauri.localhost")] {
            assert!(allowed_origin(scheme,Some(host),false,false));
            assert!(!allowed_origin(scheme,Some(host),true,false));
            assert!(!allowed_origin(scheme,Some(host),false,true));
        }
        for (scheme,host) in [("http","127.0.0.1"),("https","example.com"),("https","tauri.localhost.example.com"),("file","localhost"),("tauri","remote")] {
            assert!(!allowed_origin(scheme,Some(host),false,false));
        }
        assert!(!allowed_origin("file",None,false,false));
    }
}
