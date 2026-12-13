# Native Spoken Token SDKs

All three SDKs use the same v2 wire data as TypeScript. They derive en-v1
words, PINs and hex with the caller's 16-byte or longer binary key and a
uint32 counter. Provide a plain context, one explicit identity (no anonymous
fallback), or the namespace, speaker and listener for a directional check.
Swap roles to derive the reply. Use these primitives inside a trusted setup.

The SDKs are stateless. A tolerance of t permits replay across up to 2t + 1
intervals. Applications enforce rate limits, persist consumed events and
decide what to do about a failed comparison. A match cannot rule out a live
relay. The SDKs do not implement Canary sessions, group signalling, alternate
wordlists or application storage. Independent assessment is pending.

## Downloads

The [v2.3.0 release](https://github.com/forgesworn/spoken-token/releases/tag/v2.3.0)
includes the Kotlin/JVM JAR and Rust crate (both SDK version 0.1.0), plus
`native-SHA256SUMS`. Download all three files into the same directory and run
`shasum -a 256 -c native-SHA256SUMS`. The manifest checks for corruption.
Review the tagged source for provenance. Use the same tag in SwiftPM.

## Rust

Use a path dependency on `ports/rust` or a Git dependency pinned to a reviewed
revision of this repository. The crate uses RustCrypto HMAC/SHA-256 and subtle.

```rust
use spoken_token::{Encoding, Profile, Error};

fn check(key: &[u8], counter: u32, heard: &str) -> Result<bool, Error> {
    let caller = Profile::directional("support", "caller", "agent", Encoding::Words(2))?;
    caller.verify(key, counter, heard, 1)
}
```

## Kotlin/JVM

From the repository root, run `gradle -p ports/kotlin test jar` with Gradle
9.7 and a JDK 17 toolchain. Include the resulting JAR from `build/libs`
and Kotlin stdlib 2.4.10 in your application. The wordlist is a JAR resource.
The module also supports local Maven publishing with `publishToMavenLocal`.
It uses JCA and has no Android or network-service dependency.

```kotlin
import dev.forgesworn.spoken.Encoding
import dev.forgesworn.spoken.Profile

fun check(key: ByteArray, counter: Long, heard: String): Boolean {
    val caller = Profile.directional("support", "caller", "agent", Encoding.Words(2))
    return caller.verify(key, counter, heard, 1)
}
```

## Swift

Add the repository URL as a Swift package pinned to a reviewed revision and
select the SpokenToken library product. CryptoKit and the resource bundle
are required. The package supports iOS 15+ and macOS 12+.

```swift
import Foundation
import SpokenToken

func check(key: Data, counter: UInt32, heard: String) throws -> Bool {
    let caller = try Profile(namespace: "support", speaker: "caller", listener: "agent", encoding: .words(2))
    return try caller.verify(key: key, counter: counter, input: heard, tolerance: 1)
}
```

## Reproduce

Use the complete repository for the tests. Each runner loads the same
[fixtures, including both Signet Contacts profiles](../conformance/README.md), checks the packaged wordlist checksum
and exercises every case and input. Also run the [reference](../conformance/README.md).

```sh
cargo test --manifest-path ports/rust/Cargo.toml --locked
gradle -p ports/kotlin --no-daemon test jar
swift test
```
