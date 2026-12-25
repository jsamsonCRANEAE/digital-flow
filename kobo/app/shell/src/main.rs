//! The Windows shell around the workshop: one window, guitars kept as files, full screen, Bluetooth settings, and a screen that stays awake while you work.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]
mod shelf;
use serde_json::{json, Value};
use shelf::Shelf;
use std::{fs, io::Write, path::{Path, PathBuf}, sync::{atomic::{AtomicBool, Ordering}, Mutex}, time::Duration};
use tauri::{AppHandle, Emitter, Manager, State, WebviewUrl, WebviewWindowBuilder, WindowEvent};

#[derive(Default)]
struct Now { asked: Mutex<Option<String>>, leaving: AtomicBool }
type R<T> = Result<T, String>;

// ---------- guitars ----------
#[tauri::command] fn shelf_list(s: State<Shelf>) -> Vec<Value> { s.list() }
#[tauri::command] fn shelf_free(s: State<Shelf>, name: String) -> String { s.free(&name) }
#[tauri::command] fn shelf_take(s: State<Shelf>, id: String) -> R<Value> { s.take(&id) }
#[tauri::command] fn shelf_put(s: State<Shelf>, id: String, guitar: Value) -> R<()> { s.put(&id, guitar) }
#[tauri::command] fn shelf_rename(s: State<Shelf>, id: String, name: String) -> R<String> { s.rename(&id, &name) }
/// Goes to the Recycle Bin, never straight to nothing
#[tauri::command] async fn shelf_bin(app: AppHandle, id: String) -> R<()> { let f = app.state::<Shelf>().file(&id)?; trash::delete(f).map_err(|e| e.to_string()) }
/// The guitar that was double-clicked in Explorer, if that is how we were opened
#[tauri::command] fn asked(n: State<Now>) -> Option<String> { n.asked.lock().unwrap().take() }
#[tauri::command] fn folder(app: AppHandle, which: String) -> R<()> {
    let d = match which.as_str() { "plans" => app.path().resource_dir().map_err(|e| e.to_string())?.join("Plans"), _ => { let d = app.state::<Shelf>().dir.clone(); let _ = fs::create_dir_all(&d); d } };
    if !d.is_dir() { return Err("The folder is not there.".into()); }
    open::that_detached(d).map_err(|e| e.to_string())
}

// ---------- the window ----------
fn prefs(app: &AppHandle) -> Option<PathBuf> { app.path().app_local_data_dir().ok().map(|d| d.join("window.json")) }
fn wants_full(app: &AppHandle) -> bool { prefs(app).and_then(|p| fs::read(p).ok()).and_then(|b| serde_json::from_slice::<Value>(&b).ok()).and_then(|v| v["full"].as_bool()).unwrap_or(true) }
#[tauri::command] fn full(app: AppHandle, on: Option<bool>) -> R<bool> {
    let w = app.get_webview_window("main").ok_or("no window")?; let is = w.is_fullscreen().unwrap_or(false);
    if let Some(v) = on { if v != is { w.set_fullscreen(v).map_err(|e| e.to_string())?; if !v { let _ = w.maximize(); } let _ = w.set_focus(); }
        if let Some(p) = prefs(&app) { let _ = fs::create_dir_all(p.parent().unwrap()); let _ = fs::write(p, json!({"full": v}).to_string()); } return Ok(v); }
    Ok(is)
}
#[tauri::command] fn ready(app: AppHandle) { reveal(&app) }
fn reveal(app: &AppHandle) { if let Some(w) = app.get_webview_window("main") { if !w.is_visible().unwrap_or(true) { let _ = w.show(); let _ = w.set_focus(); } } }
#[tauri::command] fn leave(app: AppHandle) { app.state::<Now>().leaving.store(true, Ordering::SeqCst); app.exit(0) }

// ---------- Windows itself ----------
/// Windows does not count a controller as somebody being there, so without this the screen goes dark in the middle of a stroke
#[tauri::command] fn awake(app: AppHandle, on: bool) {
    let _ = app.run_on_main_thread(move || {
        #[cfg(windows)] unsafe { use windows::Win32::System::Power::*; SetThreadExecutionState(if on { ES_CONTINUOUS | ES_DISPLAY_REQUIRED | ES_SYSTEM_REQUIRED } else { ES_CONTINUOUS }); }
        #[cfg(not(windows))] let _ = on;
    });
}
#[tauri::command] fn bluetooth() -> R<()> { if cfg!(windows) { open::that_detached("ms-settings:bluetooth").map_err(|e| e.to_string()) } else { Err("Only on Windows.".into()) } }
#[tauri::command] fn link(url: String) -> R<()> { if url.starts_with("https://") && !url.contains(char::is_whitespace) { open::that_detached(url).map_err(|e| e.to_string()) } else { Err("Not a web address.".into()) } }
/// 0 empty, 1 low, 2 medium, 3 full, for controllers that tell Windows (the Xbox kind). None when there is nothing to tell.
#[tauri::command] fn battery() -> Option<u8> {
    #[cfg(windows)] unsafe {
        use windows::Win32::UI::Input::XboxController::*;
        for i in 0..4u32 { let mut b = XINPUT_BATTERY_INFORMATION::default(); if XInputGetBatteryInformation(i, BATTERY_DEVTYPE_GAMEPAD, &mut b) == 0 && (b.BatteryType.0 == 2 || b.BatteryType.0 == 3) { return Some(b.BatteryLevel.0); } }
    }
    None
}
/// Whatever went wrong, kept in one small file that can be sent to somebody who can help
#[tauri::command] fn trouble(app: AppHandle, text: String) { log(&app, &text) }
fn log(app: &AppHandle, text: &str) {
    let Ok(d) = app.path().app_local_data_dir() else { return }; let _ = fs::create_dir_all(&d); let p = d.join("trouble.txt");
    if fs::metadata(&p).is_ok_and(|m| m.len() > 200_000) { let _ = fs::remove_file(&p); }
    if let Ok(mut f) = fs::OpenOptions::new().create(true).append(true).open(p) { let t = std::time::SystemTime::now().duration_since(std::time::UNIX_EPOCH).map(|d| d.as_secs()).unwrap_or(0); let _ = writeln!(f, "{t} {} {}", env!("CARGO_PKG_VERSION"), text.chars().take(2000).collect::<String>().replace('\n', " | ")); }
}

fn wanted(app: &AppHandle, args: &[String]) -> Option<String> {
    let f = args.iter().skip(1).find(|a| Path::new(a).extension().is_some_and(|x| x.eq_ignore_ascii_case(shelf::EXT)))?;
    match app.state::<Shelf>().bring(Path::new(f)) { Ok(id) => Some(id), Err(e) => { log(app, &format!("could not open {f}: {e}")); None } }
}

fn main() {
    tauri::Builder::default()
        .plugin(tauri_plugin_single_instance::init(|app, args, _| {
            if let Some(id) = wanted(app, &args) { let _ = app.emit("asked", id); }
            if let Some(w) = app.get_webview_window("main") { let _ = w.unminimize(); let _ = w.set_focus(); }
        }))
        .manage(Now::default())
        .invoke_handler(tauri::generate_handler![shelf_list, shelf_free, shelf_take, shelf_put, shelf_rename, shelf_bin, asked, folder, full, ready, leave, awake, bluetooth, link, battery, trouble])
        .setup(|app| {
            let h = app.handle().clone();
            let dir = std::env::var_os("KOBO_SHELF").map(PathBuf::from).unwrap_or_else(|| app.path().document_dir().or_else(|_| app.path().home_dir()).unwrap_or_default().join("Kobo Guitars"));
            app.manage(Shelf { dir });
            *app.state::<Now>().asked.lock().unwrap() = wanted(&h, &std::env::args().collect::<Vec<_>>());
            let mut w = WebviewWindowBuilder::new(app, "main", WebviewUrl::App("index.html".into()))
                .title("Kobo Workshop").inner_size(1280., 800.).min_inner_size(800., 560.).center().maximized(true).fullscreen(wants_full(&h)).visible(false)
                .background_color(tauri::window::Color(23, 32, 63, 255)).disable_drag_drop_handler()
                .on_navigation(|u| matches!(u.scheme(), "tauri") || u.host_str() == Some("tauri.localhost"));
            // Setting our own arguments makes WebView2 overlook the variable developers and tests use, so it is added back
            #[cfg(windows)] { w = w.additional_browser_args(&format!("--disable-features=msWebOOUI,msPdfOOUI,msSmartScreenProtection --autoplay-policy=no-user-gesture-required {}", std::env::var("WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS").unwrap_or_default())); }
            w = w.zoom_hotkeys_enabled(false);
            let w = w.build()?;
            // Leaving waits for the last stroke to be saved, but not for ever
            w.on_window_event({ let h = h.clone(); move |e| if let WindowEvent::CloseRequested { api, .. } = e {
                if h.state::<Now>().leaving.swap(true, Ordering::SeqCst) { return; }
                api.prevent_close(); let _ = h.emit("leaving", ()); let h = h.clone();
                std::thread::spawn(move || { std::thread::sleep(Duration::from_millis(3000)); h.exit(0); });
            } });
            std::thread::spawn(move || { std::thread::sleep(Duration::from_secs(8)); reveal(&h); });   // never leave somebody looking at nothing
            Ok(())
        })
        .run(tauri::generate_context!())
        .unwrap_or_else(|e| { eprintln!("{e}"); std::process::exit(1) });
}
