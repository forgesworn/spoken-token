//! Spoken Token v2. Stateless checks for a single context, identity or speaker.
//! Callers provide independent, securely provisioned keys and enforce replay policy.
use hmac::{Hmac, Mac};
use sha2::Sha256;
use std::sync::OnceLock;
use subtle::ConstantTimeEq;

#[derive(Debug, Clone, Copy)]
pub enum Encoding {
    Words(u8),
    Pin(u8),
    Hex(u8),
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Error {
    InvalidLabel,
    InvalidEncoding,
    ShortKey,
    InvalidTolerance,
}

pub struct Profile {
    context: String,
    opposite: Option<String>,
    encoding: Encoding,
}

fn validate(label: &str) -> Result<(), Error> {
    if label.trim().is_empty() || label.contains('\0') {
        return Err(Error::InvalidLabel);
    }
    Ok(())
}

impl Encoding {
    fn checked(self) -> Result<Self, Error> {
        match self {
            Self::Words(1..=16) | Self::Pin(1..=10) | Self::Hex(1..=64) => Ok(self),
            _ => Err(Error::InvalidEncoding),
        }
    }

    fn encode(self, bytes: &[u8]) -> String {
        match self {
            Self::Words(count) => {
                static WORDS: OnceLock<Vec<&'static str>> = OnceLock::new();
                let words = WORDS.get_or_init(|| include_str!("en-v1.txt").split('\n').collect());
                bytes
                    .chunks_exact(2)
                    .take(count.into())
                    .map(|b| words[usize::from(u16::from_be_bytes([b[0], b[1]])) % 2048])
                    .collect::<Vec<_>>()
                    .join(" ")
            }
            Self::Pin(digits) => {
                let n = [0, 2, 2, 3, 3, 3, 4, 4, 5, 5, 6][digits as usize];
                let value = bytes[..n]
                    .iter()
                    .fold(0u64, |a, b| (a << 8) | u64::from(*b));
                format!(
                    "{:0width$}",
                    value % 10u64.pow(digits.into()),
                    width = digits as usize
                )
            }
            Self::Hex(length) => {
                use std::fmt::Write;
                let mut s = String::with_capacity(64);
                for b in bytes {
                    write!(s, "{b:02x}").unwrap();
                }
                s.truncate(length.into());
                s
            }
        }
    }
}

impl Profile {
    /// When an identity is provided the group token is never accepted.
    pub fn new(context: &str, identity: Option<&str>, encoding: Encoding) -> Result<Self, Error> {
        validate(context)?;
        let label = match identity {
            Some(id) => {
                validate(id)?;
                format!("{context}\0{id}")
            }
            None => context.to_owned(),
        };
        Ok(Self {
            context: label,
            opposite: None,
            encoding: encoding.checked()?,
        })
    }

    /// Create a check for one explicit speaker. Reverse the roles for the reply.
    pub fn directional(
        namespace: &str,
        speaker: &str,
        listener: &str,
        encoding: Encoding,
    ) -> Result<Self, Error> {
        for label in [namespace, speaker, listener] {
            validate(label)?;
        }
        if speaker == listener {
            return Err(Error::InvalidLabel);
        }
        let label = |role: &str| format!("pair\0{namespace}\0{role}");
        Ok(Self {
            context: label(speaker),
            opposite: Some(label(listener)),
            encoding: encoding.checked()?,
        })
    }

    fn token(&self, key: &[u8], context: &str, counter: u32) -> Result<String, Error> {
        if key.len() < 16 {
            return Err(Error::ShortKey);
        }
        let mut mac = Hmac::<Sha256>::new_from_slice(key).map_err(|_| Error::ShortKey)?;
        mac.update(context.as_bytes());
        mac.update(&counter.to_be_bytes());
        Ok(self.encoding.encode(&mac.finalize().into_bytes()))
    }

    pub fn derive(&self, key: &[u8], counter: u32) -> Result<String, Error> {
        self.token(key, &self.context, counter)
    }

    /// Tolerance accepts up to 2t+1 intervals. A match can be replayed.
    pub fn verify(
        &self,
        key: &[u8],
        counter: u32,
        input: &str,
        tolerance: u8,
    ) -> Result<bool, Error> {
        if tolerance > 10 {
            return Err(Error::InvalidTolerance);
        }
        if key.len() < 16 {
            return Err(Error::ShortKey);
        }
        if input.encode_utf16().take(513).count() > 512 {
            return Ok(false);
        }
        let normal = input
            .split_whitespace()
            .collect::<Vec<_>>()
            .join(" ")
            .to_lowercase();
        let mut expected = false;
        let mut ambiguous = false;
        let t = u32::from(tolerance);
        for c in counter.saturating_sub(t)..=counter.saturating_add(t) {
            expected |= bool::from(normal.as_bytes().ct_eq(self.derive(key, c)?.as_bytes()));
            if let Some(opposite) = &self.opposite {
                ambiguous |= bool::from(
                    normal
                        .as_bytes()
                        .ct_eq(self.token(key, opposite, c)?.as_bytes()),
                );
            }
        }
        Ok(expected && !ambiguous)
    }
}
