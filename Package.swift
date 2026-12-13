// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "SpokenToken",
    platforms: [.macOS(.v12), .iOS(.v15)],
    products: [.library(name: "SpokenToken", targets: ["SpokenToken"])],
    targets: [
        .target(name: "SpokenToken", path: "ports/swift/Sources/SpokenToken", resources: [.copy("en-v1.txt")]),
        .testTarget(name: "SpokenTokenTests", dependencies: ["SpokenToken"], path: "ports/swift/Tests/SpokenTokenTests"),
    ]
)
