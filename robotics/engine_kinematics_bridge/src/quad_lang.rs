use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::fs;
use std::io;
use std::path::Path;
use std::time::SystemTime;

#[derive(Clone, Debug, Deserialize)]
pub struct LanguageEntry {
    pub word: Option<String>,
    pub translit: Option<String>,
    pub script: Option<String>,
    pub aliases: Vec<String>,
}

#[derive(Clone, Debug, Deserialize)]
pub struct ConceptEntry {
    pub id: String,
    pub en: Vec<String>,
    pub la: LanguageEntry,
    pub egy: LanguageEntry,
    pub akk: LanguageEntry,
}

#[derive(Clone, Debug, Deserialize)]
pub struct EngineMultilingualConfig {
    pub version: String,
    pub mode: String,
    pub debounce_ms: u64,
    pub active_languages: Vec<String>,
}

#[derive(Clone, Debug, Deserialize)]
pub struct QuadLexiconFile {
    pub engine_multilingual_config: EngineMultilingualConfig,
    pub lexicon: Vec<ConceptEntry>,
}

#[derive(Debug, Serialize, PartialEq)]
pub struct LiveQuadPayload {
    pub en: String,
    pub la: String,
    pub egy_translit: String,
    pub egy_script: String,
    pub akk_translit: String,
    pub akk_script: String,
    pub unknown: Vec<String>,
}

pub struct QuadJsonRouter {
    path: String,
    modified: Option<SystemTime>,
    length: Option<u64>,
    lookup: HashMap<String, ConceptEntry>,
}

impl QuadJsonRouter {
    pub fn from_file(path: &str) -> Result<Self, Box<dyn std::error::Error>> {
        let mut router = Self {
            path: path.to_string(),
            modified: None,
            length: None,
            lookup: HashMap::new(),
        };
        router.reload(true)?;
        Ok(router)
    }

    fn validate(parsed: &QuadLexiconFile) -> Result<(), String> {
        let config = &parsed.engine_multilingual_config;
        if config.version != "1.0.0"
            || config.mode != "simultaneous_live_fanout"
            || config.active_languages != ["en", "la", "egy", "akk"]
            || config.debounce_ms > 5_000
            || parsed.lexicon.is_empty()
            || parsed.lexicon.len() > 10_000
        {
            return Err("quad lexicon configuration is invalid".to_string());
        }
        let mut owners = HashMap::<String, String>::new();
        for entry in &parsed.lexicon {
            if entry.id.is_empty() || entry.en.is_empty() {
                return Err("quad lexicon concept is invalid".to_string());
            }
            if entry.egy.script.is_none() || entry.akk.script.is_none() {
                return Err("quad lexicon ancient script is missing".to_string());
            }
            let mut aliases = entry.en.clone();
            aliases.extend(entry.la.aliases.clone());
            if let Some(word) = &entry.la.word {
                aliases.push(word.clone());
            }
            aliases.extend(entry.egy.aliases.clone());
            if let Some(word) = &entry.egy.translit {
                aliases.push(word.clone());
            }
            aliases.extend(entry.akk.aliases.clone());
            if let Some(word) = &entry.akk.translit {
                aliases.push(word.clone());
            }
            for alias in aliases {
                let key = alias.to_lowercase();
                if let Some(owner) = owners.insert(key, entry.id.clone()) {
                    if owner != entry.id {
                        return Err("quad lexicon alias is ambiguous".to_string());
                    }
                }
            }
        }
        Ok(())
    }

    pub fn reload(&mut self, force: bool) -> Result<bool, Box<dyn std::error::Error>> {
        let metadata = fs::metadata(Path::new(&self.path))?;
        let modified = metadata.modified()?;
        let length = metadata.len();
        if !force && self.modified == Some(modified) && self.length == Some(length) {
            return Ok(false);
        }
        let parsed: QuadLexiconFile = serde_json::from_str(&fs::read_to_string(&self.path)?)?;
        Self::validate(&parsed)
            .map_err(|message| io::Error::new(io::ErrorKind::InvalidData, message))?;
        let mut lookup = HashMap::new();
        for entry in parsed.lexicon {
            let mut tokens = entry.en.clone();
            tokens.extend(entry.la.aliases.clone());
            if let Some(word) = &entry.la.word {
                tokens.push(word.clone());
            }
            tokens.extend(entry.egy.aliases.clone());
            if let Some(word) = &entry.egy.translit {
                tokens.push(word.clone());
            }
            tokens.extend(entry.akk.aliases.clone());
            if let Some(word) = &entry.akk.translit {
                tokens.push(word.clone());
            }
            for token in tokens {
                lookup.insert(token.to_lowercase(), entry.clone());
            }
        }
        self.lookup = lookup;
        self.modified = Some(modified);
        self.length = Some(length);
        Ok(true)
    }

    pub fn translate_live(&mut self, input: &str) -> Result<String, Box<dyn std::error::Error>> {
        self.reload(false)?;
        let mut en = Vec::new();
        let mut la = Vec::new();
        let mut egy_translit = Vec::new();
        let mut egy_script = Vec::new();
        let mut akk_translit = Vec::new();
        let mut akk_script = Vec::new();
        let mut unknown = Vec::new();
        for token in tokenize(input) {
            if token.chars().all(|character| !character.is_alphanumeric()) {
                en.push(token.clone());
                la.push(token.clone());
                egy_translit.push(token.clone());
                egy_script.push(token.clone());
                akk_translit.push(token.clone());
                akk_script.push(token);
                continue;
            }
            let key = token.to_lowercase();
            if let Some(hit) = self.lookup.get(&key) {
                en.push(hit.en[0].clone());
                la.push(hit.la.word.clone().unwrap_or_default());
                egy_translit.push(hit.egy.translit.clone().unwrap_or_default());
                egy_script.push(hit.egy.script.clone().unwrap_or_default());
                akk_translit.push(hit.akk.translit.clone().unwrap_or_default());
                akk_script.push(hit.akk.script.clone().unwrap_or_default());
            } else {
                unknown.push(token.clone());
                en.push(token.clone());
                la.push(token.clone());
                egy_translit.push(token.clone());
                egy_script.push("𓀀".to_string());
                akk_translit.push(token);
                akk_script.push("𒀀".to_string());
            }
        }
        unknown.dedup();
        Ok(serde_json::to_string(&LiveQuadPayload {
            en: join_tokens(&en),
            la: join_tokens(&la),
            egy_translit: join_tokens(&egy_translit),
            egy_script: join_tokens(&egy_script),
            akk_translit: join_tokens(&akk_translit),
            akk_script: join_tokens(&akk_script),
            unknown,
        })?)
    }
}

fn tokenize(input: &str) -> Vec<String> {
    let mut tokens = Vec::new();
    let mut word = String::new();
    for character in input.chars() {
        if character.is_alphanumeric() || matches!(character, '\'' | '’' | '-') {
            word.push(character);
        } else {
            if !word.is_empty() {
                tokens.push(std::mem::take(&mut word));
            }
            if !character.is_whitespace() {
                tokens.push(character.to_string());
            }
        }
    }
    if !word.is_empty() {
        tokens.push(word);
    }
    tokens
}

fn join_tokens(parts: &[String]) -> String {
    let mut output = String::new();
    for part in parts {
        let punctuation = part.chars().all(|character| !character.is_alphanumeric());
        if !output.is_empty() && !punctuation {
            output.push(' ');
        }
        output.push_str(part);
    }
    output
}

#[cfg(test)]
mod tests {
    use super::QuadJsonRouter;
    use std::fs;
    use std::path::PathBuf;
    use std::time::{SystemTime, UNIX_EPOCH};

    fn bundled_lexicon() -> PathBuf {
        PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../quad_lang_lexicon.json")
    }

    fn temporary_lexicon() -> PathBuf {
        let nonce = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        std::env::temp_dir().join(format!(
            "aether-quad-lexicon-{}-{nonce}.json",
            std::process::id()
        ))
    }

    #[test]
    fn fans_out_mixed_concepts_from_bundled_lexicon() {
        let mut router = QuadJsonRouter::from_file(bundled_lexicon().to_str().unwrap()).unwrap();

        assert_eq!(
            router.translate_live("life equilibrium water sky").unwrap(),
            r#"{"en":"life truth water sky","la":"vita veritas aqua caelum","egy_translit":"ꜥnḫ mꜣꜥt mw pt","egy_script":"𓋹 𓆄 𓈗 𓇯","akk_translit":"balāṭu kittu mû šamû","akk_script":"𒋾 𒆤𒌅 𒀀 𒀭","unknown":[]}"#
        );
    }

    #[test]
    fn preserves_punctuation_and_reports_unknown_tokens() {
        let mut router = QuadJsonRouter::from_file(bundled_lexicon().to_str().unwrap()).unwrap();

        assert_eq!(
            router.translate_live("Life, mystery! aqua.").unwrap(),
            r#"{"en":"life, mystery! water.","la":"vita, mystery! aqua.","egy_translit":"ꜥnḫ, mystery! mw.","egy_script":"𓋹, 𓀀! 𓈗.","akk_translit":"balāṭu, mystery! mû.","akk_script":"𒋾, 𒀀! 𒀀.","unknown":["mystery"]}"#
        );
    }

    #[test]
    fn reloads_changed_lexicon_without_restarting_router() {
        let source = fs::read_to_string(bundled_lexicon()).unwrap();
        let updated = source.replace("\"water\"", "\"rainfall\"");
        let path = temporary_lexicon();
        fs::write(&path, &source).unwrap();
        let mut router = QuadJsonRouter::from_file(path.to_str().unwrap()).unwrap();
        fs::write(&path, updated).unwrap();

        assert!(router.reload(false).unwrap());
        assert!(router
            .translate_live("rainfall")
            .unwrap()
            .contains("\"la\":\"aqua\""));
        fs::remove_file(path).unwrap();
    }

    #[test]
    fn failed_reload_keeps_the_last_valid_index() {
        let source = fs::read_to_string(bundled_lexicon()).unwrap();
        let path = temporary_lexicon();
        fs::write(&path, &source).unwrap();
        let mut router = QuadJsonRouter::from_file(path.to_str().unwrap()).unwrap();
        fs::write(&path, "{}").unwrap();

        assert!(router.reload(true).is_err());
        assert!(router.lookup.contains_key("life"));
        fs::remove_file(path).unwrap();
    }
}
