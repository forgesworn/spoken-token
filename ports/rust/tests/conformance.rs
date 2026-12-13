use serde_json::Value;
use sha2::{Digest, Sha256};
use spoken_token::{Encoding, Profile};

#[test]
fn vectors() {
    for source in [
        include_str!("../../../conformance/vectors.json"),
        include_str!("../../../conformance/signet-invite.json"),
        include_str!("../../../conformance/signet-channel.json"),
    ] {
        check_suite(serde_json::from_str(source).unwrap());
    }
}

fn check_suite(v: Value) {
    assert_eq!(
        v["sha256"],
        format!("{:x}", Sha256::digest(include_bytes!("../src/en-v1.txt")))
    );
    let hex = v["secret"].as_str().unwrap();
    let key: Vec<u8> = (0..hex.len())
        .step_by(2)
        .map(|i| u8::from_str_radix(&hex[i..i + 2], 16).unwrap())
        .collect();
    let number = |x: &Value| x.as_u64().unwrap() as u32;
    for case in v["cases"].as_array().unwrap() {
        let e = &case["encoding"];
        let format = match e["format"].as_str().unwrap() {
            "words" => Encoding::Words(number(&e["count"]) as u8),
            "pin" => Encoding::Pin(number(&e["digits"]) as u8),
            "hex" => Encoding::Hex(number(&e["length"]) as u8),
            _ => panic!(),
        };
        let ctx = case["context"].as_str().unwrap();
        let counter = number(&case["counter"]);
        let expected = &case["expected"];
        let profile = if let Some(roles) = case["roles"].as_array() {
            let a = roles[0].as_str().unwrap();
            let b = roles[1].as_str().unwrap();
            for (speaker, listener) in [(a, b), (b, a)] {
                let side = Profile::directional(ctx, speaker, listener, format).unwrap();
                assert_eq!(expected[speaker], side.derive(&key, counter).unwrap());
            }
            assert_eq!(case["speaker"], a);
            Profile::directional(ctx, a, b, format).unwrap()
        } else {
            let p = Profile::new(ctx, case["identity"].as_str(), format).unwrap();
            assert_eq!(*expected, p.derive(&key, counter).unwrap());
            p
        };
        for c in case["checks"].as_array().unwrap() {
            let ok = profile
                .verify(
                    &key,
                    number(&c["counter"]),
                    c["input"].as_str().unwrap(),
                    number(&c["tolerance"]) as u8,
                )
                .unwrap();
            assert_eq!(ok, c["status"] == "valid", "{}", case["id"]);
        }
    }
}

#[test]
fn invalid_parameters() {
    assert!(Profile::new(" ", None, Encoding::Words(1)).is_err());
    assert!(Profile::new("ns", Some("a\0b"), Encoding::Words(1)).is_err());
    assert!(Profile::directional("ns", "a", "a", Encoding::Words(1)).is_err());
    for format in [Encoding::Hex(65), Encoding::Words(0), Encoding::Pin(11)] {
        assert!(Profile::new("ns", None, format).is_err());
    }
    let p = Profile::new("ns", None, Encoding::Words(2)).unwrap();
    assert!(p.derive(&[0; 15], 0).is_err());
    assert!(p.verify(&[0; 16], 0, "x", 11).is_err());
}
