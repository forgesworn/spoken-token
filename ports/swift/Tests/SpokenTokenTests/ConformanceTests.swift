import Foundation
import CryptoKit
import XCTest
@testable import SpokenToken

final class ConformanceTests: XCTestCase {
    func testVectors() throws {
        var root = URL(fileURLWithPath: #filePath)
        for _ in 0..<5 { root.deleteLastPathComponent() }
        for file in ["vectors.json", "signet-invite.json", "signet-channel.json"] {
            try checkSuite(at: root.appendingPathComponent("conformance").appendingPathComponent(file))
        }
    }

    private func checkSuite(at url: URL) throws {
        let data = try Data(contentsOf: url)
        let suite = try JSONSerialization.jsonObject(with: data) as! [String: Any]
        let digest = SHA256.hash(data: try Profile.listData()).map { String(format: "%02x", $0) }.joined()
        XCTAssertEqual(digest, suite["sha256"] as? String)
        let hex = Array((suite["secret"] as! String).utf8)
        let key = Data(stride(from: 0, to: hex.count, by: 2).map {
            UInt8(String(decoding: hex[$0...($0+1)], as: UTF8.self), radix: 16)!
        })
        for v in suite["cases"] as! [[String: Any]] {
            let e = v["encoding"] as! [String: Any]
            let format: Encoding
            switch e["format"] as! String {
            case "pin": format = .pin(e["digits"] as! Int)
            case "hex": format = .hex(e["length"] as! Int)
            default: format = .words(e["count"] as! Int)
            }
            let ctx = v["context"] as! String
            let c = (v["counter"] as! NSNumber).uint32Value
            let p: Profile
            if let roles = v["roles"] as? [String] {
                XCTAssertEqual(v["speaker"] as? String, roles[0])
                p = try Profile(namespace: ctx, speaker: roles[0], listener: roles[1], encoding: format)
                let opposite = try Profile(namespace: ctx, speaker: roles[1], listener: roles[0], encoding: format)
                let expected = v["expected"] as! [String: String]
                XCTAssertEqual(try p.derive(key: key, counter: c), expected[roles[0]])
                XCTAssertEqual(try opposite.derive(key: key, counter: c), expected[roles[1]])
            } else {
                p = try Profile(context: ctx, identity: v["identity"] as? String, encoding: format)
                XCTAssertEqual(try p.derive(key: key, counter: c), v["expected"] as? String)
            }
            for check in v["checks"] as! [[String: Any]] {
                let ok = try p.verify(key: key, counter: (check["counter"] as! NSNumber).uint32Value,
                                      input: check["input"] as! String, tolerance: check["tolerance"] as! Int)
                XCTAssertEqual(ok, check["status"] as? String == "valid")
            }
        }
    }

    func testInvalid() throws {
        XCTAssertThrowsError(try Profile(context: " "))
        XCTAssertThrowsError(try Profile(context: "x", identity: "a\0b"))
        XCTAssertThrowsError(try Profile(namespace: "ns", speaker: "a", listener: "a"))
        for encoding in [Encoding.pin(0), .hex(65), .words(17)] {
            XCTAssertThrowsError(try Profile(context: "x", encoding: encoding))
        }
        let p = try Profile(context: "ns")
        XCTAssertThrowsError(try p.derive(key: Data(count: 15), counter: 0))
        XCTAssertThrowsError(try p.verify(key: Data(count: 16), counter: 0, input: "x", tolerance: 11))
    }
}
