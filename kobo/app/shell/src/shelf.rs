//! The shelf: every guitar is one file in Documents\Kobo Guitars, so it can be copied, backed up or sent to somebody.
use serde_json::{json, Value};
use std::{fs, io, io::Write, path::{Path, PathBuf}};

pub const EXT: &str = "guitar";
/// A guitar is a few hundred kilobytes at most. Anything far larger is not one of ours.
const MOST: u64 = 64 * 1024 * 1024;

pub struct Shelf { pub dir: PathBuf }

type R<T> = Result<T, String>;
fn why(e: io::Error) -> String { e.to_string() }

/// A name that is safe as a file name on Windows, or None when nothing is left of it
pub fn clean(name: &str) -> Option<String> {
    let s: String = name.chars().map(|c| if c.is_control() || "<>:\"/\\|?*".contains(c) { ' ' } else { c }).collect();
    let s = s.split_whitespace().collect::<Vec<_>>().join(" ");
    let s: String = s.trim_matches(|c| c == '.' || c == ' ').chars().take(60).collect();
    let s = s.trim_matches(|c| c == '.' || c == ' ').to_string();
    let stem = s.split('.').next().unwrap_or("").trim().to_uppercase();
    let device = matches!(stem.as_str(), "CON" | "PRN" | "AUX" | "NUL")
        || (stem.len() == 4 && (stem.starts_with("COM") || stem.starts_with("LPT")) && stem.ends_with(|c: char| c.is_ascii_digit()));
    if s.is_empty() || device { None } else { Some(s) }
}

impl Shelf {
    fn path(&self, id: &str) -> R<PathBuf> {
        match clean(id) { Some(c) if c == id => Ok(self.dir.join(format!("{c}.{EXT}"))), _ => Err("That is not a guitar's name.".into()) }
    }
    /// The first free name: Matsukaze, Matsukaze 2, Matsukaze 3 ...
    pub fn free(&self, name: &str) -> String {
        let base = clean(name).unwrap_or_else(|| "Guitar".into());
        let taken = |n: &str| self.dir.join(format!("{n}.{EXT}")).exists();
        if !taken(&base) { return base; }
        (2..).map(|i| format!("{base} {i}")).find(|n| !taken(n)).unwrap()
    }
    pub fn read(file: &Path) -> R<Value> {
        if fs::metadata(file).map_err(why)?.len() > MOST { return Err("The file is too large to be a guitar.".into()); }
        let v: Value = serde_json::from_slice(&fs::read(file).map_err(why)?).map_err(|_| "The file is damaged or is not a guitar.".to_string())?;
        if v.get("kobo").and_then(Value::as_u64).is_none() || !v.get("state").is_some_and(Value::is_object) { return Err("The file is damaged or is not a guitar.".into()); }
        Ok(v)
    }
    /// Everything about each guitar but the work itself, last touched first
    pub fn list(&self) -> Vec<Value> {
        let mut all: Vec<Value> = fs::read_dir(&self.dir).into_iter().flatten().flatten().map(|e| e.path())
            .filter(|p| p.extension().is_some_and(|x| x.eq_ignore_ascii_case(EXT)))
            .filter_map(|p| { let id = p.file_stem()?.to_str()?.to_string();
                Some(match Self::read(&p) { Ok(mut v) => { let o = v.as_object_mut()?; o.remove("state"); o.insert("id".into(), json!(id)); v } Err(e) => json!({"id": id, "broken": e}) }) }).collect();
        all.sort_by(|a, b| b["touched"].as_f64().unwrap_or(0.).total_cmp(&a["touched"].as_f64().unwrap_or(0.)));
        all
    }
    pub fn take(&self, id: &str) -> R<Value> { let mut v = Self::read(&self.path(id)?)?; v["id"] = json!(id); Ok(v) }
    /// Written beside the old one and then swapped in, so a power cut leaves one whole file or the other
    pub fn put(&self, id: &str, mut v: Value) -> R<()> {
        let to = self.path(id)?;
        if let Some(o) = v.as_object_mut() { o.remove("id"); o.insert("kobo".into(), json!(1)); }
        if !v.get("state").is_some_and(Value::is_object) { return Err("There is nothing to save.".into()); }
        fs::create_dir_all(&self.dir).map_err(why)?;
        let tmp = self.dir.join(format!("{id}.saving"));
        let done = (|| { let mut f = fs::File::create(&tmp)?; f.write_all(&serde_json::to_vec(&v)?)?; f.sync_all()?; drop(f); fs::rename(&tmp, &to) })();
        if done.is_err() { let _ = fs::remove_file(&tmp); }
        done.map_err(why)
    }
    pub fn rename(&self, id: &str, name: &str) -> R<String> {
        let from = self.path(id)?; let want = clean(name).ok_or("Choose another name.")?;
        if want == id { return Ok(want); }
        let new = if want.to_lowercase() == id.to_lowercase() { want } else { self.free(&want) };
        fs::rename(from, self.path(&new)?).map_err(why)?; Ok(new)
    }
    pub fn file(&self, id: &str) -> R<PathBuf> { let p = self.path(id)?; if p.is_file() { Ok(p) } else { Err("It is not on the shelf any more.".into()) } }
    /// A file opened from somewhere else is copied onto the shelf first; the original is left alone
    pub fn bring(&self, file: &Path) -> R<String> {
        let stem = file.file_stem().and_then(|s| s.to_str()).unwrap_or("Guitar").to_string();
        let here = file.parent().and_then(|p| p.canonicalize().ok()) == self.dir.canonicalize().ok() && self.dir.exists();
        if here && self.path(&stem).is_ok() { return Ok(stem); }
        let v = Self::read(file)?; let id = self.free(&stem); self.put(&id, v)?; Ok(id)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn shelf(n: &str) -> Shelf { let dir = std::env::temp_dir().join(format!("kobo-shelf-{n}-{}", std::process::id())); let _ = fs::remove_dir_all(&dir); Shelf { dir } }
    fn guitar(t: f64) -> Value { json!({"touched": t, "stage": 3, "state": {"acts": [["wood", 0]]}}) }

    #[test] fn names_are_safe_on_windows() {
        assert_eq!(clean("  Pine: Wind?  "), Some("Pine Wind".into()));
        assert_eq!(clean("..\\..\\evil"), Some("evil".into()));
        for bad in ["", "...", "///", "con", "NUL.txt", "COM1", "lpt9"] { assert_eq!(clean(bad), None, "{bad}"); }
        assert_eq!(clean("松風").as_deref(), Some("松風")); assert_eq!(clean(&"a".repeat(200)).unwrap().len(), 60);
    }
    #[test] fn put_take_list_and_rename() {
        let s = shelf("a"); assert!(s.list().is_empty());
        s.put("One", guitar(1.)).unwrap(); s.put("Two", guitar(2.)).unwrap(); s.put("One", guitar(3.)).unwrap();
        let l = s.list(); assert_eq!(l.len(), 2); assert_eq!(l[0]["id"], "One"); assert!(l[0].get("state").is_none());
        assert_eq!(s.take("Two").unwrap()["state"]["acts"][0][0], "wood");
        assert_eq!(s.free("One"), "One 2"); assert_eq!(s.rename("Two", "One").unwrap(), "One 2"); assert!(s.take("Two").is_err());
        assert_eq!(s.rename("One", "one").unwrap(), "one"); assert!(!fs::read_dir(&s.dir).unwrap().flatten().any(|e| e.path().extension().unwrap() == "saving"));
        let _ = fs::remove_dir_all(&s.dir);
    }
    #[test] fn never_leaves_its_folder() {
        let s = shelf("b"); for id in ["../x", "a/b", "a\\b", "", "NUL"] { assert!(s.put(id, guitar(1.)).is_err(), "{id}"); assert!(s.take(id).is_err()); }
    }
    #[test] fn a_damaged_file_is_shown_not_lost() {
        let s = shelf("c"); fs::create_dir_all(&s.dir).unwrap(); fs::write(s.dir.join("Bad.guitar"), b"{half").unwrap(); s.put("Good", guitar(1.)).unwrap();
        let l = s.list(); assert_eq!(l.len(), 2); assert!(l.iter().any(|g| g["id"] == "Bad" && g["broken"].is_string())); assert!(s.dir.join("Bad.guitar").exists());
        assert!(s.put("Good", json!({"state": 4})).is_err()); assert!(s.take("Good").is_ok()); let _ = fs::remove_dir_all(&s.dir);
    }
    #[test] fn a_file_from_elsewhere_is_copied_in() {
        let s = shelf("d"); let t = shelf("e"); t.put("Karigane", guitar(1.)).unwrap(); let f = t.dir.join("Karigane.guitar");
        assert_eq!(s.bring(&f).unwrap(), "Karigane"); assert_eq!(s.bring(&f).unwrap(), "Karigane 2"); assert!(f.exists());
        assert_eq!(t.bring(&f).unwrap(), "Karigane"); assert_eq!(t.list().len(), 1); for q in [s, t] { let _ = fs::remove_dir_all(&q.dir); }
    }
}
