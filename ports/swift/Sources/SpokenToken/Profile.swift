import CryptoKit
import Foundation

public enum Encoding: Sendable {
    case words(Int), pin(Int), hex(Int)
}

public enum TokenError: Error {
    case invalidLabel, invalidEncoding, invalidTolerance, shortKey, invalidWordlist
}

/// A stateless v2 profile. The application owns the key and replay policy.
public struct Profile: Sendable {
    private let context: String
    private let opposite: String?
    private let encoding: Encoding

    static func listData() throws -> Data {
        guard let url = Bundle.module.url(forResource: "en-v1", withExtension: "txt") else {
            throw TokenError.invalidWordlist
        }
        return try Data(contentsOf: url)
    }

    private static let words = Result<[String], Error> {
        let data = try listData()
        let hash = SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
        guard hash == "0334930ebdfbc76e81ec914515d7567ca85738a6bf3069249d97df951d44661c" else {
            throw TokenError.invalidWordlist
        }
        return String(decoding: data, as: UTF8.self).components(separatedBy: "\n")
    }

    private static func validate(_ labels: [String], _ encoding: Encoding) throws {
        for label in labels {
            guard !label.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
                  !label.utf8.contains(0) else { throw TokenError.invalidLabel }
        }
        switch encoding {
        case .words(1...16), .hex(1...64), .pin(1...10): break
        default: throw TokenError.invalidEncoding
        }
    }

    /// An explicit identity never accepts the anonymous group token.
    public init(context: String, identity: String? = nil, encoding: Encoding = .words(1)) throws {
        try Self.validate([context] + [identity].compactMap { $0 }, encoding)
        self.context = context + (identity.map { "\0" + $0 } ?? "")
        self.opposite = nil
        self.encoding = encoding
    }

    /// Select a single speaker. Swap the two roles for the reply.
    public init(namespace: String, speaker: String, listener: String, encoding: Encoding = .words(1)) throws {
        try Self.validate([namespace, speaker, listener], encoding)
        guard !speaker.utf8.elementsEqual(listener.utf8) else { throw TokenError.invalidLabel }
        context = "pair\0" + namespace + "\0" + speaker
        opposite = "pair\0" + namespace + "\0" + listener
        self.encoding = encoding
    }

    private func token(_ key: Data, _ label: String, _ counter: UInt32) throws -> String {
        guard key.count >= 16 else { throw TokenError.shortKey }
        var message = Data(label.utf8)
        withUnsafeBytes(of: counter.bigEndian) { message.append(contentsOf: $0) }
        let bytes = Array(HMAC<SHA256>.authenticationCode(for: message, using: SymmetricKey(data: key)))
        switch encoding {
        case .words(let count):
            let list = try Self.words.get()
            return (0..<count).map { index in
                let i = index * 2
                return list[(Int(bytes[i]) * 256 + Int(bytes[i + 1])) % 2048]
            }.joined(separator: " ")
        case .pin(let digits):
            let length = [0,2,2,3,3,3,4,4,5,5,6][digits]
            let value = bytes.prefix(length).reduce(UInt64(0)) { ($0 << 8) | UInt64($1) }
            return String((String(repeating: "0", count: digits) + String(value)).suffix(digits))
        case .hex(let count):
            return String(bytes.map { String(format: "%02x", $0) }.joined().prefix(count))
        }
    }

    public func derive(key: Data, counter: UInt32) throws -> String {
        try token(key, context, counter)
    }

    /// Up to 2t+1 intervals may match. Apply rate limits and prevent replay in the application.
    public func verify(key: Data, counter: UInt32, input: String, tolerance: Int = 0) throws -> Bool {
        guard (0...10).contains(tolerance) else { throw TokenError.invalidTolerance }
        guard key.count >= 16 else { throw TokenError.shortKey }
        guard input.utf16.prefix(513).count <= 512 else { return false }
        let heard = Array(input.lowercased().split(whereSeparator: { $0.isWhitespace }).joined(separator: " ").utf8)
        func matches(_ candidate: String) -> Bool {
            let bytes = Array(candidate.utf8)
            guard bytes.count == heard.count else { return false }
            var difference: UInt8 = 0
            for i in bytes.indices { difference |= bytes[i] ^ heard[i] }
            return difference == 0
        }
        var expected = false
        var ambiguous = false
        let lo = max(0, Int64(counter) - Int64(tolerance))
        let hi = min(Int64(UInt32.max), Int64(counter) + Int64(tolerance))
        for i in lo...hi {
            if matches(try token(key, context, UInt32(i))) { expected = true }
            if let opposite, matches(try token(key, opposite, UInt32(i))) { ambiguous = true }
        }
        return expected && !ambiguous
    }
}
